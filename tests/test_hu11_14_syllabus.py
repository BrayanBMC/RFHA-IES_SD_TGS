import jwt
import pytest

from src.app import config
from tests.conftest import ADMIN, NODE

CALC = ["Límites y continuidad", "Definición de derivada", "Reglas de derivación", "Regla de la cadena", "Integral definida", "Teorema fundamental del cálculo"]
DB = ["Modelo entidad-relación", "Modelo relacional", "Lenguaje SQL", "Normalización", "Transacciones", "Control de concurrencia"]
ETICA = ["Códigos deontológicos", "Responsabilidad profesional", "Dilemas morales", "Integridad académica"]
CREDS = {"document_number": "2002002002", "password": "Clave-Prueba-1"}
STUDENT_ID = "20240000001"


def syllabus(code, name, topics, credits=3, version=1, **extra):
    direct = credits * 16
    data = {
        "code": code, "name": name, "faculty": "Facultad de Pruebas", "program": "Programa de Pruebas", "semester": 2,
        "kind": "OBLIGATORIA", "credits": credits, "direct_hours": direct, "independent_hours": credits * 48 - direct,
        "description": f"Asignatura de prueba sobre {name}.", "learning_outcomes": ["Aplicar los temas del curso."],
        "units": [{"title": "Unidad 1", "weeks": "1-16", "topics": topics}], "methodology": "Clases y talleres.",
        "evaluation": [{"activity": "Parcial", "weight": 50}, {"activity": "Final", "weight": 50}],
        "bibliography": ["Texto guía de prueba."], "version": version, "valid_from": 2020, "synthetic": True,
    }
    return {**data, **extra}


def publish(api, key, *items):
    return api.post("/api/v1/node/syllabus", headers={"X-Node-API-Key": key}, json={"syllabi": list(items)})


def new_node(api, nit, name):
    node_id = api.post("/api/v1/nodes/register", json={**NODE, "nit": nit, "name": name}).json()["node_id"]
    key = api.post(f"/api/v1/admin/nodes/{node_id}/approve", headers=ADMIN).json()["api_key"]
    return node_id, key


def course(code, name, grade, semester, credits=3, version=None):
    data = {"code": code, "name": name, "credits": credits, "grade": grade, "semester": semester}
    return {**data, "syllabus_version": version} if version else data


@pytest.fixture
def world(api):
    """Origen A con un estudiante y su catálogo; destino B (otra universidad) con su propio catálogo."""
    origin_id, origin_key = new_node(api, "899999063-3", "Universidad Origen")
    dest_id, dest_key = new_node(api, "860007386", "Universidad Destino")
    publish(api, origin_key,
            syllabus("A-CAL", "Cálculo Diferencial", CALC),
            syllabus("A-BD", "Bases de Datos", DB),
            syllabus("A-ETI", "Ética Profesional", ETICA, credits=2),
            syllabus("A-OLD", "Cálculo Diferencial", CALC, version=1, valid_until=2023),
            syllabus("A-OLD", "Cálculo Diferencial", CALC + ["Series"], version=2, valid_from=2024))
    publish(api, dest_key,
            syllabus("B-CAL", "Cálculo I", CALC),
            syllabus("B-BD", "Bases de Datos", DB, credits=4))
    student = {
        "student_id": STUDENT_ID, "document_number": CREDS["document_number"], "full_name": "Estudiante de Prueba",
        "program": "Programa de Pruebas", "password": CREDS["password"],
        "courses": [
            course("A-CAL", "Cálculo Diferencial", 4.5, "2025-1", version=1),
            course("A-BD", "Bases de Datos", 4.0, "2025-1", version=1),
            course("A-ETI", "Ética Profesional", 4.2, "2025-2", credits=2, version=1),
            course("A-NOSYL", "Materia sin syllabus", 4.0, "2025-2"),
            course("A-OLD", "Cálculo Diferencial", 4.1, "2023-1", version=1),
            course("A-REP", "Materia repetida", 2.0, "2024-1"),
            course("A-REP", "Materia repetida", 3.8, "2024-2"),
            course("A-CUR", "Materia en curso", None, "2026-2"),
        ],
    }
    assert api.post("/api/v1/node/sync-records", headers={"X-Node-API-Key": origin_key}, json={"records": [student]}).status_code == 200
    return {"origin": (origin_id, origin_key), "dest": (dest_id, dest_key)}


def token_for(api, target, scopes=None):
    body = {**CREDS, "target_node_id": target}
    if scopes:
        body["scopes"] = scopes
    return api.post("/api/v1/student/auth-token", json=body).json()


def hom(api, key, token, student=STUDENT_ID):
    headers = {"X-Node-API-Key": key}
    if token:
        headers["X-Student-Consent-Token"] = token
    return api.get(f"/api/v1/federated/homologation/{student}", headers=headers)


