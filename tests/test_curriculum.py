"""Plan de estudios completo del estudiante: materias vistas y materias que le faltan."""
import pytest

from src.app.main import app
from src.app.repositories import InMemoryRecordRepository, get_record_repository
from tests.test_hu11_14_syllabus import CALC, CREDS, DB, STUDENT_ID, course, new_node, publish, syllabus, token_for

PROGRAMA = "Programa de Pruebas"
PLAN = f"/api/v1/federated/curriculum/{STUDENT_ID}"


@pytest.fixture
def plan_world(api):
    """Origen con un plan de 4 materias (2 semestres) y otra de un programa distinto; el estudiante vio solo algunas."""
    origin_id, origin_key = new_node(api, "899999063-3", "Universidad Origen")
    dest_id, dest_key = new_node(api, "860007386", "Universidad Destino")
    publish(api, origin_key,
            syllabus("P-1", "Cálculo Diferencial", CALC, semester=1),
            syllabus("P-2", "Bases de Datos", DB, semester=1),
            syllabus("P-3", "Cálculo Integral", CALC, semester=2),
            syllabus("P-4", "Bases de Datos Avanzadas", DB, semester=2, credits=4),
            syllabus("OTRO-1", "Materia de otro programa", CALC, program="Otro Programa"),
            syllabus("P-OLD", "Materia retirada del plan", CALC, valid_until=2022))
    student = {
        "student_id": STUDENT_ID, "document_number": CREDS["document_number"], "full_name": "Estudiante de Prueba",
        "program": PROGRAMA, "password": CREDS["password"],
        "courses": [
            course("P-1", "Cálculo Diferencial", 4.0, "2025-1", version=1),
            course("P-2", "Bases de Datos", 2.0, "2025-1", version=1),
            course("P-2", "Bases de Datos", 3.5, "2025-2", version=1),
            course("P-3", "Cálculo Integral", None, "2026-1", version=1),
            course("VIEJA-9", "Materia que ya no está en el plan", 4.5, "2021-1"),
        ],
    }
    assert api.post("/api/v1/node/sync-records", headers={"X-Node-API-Key": origin_key}, json={"records": [student]}).status_code == 200
    return {"origin": (origin_id, origin_key), "dest": (dest_id, dest_key)}


def consult(api, world, scopes=None):
    token = token_for(api, world["dest"][0], scopes)["student_auth_token"]
    return api.get(PLAN, headers={"X-Node-API-Key": world["dest"][1], "X-Student-Consent-Token": token})


def test_el_plan_muestra_las_materias_vistas_y_las_pendientes(api, plan_world):
    response = consult(api, plan_world)
    assert response.status_code == 200
    body = response.json()
    rows = {r["code"]: r for r in body["courses"]}
    assert rows["P-1"]["status"] == "APROBADA" and rows["P-1"]["grade"] == 4.0 and rows["P-1"]["term"] == "2025-1"
    assert rows["P-2"]["status"] == "APROBADA" and rows["P-2"]["attempts"] == 2 and rows["P-2"]["term"] == "2025-2"  # reprobó y luego aprobó
    assert rows["P-3"]["status"] == "EN_CURSO" and rows["P-3"]["grade"] is None
    assert rows["P-4"]["status"] == "PENDIENTE" and rows["P-4"]["term"] is None and rows["P-4"]["attempts"] == 0
    assert body["student_name"] == "Estudiante de Prueba" and body["data_source"] == "Primary"


def test_el_plan_solo_incluye_el_programa_del_estudiante_y_versiones_vigentes(api, plan_world):
    codes = [r["code"] for r in consult(api, plan_world).json()["courses"] if r["in_plan"]]
    assert codes == ["P-1", "P-2", "P-3", "P-4"]  # ordenadas por semestre del plan; sin OTRO-1 ni P-OLD


def test_las_materias_cursadas_que_ya_no_estan_en_el_plan_se_muestran_aparte(api, plan_world):
    rows = consult(api, plan_world).json()["courses"]
    vieja = next(r for r in rows if r["code"] == "VIEJA-9")
    assert vieja["in_plan"] is False and vieja["plan_semester"] is None and vieja["status"] == "APROBADA"
    assert rows[-1]["code"] == "VIEJA-9"  # al final


def test_el_resumen_calcula_creditos_y_avance(api, plan_world):
    summary = consult(api, plan_world).json()["summary"]
    assert summary["plan_courses"] == 4
    assert summary["counts"] == {"APROBADA": 2, "EN_CURSO": 1, "REPROBADA": 0, "RETIRADA": 0, "PENDIENTE": 1}
    assert summary["credits_total"] == 13 and summary["credits_approved"] == 6
    assert summary["progress_percent"] == pytest.approx(46.2, abs=0.05)
    assert summary["current_plan_semester"] == 2


def test_el_plan_exige_las_mismas_garantias_que_el_historial(api, plan_world):
    dest_key = plan_world["dest"][1]
    assert api.get(PLAN, headers={"X-Node-API-Key": dest_key}).status_code == 403  # sin token
    assert api.get(PLAN, headers={"X-Student-Consent-Token": "x.y.z"}).status_code == 403  # sin API Key
    other = token_for(api, plan_world["dest"][0])["student_auth_token"]
    origin_key = plan_world["origin"][1]  # token emitido para el destino, usado por otra universidad
    assert api.get(PLAN, headers={"X-Node-API-Key": origin_key, "X-Student-Consent-Token": other}).status_code == 403
    assert api.get("/api/v1/federated/curriculum/00000000000", headers={"X-Node-API-Key": dest_key, "X-Student-Consent-Token": other}).status_code == 403


def test_el_plan_queda_en_la_bitacora(api, plan_world):
    consult(api, plan_world)
    logs = api.get("/api/v1/audit/logs", headers={"X-Node-API-Key": plan_world["dest"][1]}).json()["logs"]
    assert any(log["reason"].startswith("Plan de estudios") and log["outcome"] == "SUCCESS" for log in logs)


def test_el_plan_responde_desde_la_replica_si_el_primario_no_tiene_el_historial(api, plan_world):
    token = token_for(api, plan_world["dest"][0])["student_auth_token"]
    app.dependency_overrides[get_record_repository] = lambda: InMemoryRecordRepository()  # primario vacío (después de iniciar sesión)
    response = api.get(PLAN, headers={"X-Node-API-Key": plan_world["dest"][1], "X-Student-Consent-Token": token})
    assert response.status_code == 200 and response.json()["data_source"] == "Replica"
