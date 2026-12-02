import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from src.app import syllabus as engine
from src.app.models import NODE_ID_PATTERN, HomologationRules, SyllabusSync, SyllabusSyncResponse
from src.app.repositories import (
    AuditRepository,
    NodeRepository,
    RecordRepository,
    SyllabusRepository,
    TokenRepository,
    get_audit_repository,
    get_node_repository,
    get_record_repository,
    get_replica_repository,
    get_syllabus_repository,
    get_token_repository,
    syllabus_key,
)
from src.app.routers.federated import SIGNED_FIELDS, _plain
from src.app.security import record_signature, require_node
from src.app.tokens import TokenError, token_scopes, verify_token

router = APIRouter(tags=["Syllabus y homologación"])
SUMMARY_FIELDS = ("code", "name", "program", "semester", "credits", "version", "valid_from", "valid_until")


def _clean(item: dict) -> dict:
    """Quita el atributo interno de la clave de la tabla."""
    plain = _plain(item)
    plain.pop("syllabus_key", None)
    return plain


# ---------------------------------------------------------------- HU-11: el nodo publica su catálogo


@router.post("/api/v1/node/syllabus", response_model=SyllabusSyncResponse)
def publish_syllabi(
    body: SyllabusSync,
    node: dict = Depends(require_node),
    syllabi: SyllabusRepository = Depends(get_syllabus_repository),
) -> SyllabusSyncResponse:
    """HU-11: la universidad publica o actualiza sus syllabus (hasta 100 por petición). Upsert por código y versión."""
    created = 0
    for item in body.syllabi:
        data = item.model_dump()
        data.update(node_id=node["node_id"], syllabus_key=syllabus_key(node["node_id"], item.code, item.version))
        created += int(syllabi.upsert(data))
    return SyllabusSyncResponse(
        node_id=node["node_id"], received=len(body.syllabi), created=created, updated=len(body.syllabi) - created
    )


@router.get("/api/v1/node/syllabus")
def own_catalog(node: dict = Depends(require_node), syllabi: SyllabusRepository = Depends(get_syllabus_repository)) -> dict:
    """HU-11: resumen del catálogo propio (todas las versiones)."""
    items = [{k: i.get(k) for k in SUMMARY_FIELDS} for i in map(_plain, syllabi.list_by_node(node["node_id"]))]
    return {"node_id": node["node_id"], "count": len(items), "syllabi": items}


@router.put("/api/v1/node/homologation-rules", response_model=HomologationRules)
def set_rules(
    rules: HomologationRules, node: dict = Depends(require_node), nodes: NodeRepository = Depends(get_node_repository)
) -> HomologationRules:
    """HU-14: cada universidad define sus reglas de reconocimiento de asignaturas."""
    nodes.update_node(node["node_id"], {"homologation_rules": rules.model_dump()})
    return rules


@router.get("/api/v1/syllabus/{node_id}/{code}")
def get_syllabus(
    node_id: str,
    code: str,
    version: int | None = Query(default=None, ge=1),
    syllabi: SyllabusRepository = Depends(get_syllabus_repository),
) -> dict:
    """Un syllabus institucional es información pública de la universidad (no contiene datos de estudiantes).

    Sin `version` devuelve la vigente (la más reciente).
    """
    if not re.fullmatch(NODE_ID_PATTERN, node_id):
        raise HTTPException(status_code=404, detail="Syllabus no encontrado.")
    if version is not None:
        item = syllabi.get(node_id, code, version)
    else:
        versions = [i for i in syllabi.list_by_node(node_id) if i["code"] == code]
        item = max(versions, key=lambda i: int(i["version"])) if versions else None
    if item is None:
        raise HTTPException(status_code=404, detail="Syllabus no encontrado.")
    return _clean(item)


# ---------------------------------------------------------------- consulta con consentimiento (HU-13, HU-14)