def by_code(response):
    return {s["code"]: s for s in response.json()["suggestions"]}


# ---------------------------------------------------------------- HU-11: publicar el catálogo


def test_publicar_sin_api_key_devuelve_403(api, active_node):
    assert api.post("/api/v1/node/syllabus", json={"syllabi": [syllabus("X-1", "Materia X", CALC)]}).status_code == 403


def test_publicar_crea_y_volver_a_publicar_actualiza(api, active_node):
    _, key = active_node
    first = publish(api, key, syllabus("X-1", "Materia X", CALC), syllabus("X-2", "Materia Y", DB))
    assert first.json()["created"] == 2 and first.json()["updated"] == 0
    again = publish(api, key, syllabus("X-1", "Materia X", CALC))
    assert again.json()["created"] == 0 and again.json()["updated"] == 1


def test_dos_versiones_del_mismo_codigo_conviven(api, active_node):
    node_id, key = active_node
    publish(api, key, syllabus("X-1", "Materia X", CALC, version=1, valid_until=2023), syllabus("X-1", "Materia X", CALC, version=2, valid_from=2024))
    catalog = api.get("/api/v1/node/syllabus", headers={"X-Node-API-Key": key}).json()
    assert catalog["count"] == 2
    assert sorted(s["version"] for s in catalog["syllabi"]) == [1, 2]


@pytest.mark.parametrize(
    "change",
    [
        {"direct_hours": 10},  # horas ≠ créditos × 48
        {"evaluation": [{"activity": "Parcial", "weight": 60}, {"activity": "Final", "weight": 30}]},  # no suma 100
        {"prerequisites": ["X-1"]},  # requisito de sí misma
        {"valid_until": 2019},  # vigencia al revés
        {"kind": "OTRA"},
        {"credits": 0},
        {"units": []},
    ],
)
def test_syllabus_inconsistente_devuelve_422_y_no_guarda(api, active_node, change):
    _, key = active_node
    assert publish(api, key, syllabus("X-1", "Materia X", CALC, **change)).status_code == 422
    assert api.get("/api/v1/node/syllabus", headers={"X-Node-API-Key": key}).json()["count"] == 0


def test_el_catalogo_propio_no_mezcla_universidades(api, world):
    origin = api.get("/api/v1/node/syllabus", headers={"X-Node-API-Key": world["origin"][1]}).json()
    dest = api.get("/api/v1/node/syllabus", headers={"X-Node-API-Key": world["dest"][1]}).json()
    assert origin["count"] == 5 and dest["count"] == 2


def test_un_syllabus_publico_se_lee_sin_credenciales(api, world):
    origin_id = world["origin"][0]
    latest = api.get(f"/api/v1/syllabus/{origin_id}/A-OLD").json()
    assert latest["version"] == 2 and "syllabus_key" not in latest
    assert api.get(f"/api/v1/syllabus/{origin_id}/A-OLD?version=1").json()["version"] == 1
    assert api.get(f"/api/v1/syllabus/{origin_id}/NO-EXISTE").status_code == 404
    assert api.get("/api/v1/syllabus/no-es-un-nodo/A-CAL").status_code == 404


# ---------------------------------------------------------------- reglas por universidad


def test_las_reglas_se_guardan_por_universidad(api, stores, world):
    dest_id, dest_key = world["dest"]
    rules = {"min_similarity": 0.8, "partial_similarity": 0.5, "credit_tolerance": 0, "min_grade": 3.5, "max_age_years": 6}
    response = api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": dest_key}, json=rules)
    assert response.status_code == 200
    assert stores.nodes.get_node(dest_id)["homologation_rules"] == rules
    assert "homologation_rules" not in stores.nodes.get_node(world["origin"][0])


def test_reglas_incoherentes_devuelven_422(api, active_node):
    bad = {"min_similarity": 0.3, "partial_similarity": 0.6}
    assert api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": active_node[1]}, json=bad).status_code == 422


# ---------------------------------------------------------------- HU-13: alcance del permiso y consulta de syllabus


def test_el_token_normal_no_incluye_alcances_extra(api, world):
    token = token_for(api, world["dest"][0])["student_auth_token"]
    claims = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"], audience=world["dest"][0])
    assert "scp" not in claims  # igual que antes: solo historial


def test_el_token_con_alcance_lo_declara(api, world):
    token = token_for(api, world["dest"][0], ["syllabus", "homologacion"])["student_auth_token"]
    claims = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"], audience=world["dest"][0])
    assert claims["scp"] == ["historial", "homologacion", "syllabus"]


