from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from src.app.models import SyncRequest, SyncResponse
from src.app.repositories import (
    RecordRepository,
    get_record_repository,
    get_replica_repository,
    record_key,
)
from src.app.security import hash_password, record_signature, require_node

router = APIRouter(prefix="/api/v1/node", tags=["Nodo IES"])


def _course_status(grade: float | None, withdrawn: bool = False) -> str:
    if withdrawn:
        return "RETIRADA"
    if grade is None:
        return "EN_CURSO"
    return "APROBADA" if grade >= 3.0 else "REPROBADA"


def _stored_course(course) -> dict:
    """Los campos nuevos (syllabus_version, withdrawn) solo se guardan si traen valor: los historiales viejos no cambian."""
    data = course.model_dump()
    if data["syllabus_version"] is None:
        del data["syllabus_version"]
    if not data["withdrawn"]:
        del data["withdrawn"]
    return {**data, "status": _course_status(course.grade, course.withdrawn)}


@router.post("/sync-records", response_model=SyncResponse)
def sync_records(
    body: SyncRequest,
    node: dict = Depends(require_node),
    records: RecordRepository = Depends(get_record_repository),
    replicas: RecordRepository = Depends(get_replica_repository),
) -> SyncResponse:
    """HU-03 y HU-08: el nodo carga o actualiza historiales en el nodo primario y en la réplica.

    El nodo dueño sale de la API Key, no del cuerpo: un nodo nunca puede escribir datos de otro.
    Si el estudiante ya existe se reemplaza (upsert por nodo + student_id).
    """
    created = updated = 0
    conflicts = []
    for student in body.records:
        existing = records.get(node["node_id"], student.student_id)
        password_hash = hash_password(student.password) if student.password else (existing or {}).get("password_hash")
        data = {
            "node_id": node["node_id"],
            "student_id": student.student_id,
            "document_number": student.document_number,
            "full_name": student.full_name,
            "program": student.program,
            "academic_status": student.academic_status,
            "courses": [_stored_course(c) for c in student.courses],
        }
        item_to_save = {
            "record_key": record_key(node["node_id"], student.student_id),
            **data,
            "password_hash": password_hash,
            "digital_signature_hash": record_signature(data),
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            records.upsert(item_to_save)
            replicas.upsert(item_to_save)
            if existing:
                updated += 1
            else:
                created += 1
        except ValueError as exc:
            # SD-01: conflicto de escritura concurrente; se registra pero no aborta el lote
            conflicts.append({"student_id": student.student_id, "reason": str(exc)})

    if conflicts and created == 0 and updated == 0:
        raise HTTPException(status_code=409, detail={"message": "Todos los registros presentaron conflictos de concurrencia.", "conflicts": conflicts})

    return SyncResponse(node_id=node["node_id"], received=len(body.records), created=created, updated=updated)