def _authorize(
    request: Request, student_id: str, scope: str, action: str, node: dict, token: str | None,
    tokens: TokenRepository, audits: AuditRepository,
) -> dict:
    def deny(reason: str, origin: str | None = None):
        audits.record_log({
            "log_id": f"AUDIT-{uuid.uuid4().hex[:12].upper()}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "consulting_node_id": node["node_id"], "target_student_id": student_id, "origin_node_id": origin,
            "outcome": "DENIED", "reason": f"{action}: {reason}", "data_source": "None",
            "client_ip": request.client.host if request.client else "unknown",
        })
        raise HTTPException(status_code=403, detail=reason)

    if not token:
        deny("Falta el token de autorización del estudiante (X-Student-Consent-Token).")
    try:
        claims = verify_token(token, node["node_id"], tokens)
    except TokenError as error:
        deny(error.reason)
    if claims["sub"] != student_id:
        deny("El token no pertenece a este estudiante.", claims.get("origin"))
    if scope not in token_scopes(claims):
        deny(f"El estudiante no autorizó el alcance «{scope}» en este token.", claims.get("origin"))
    return claims


def _load_record(origin: str, student_id: str, records: RecordRepository, replicas: RecordRepository) -> tuple[dict, str]:
    item, source = records.get(origin, student_id), "Primary"
    if item is None:
        item, source = replicas.get(origin, student_id), "Replica"
    if item is None:
        raise HTTPException(status_code=404, detail="No existe un historial para ese estudiante.")
    record = _plain(item)
    if record_signature({k: record[k] for k in SIGNED_FIELDS}) != record.get("digital_signature_hash"):
        raise HTTPException(status_code=500, detail="La integridad del historial no se pudo verificar.")
    return record, source


def _origin_index(origin: str, syllabi: SyllabusRepository) -> tuple[dict, dict]:
    """(por código y versión, vigente por código) del catálogo de la universidad de origen."""
    by_version, latest = {}, {}
    for item in map(_plain, syllabi.list_by_node(origin)):
        by_version[(item["code"], int(item["version"]))] = item
        if item["code"] not in latest or int(item["version"]) > int(latest[item["code"]]["version"]):
            latest[item["code"]] = item
    return by_version, latest


def _resolve(course: dict, by_version: dict, latest: dict) -> dict | None:
    version = course.get("syllabus_version")
    if version is not None:
        return by_version.get((course["code"], int(version)))
    return latest.get(course["code"])


def _approved(record: dict) -> list[dict]:
    return [c for c in record["courses"] if c.get("status") == "APROBADA"]


@router.get("/api/v1/federated/syllabus/{student_id}")
def student_syllabi(
    student_id: str,
    request: Request,
    node: dict = Depends(require_node),
    x_student_consent_token: str | None = Header(default=None),
    records: RecordRepository = Depends(get_record_repository),
    replicas: RecordRepository = Depends(get_replica_repository),
    syllabi: SyllabusRepository = Depends(get_syllabus_repository),
    tokens: TokenRepository = Depends(get_token_repository),
    audits: AuditRepository = Depends(get_audit_repository),
) -> dict:
    """HU-13: los syllabus (con la versión que cursó) de las asignaturas aprobadas del estudiante. Alcance `syllabus`."""
    claims = _authorize(request, student_id, "syllabus", "Syllabus", node, x_student_consent_token, tokens, audits)
    record, source = _load_record(claims["origin"], student_id, records, replicas)
    by_version, latest = _origin_index(claims["origin"], syllabi)
    result = []
    for course in _approved(record):
        item = _resolve(course, by_version, latest)
        result.append({
            "course": {k: course.get(k) for k in ("code", "name", "credits", "grade", "semester", "syllabus_version")},
            "syllabus": _clean(item) if item else None,
        })
    audits.record_log({
        "log_id": f"AUDIT-{uuid.uuid4().hex[:12].upper()}", "timestamp": datetime.now(timezone.utc).isoformat(),
        "consulting_node_id": node["node_id"], "target_student_id": student_id, "origin_node_id": claims["origin"],
        "outcome": "SUCCESS", "reason": f"Syllabus: {len(result)} asignaturas", "data_source": source,
        "client_ip": request.client.host if request.client else "unknown",
    })
    return {"student_id": student_id, "origin_node_id": claims["origin"], "data_source": source, "courses": result}