def test_alcance_invalido_devuelve_422(api, world):
    body = {**CREDS, "target_node_id": world["dest"][0], "scopes": ["todo"]}
    assert api.post("/api/v1/student/auth-token", json=body).status_code == 422


def test_syllabus_sin_el_alcance_devuelve_403(api, world):
    token = token_for(api, world["dest"][0])["student_auth_token"]
    response = api.get(f"/api/v1/federated/syllabus/{STUDENT_ID}", headers={"X-Node-API-Key": world["dest"][1], "X-Student-Consent-Token": token})
    assert response.status_code == 403 and "alcance" in response.json()["detail"]


def test_syllabus_con_alcance_devuelve_la_version_cursada(api, world):
    token = token_for(api, world["dest"][0], ["syllabus"])["student_auth_token"]
    response = api.get(f"/api/v1/federated/syllabus/{STUDENT_ID}", headers={"X-Node-API-Key": world["dest"][1], "X-Student-Consent-Token": token})
    assert response.status_code == 200
    rows = {r["course"]["code"]: r for r in response.json()["courses"] if r["course"]["syllabus_version"]}
    assert rows["A-OLD"]["syllabus"]["version"] == 1  # cursó la versión 1, no la vigente
    assert rows["A-CAL"]["syllabus"]["units"][0]["topics"] == CALC
    codes = [r["course"]["code"] for r in response.json()["courses"]]
    assert "A-CUR" not in codes  # solo materias aprobadas


def test_consultar_syllabus_exige_las_mismas_garantias_que_el_historial(api, world):
    dest_id, dest_key = world["dest"]
    issued = token_for(api, dest_id, ["syllabus"])
    url = f"/api/v1/federated/syllabus/{STUDENT_ID}"
    headers = {"X-Node-API-Key": dest_key, "X-Student-Consent-Token": issued["student_auth_token"]}
    assert api.get(url, headers={"X-Node-API-Key": dest_key}).status_code == 403  # sin token
    assert api.get(url, headers={"X-Student-Consent-Token": issued["student_auth_token"]}).status_code == 403  # sin API Key
    assert api.get(f"/api/v1/federated/syllabus/99999999", headers=headers).status_code == 403  # otro estudiante
    api.post(f"/api/v1/student/tokens/{issued['jti']}/revoke", json=CREDS)
    assert api.get(url, headers=headers).status_code == 403  # revocado


def test_un_token_para_otra_universidad_no_abre_los_syllabus(api, world):
    origin_id, origin_key = world["origin"]
    token = token_for(api, world["dest"][0], ["syllabus"])["student_auth_token"]
    response = api.get(f"/api/v1/federated/syllabus/{STUDENT_ID}", headers={"X-Node-API-Key": origin_key, "X-Student-Consent-Token": token})
    assert response.status_code == 403 and "esta universidad" in response.json()["detail"]


# ---------------------------------------------------------------- HU-14: homologación


def test_homologacion_exige_su_propio_alcance(api, world):
    token = token_for(api, world["dest"][0], ["syllabus"])["student_auth_token"]  # tiene syllabus pero no homologacion
    assert hom(api, world["dest"][1], token).status_code == 403
    assert hom(api, world["dest"][1], None).status_code == 403


def test_materia_con_los_mismos_temas_se_sugiere_total(api, world):
    token = token_for(api, world["dest"][0], ["homologacion"])["student_auth_token"]
    response = hom(api, world["dest"][1], token)
    assert response.status_code == 200
    calc = by_code(response)["A-CAL"]
    assert calc["decision"] == "SUGERIDA_TOTAL"
    assert calc["similarity"] == 0.9  # temas idénticos (80 %) y nombre parecido, «Cálculo Diferencial» frente a «Cálculo I» (10 %)
    assert calc["match"]["code"] == "B-CAL"
    assert any("Coincidencia" in r for r in calc["reasons"])


def test_diferencia_de_creditos_mayor_a_la_tolerancia_baja_a_parcial(api, world):
    dest_id, dest_key = world["dest"]
    api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": dest_key}, json={"credit_tolerance": 0})
    token = token_for(api, dest_id, ["homologacion"])["student_auth_token"]
    db = by_code(hom(api, dest_key, token))["A-BD"]  # 3 créditos frente a 4
    assert db["decision"] == "SUGERIDA_PARCIAL"
    assert any("créditos" in r for r in db["reasons"])


def test_con_tolerancia_suficiente_el_mismo_caso_es_total(api, world):
    dest_id, dest_key = world["dest"]
    token = token_for(api, dest_id, ["homologacion"])["student_auth_token"]
    assert by_code(hom(api, dest_key, token))["A-BD"]["decision"] == "SUGERIDA_TOTAL"  # tolerancia por defecto: 1