@router.get("/api/v1/federated/homologation/{student_id}")
def homologation(
    student_id: str,
    request: Request,
    node: dict = Depends(require_node),
    x_student_consent_token: str | None = Header(default=None),
    records: RecordRepository = Depends(get_record_repository),
    replicas: RecordRepository = Depends(get_replica_repository),
    syllabi: SyllabusRepository = Depends(get_syllabus_repository),
    tokens: TokenRepository = Depends(get_token_repository),
    audits: AuditRepository = Depends(get_audit_repository),
) -> dict:
    """HU-14: sugerencia de homologación de las asignaturas aprobadas frente al catálogo de LA UNIVERSIDAD QUE CONSULTA.

    Alcance `homologacion`. Usa las reglas de esa universidad. Es una sugerencia: decide una persona.
    """
    claims = _authorize(request, student_id, "homologacion", "Homologación", node, x_student_consent_token, tokens, audits)
    record, source = _load_record(claims["origin"], student_id, records, replicas)
    by_version, latest = _origin_index(claims["origin"], syllabi)
    catalog = [_plain(i) for i in syllabi.list_by_node(node["node_id"])]
    rules = HomologationRules(**(_plain(node.get("homologation_rules")) or {}))

    # Una asignatura repetida cuenta una sola vez: se toma la aprobación más reciente.
    approved = {}
    for course in sorted(_approved(record), key=lambda c: c["semester"]):
        approved[course["code"]] = course
    suggestions = [
        engine.evaluate(course, _resolve(course, by_version, latest), catalog, rules) for course in approved.values()
    ]
    counts = {d: sum(1 for s in suggestions if s["decision"] == d) for d in engine.DECISIONS}
    credits_total = sum(s["match"]["credits"] for s in suggestions if s["decision"] == "SUGERIDA_TOTAL" and s["match"])
    audits.record_log({
        "log_id": f"AUDIT-{uuid.uuid4().hex[:12].upper()}", "timestamp": datetime.now(timezone.utc).isoformat(),
        "consulting_node_id": node["node_id"], "target_student_id": student_id, "origin_node_id": claims["origin"],
        "outcome": "SUCCESS", "reason": f"Homologación: {counts['SUGERIDA_TOTAL']} totales", "data_source": source,
        "client_ip": request.client.host if request.client else "unknown",
    })
    return {
        "student_id": student_id, "student_name": record["full_name"], "origin_node_id": claims["origin"],
        "destination_node_id": node["node_id"], "data_source": source,
        "rules": rules.model_dump(), "summary": {**counts, "credits_suggested_total": credits_total},
        "suggestions": suggestions,
        "notice": "Son sugerencias automáticas basadas en la coincidencia de contenidos. La decisión final es de la universidad.",
    }


# ---------------------------------------------------------------- plan de estudios completo del estudiante

STATUS_RANK = {"APROBADA": 4, "EN_CURSO": 3, "REPROBADA": 2, "RETIRADA": 1}
PENDING = "PENDIENTE"


def _best_attempt(courses: list[dict]) -> dict:
    """De varios intentos de una misma asignatura: aprobada primero, luego en curso, reprobada, cancelada (RETIRADA); el más reciente gana."""
    return max(courses, key=lambda c: (STATUS_RANK.get(c.get("status"), 0), c["semester"]))


@router.get("/api/v1/federated/curriculum/{student_id}")
def student_curriculum(
    student_id: str,
    request: Request,
    node: dict = Depends(require_node),
    x_student_consent_token: str | None = Header(default=None),
    records: RecordRepository = Depends(get_record_repository),
    replicas: RecordRepository = Depends(get_replica_repository),
    syllabi: SyllabusRepository = Depends(get_syllabus_repository),
    tokens: TokenRepository = Depends(get_token_repository),
    audits: AuditRepository = Depends(get_audit_repository),
    nodes: NodeRepository = Depends(get_node_repository),
) -> dict:
    """El plan de estudios completo del estudiante: las asignaturas que ya vio y las que le faltan (PENDIENTE).

    Cruza el historial con el catálogo de syllabus de su universidad de origen (versiones vigentes de su programa).
    Alcance `historial`, el mismo del historial académico.
    """
    claims = _authorize(request, student_id, "historial", "Plan de estudios", node, x_student_consent_token, tokens, audits)
    record, source = _load_record(claims["origin"], student_id, records, replicas)
    _, latest = _origin_index(claims["origin"], syllabi)
    taken: dict[str, list[dict]] = {}
    for course in record["courses"]:
        taken.setdefault(course["code"], []).append(course)

    plan = {code: item for code, item in latest.items() if item["program"] == record["program"] and item.get("valid_until") is None}
    rows = []
    for code, item in plan.items():
        best = _best_attempt(taken[code]) if code in taken else None
        version_taken = best.get("syllabus_version") if best else None
        rows.append({
            "code": code, "name": item["name"], "plan_semester": item["semester"], "credits": item["credits"], "kind": item["kind"],
            "prerequisites": item.get("prerequisites", []), "status": best["status"] if best else PENDING,
            "grade": best["grade"] if best else None, "term": best["semester"] if best else None,
            "attempts": len(taken.get(code, [])), "syllabus_version_current": item["version"],
            "syllabus_version_taken": version_taken, "in_plan": True,
        })
    for code, attempts in taken.items():  # asignaturas cursadas que ya no están en el plan vigente (se muestran aparte)
        if code not in plan:
            best = _best_attempt(attempts)
            rows.append({
                "code": code, "name": best["name"], "plan_semester": None, "credits": best["credits"], "kind": None,
                "prerequisites": [], "status": best["status"], "grade": best["grade"], "term": best["semester"],
                "attempts": len(attempts), "syllabus_version_current": None,
                "syllabus_version_taken": best.get("syllabus_version"), "in_plan": False,
            })
    rows.sort(key=lambda r: (r["plan_semester"] is None, r["plan_semester"] or 0, r["code"]))

    in_plan = [r for r in rows if r["in_plan"]]
    counts = {s: sum(1 for r in in_plan if r["status"] == s) for s in (*STATUS_RANK, PENDING)}
    credits_total = sum(r["credits"] for r in in_plan)
    credits_approved = sum(r["credits"] for r in in_plan if r["status"] == "APROBADA")
    audits.record_log({
        "log_id": f"AUDIT-{uuid.uuid4().hex[:12].upper()}", "timestamp": datetime.now(timezone.utc).isoformat(),
        "consulting_node_id": node["node_id"], "target_student_id": student_id, "origin_node_id": claims["origin"],
        "outcome": "SUCCESS", "reason": f"Plan de estudios: {counts['APROBADA']} aprobadas, {counts[PENDING]} pendientes",
        "data_source": source, "client_ip": request.client.host if request.client else "unknown",
    })
    origin = nodes.get_node(claims["origin"]) or {}
    return {
        "student_id": student_id, "student_name": record["full_name"], "program": record["program"],
        "academic_status": record.get("academic_status"), "faculty": next((p["faculty"] for p in plan.values()), None),
        "origin_node_id": claims["origin"], "origin_node_name": origin.get("name"), "data_source": source,
        "summary": {
            "plan_semesters": max((r["plan_semester"] for r in in_plan), default=0),
            "terms_taken": len({c["semester"] for c in record["courses"]}),
            "plan_courses": len(in_plan), "counts": counts, "credits_total": credits_total, "credits_approved": credits_approved,
            "progress_percent": round(100 * credits_approved / credits_total, 1) if credits_total else 0.0,
            "current_plan_semester": max((r["plan_semester"] for r in in_plan if r["status"] in ("APROBADA", "EN_CURSO")), default=0),
        },
        "courses": rows,
        "notice": "El plan sale del catálogo de syllabus vigente de la universidad de origen; cada asignatura se puede abrir en /api/v1/syllabus/{universidad}/{código}.",
    }