def test_materia_sin_temas_en_comun_no_se_sugiere(api, world):
    token = token_for(api, world["dest"][0], ["homologacion"])["student_auth_token"]
    etica = by_code(hom(api, world["dest"][1], token))["A-ETI"]
    assert etica["decision"] == "NO_SUGERIDA" and etica["similarity"] < 0.35


def test_nota_por_debajo_del_minimo_de_la_universidad_destino(api, world):
    dest_id, dest_key = world["dest"]
    api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": dest_key}, json={"min_grade": 4.8})
    token = token_for(api, dest_id, ["homologacion"])["student_auth_token"]
    calc = by_code(hom(api, dest_key, token))["A-CAL"]
    assert calc["decision"] == "NO_SUGERIDA" and any("nota" in r for r in calc["reasons"])


def test_materia_demasiado_antigua_no_se_sugiere(api, world):
    dest_id, dest_key = world["dest"]
    api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": dest_key}, json={"max_age_years": 2})
    token = token_for(api, dest_id, ["homologacion"])["student_auth_token"]
    old = by_code(hom(api, dest_key, token))["A-OLD"]  # cursada en 2023
    assert old["decision"] == "NO_SUGERIDA" and any("años" in r for r in old["reasons"])


def test_materia_sin_syllabus_no_se_puede_comparar(api, world):
    token = token_for(api, world["dest"][0], ["homologacion"])["student_auth_token"]
    assert by_code(hom(api, world["dest"][1], token))["A-NOSYL"]["decision"] == "SIN_SYLLABUS"


def test_la_materia_repetida_cuenta_una_vez_y_la_en_curso_no_cuenta(api, world):
    token = token_for(api, world["dest"][0], ["homologacion"])["student_auth_token"]
    body = hom(api, world["dest"][1], token).json()
    codes = [s["code"] for s in body["suggestions"]]
    assert codes.count("A-REP") == 1 and "A-CUR" not in codes


def test_el_resumen_cuenta_cada_decision(api, world):
    token = token_for(api, world["dest"][0], ["homologacion"])["student_auth_token"]
    summary = hom(api, world["dest"][1], token).json()["summary"]
    assert summary["SUGERIDA_TOTAL"] >= 2 and summary["NO_SUGERIDA"] >= 1 and summary["SIN_SYLLABUS"] >= 1
    assert summary["credits_suggested_total"] > 0


def test_cada_universidad_aplica_sus_propias_reglas(api, world):
    """El mismo estudiante, evaluado por dos universidades con reglas distintas, recibe resultados distintos."""
    origin_id, origin_key = world["origin"]
    dest_id, dest_key = world["dest"]
    api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": dest_key}, json={"min_grade": 4.8})
    strict = hom(api, dest_key, token_for(api, dest_id, ["homologacion"])["student_auth_token"])
    api.put("/api/v1/node/homologation-rules", headers={"X-Node-API-Key": dest_key}, json={"min_grade": 3.0})
    easy = hom(api, dest_key, token_for(api, dest_id, ["homologacion"])["student_auth_token"])
    assert by_code(strict)["A-CAL"]["decision"] != by_code(easy)["A-CAL"]["decision"]
    assert strict.json()["rules"]["min_grade"] == 4.8


def test_la_homologacion_queda_en_la_auditoria_y_un_token_revocado_se_bloquea(api, stores, world):
    dest_id, dest_key = world["dest"]
    issued = token_for(api, dest_id, ["homologacion"])
    assert hom(api, dest_key, issued["student_auth_token"]).status_code == 200
    assert any(log["reason"].startswith("Homologación") and log["outcome"] == "SUCCESS" for log in stores.audits.list_logs())
    api.post(f"/api/v1/student/tokens/{issued['jti']}/revoke", json=CREDS)
    assert hom(api, dest_key, issued["student_auth_token"]).status_code == 403


# ---------------------------------------------------------------- estado y pantallas


def test_health_devuelve_el_commit_desplegado(api, monkeypatch):
    monkeypatch.setattr(config, "APP_COMMIT", "abc1234")
    assert api.get("/health").json() == {"status": "ok", "commit": "abc1234"}


def test_la_pantalla_de_homologacion_y_el_alcance_del_portal(api):
    page = api.get("/homologacion")
    assert page.status_code == 200 and 'lang="es-CO"' in page.text
    for field in ("api-key", "student-id", "token"):
        assert f'for="{field}"' in page.text
    assert "<script>" not in page.text and " style=" not in page.text
    js = api.get("/static/homologacion.js").text
    assert "/api/v1/federated/homologation/" in js and "innerHTML" not in js
    portal = api.get("/portal-estudiante").text
    assert 'id="scope-syllabus"' in portal and 'id="scope-homologacion"' in portal
    assert 'href="/homologacion"' in api.get("/").text
