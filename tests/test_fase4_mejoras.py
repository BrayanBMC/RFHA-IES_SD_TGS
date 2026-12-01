"""Mejoras de la fase 4: intentos atómicos, tiempo de espera del nodo primario, bitácora de solo anexado
y el generador de estudiantes aleatorios del panel del nodo."""
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import boto3
from moto import mock_aws

from src.app import config
from src.app.main import app
from src.app.repositories import DynamoTokenRepository, get_record_repository
from tests.conftest import STUDENT

ROOT = Path(__file__).resolve().parent.parent
AUTH = "/api/v1/student/auth-token"


# ---------------------------------------------------------------- contador de intentos atómico


def test_20_intentos_simultaneos_solo_revisan_5_claves(api, synced_student):
    """Antes se leía y luego se escribía: una ráfaga podía adivinar más de 5 veces. Ahora el intento se cuenta primero."""
    origin, credentials = synced_student
    body = {"document_number": credentials["document_number"], "password": "clave-equivocada", "target_node_id": origin}
    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(lambda _: api.post(AUTH, json=body).status_code, range(20)))
    assert Counter(statuses) == {401: 4, 429: 16}  # intentos 1 a 4: 401; el 5.º y los demás: bloqueo


def test_con_la_cedula_bloqueada_ni_la_clave_correcta_entra_aunque_llegue_en_paralelo(api, synced_student):
    origin, credentials = synced_student
    wrong = {**credentials, "password": "equivocada-1", "target_node_id": origin}
    right = {**credentials, "target_node_id": origin}
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(lambda _: api.post(AUTH, json=wrong), range(10)))
    assert api.post(AUTH, json=right).status_code == 429


@mock_aws
def test_dynamodb_cuenta_los_intentos_de_forma_atomica(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    boto3.client("dynamodb").create_table(
        TableName="TokensTable",
        KeySchema=[{"AttributeName": "jti", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "jti", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    repo = DynamoTokenRepository("TokensTable")
    assert [repo.count_attempt("LOCK#123456", 2_000_000_000) for _ in range(3)] == [1, 2, 3]
    stored = repo.get("LOCK#123456")
    assert int(stored["ttl"]) == 2_000_000_000 and int(stored["locked_until"]) == 0


# ---------------------------------------------------------------- tiempo de espera del primario


class SlowPrimary:
    """Envuelve el repositorio real para simular un nodo lento o con error."""

    def __init__(self, inner, delay=0.0, fail=False):
        self.inner, self.delay, self.fail = inner, delay, fail

    def get(self, node_id, student_id):
        time.sleep(self.delay)
        if self.fail:
            raise RuntimeError("el nodo no responde")
        return self.inner.get(node_id, student_id)

    def upsert(self, item):
        self.inner.upsert(item)

    def find_by_document(self, document_number):
        return self.inner.find_by_document(document_number)


def consult(api, node, token):
    headers = {"X-Node-API-Key": node[1], "X-Student-Consent-Token": token}
    return api.get(f"/api/v1/federated/academic-history/{STUDENT['student_id']}", headers=headers)


def issue(api, node, creds):
    return api.post(AUTH, json={**creds, "target_node_id": node[0]}).json()["student_auth_token"]


def test_un_primario_lento_pasa_a_la_replica_por_tiempo_de_espera(api, stores, active_node, synced_student, monkeypatch):
    token = issue(api, active_node, synced_student[1])
    monkeypatch.setattr(config, "PRIMARY_TIMEOUT_SECONDS", 0.05)
    app.dependency_overrides[get_record_repository] = lambda: SlowPrimary(stores.records, delay=0.6)
    started = time.time()
    response = consult(api, active_node, token)
    assert response.status_code == 200
    assert response.headers["x-data-source"] == "Replica"
    assert time.time() - started < 0.5  # no esperó a que terminara el primario
    assert any("tiempo de espera" in log["reason"] for log in stores.audits.list_logs())


def test_un_primario_con_error_pasa_a_la_replica(api, stores, active_node, synced_student):
    token = issue(api, active_node, synced_student[1])
    app.dependency_overrides[get_record_repository] = lambda: SlowPrimary(stores.records, fail=True)
    response = consult(api, active_node, token)
    assert response.headers["x-data-source"] == "Replica"
    assert any("error del nodo" in log["reason"] for log in stores.audits.list_logs())


def test_un_primario_rapido_sigue_respondiendo_como_primary(api, stores, active_node, synced_student, monkeypatch):
    token = issue(api, active_node, synced_student[1])
    monkeypatch.setattr(config, "PRIMARY_TIMEOUT_SECONDS", 2.0)
    app.dependency_overrides[get_record_repository] = lambda: SlowPrimary(stores.records, delay=0.01)
    assert consult(api, active_node, token).headers["x-data-source"] == "Primary"


def test_el_tiempo_de_espera_por_defecto_es_de_2_segundos():
    assert config.PRIMARY_TIMEOUT_SECONDS == 2.0


# ---------------------------------------------------------------- bitácora de solo anexado


def test_la_lambda_solo_puede_anexar_y_leer_la_bitacora():
    template = (ROOT / "template.yaml").read_text(encoding="utf-8")
    assert not re.search(r"DynamoDBCrudPolicy:\s*\n\s*TableName: !Ref AuditLogsTable", template)
    statement = template.split("!GetAtt AuditLogsTable.Arn")[0].rsplit("Statement:", 1)[1]
    assert "dynamodb:PutItem" in statement
    for forbidden in ("UpdateItem", "DeleteItem", "dynamodb:*", "BatchWriteItem"):
        assert forbidden not in statement


# ---------------------------------------------------------------- estudiantes aleatorios (panel del nodo)


def test_el_panel_tiene_el_boton_de_estudiantes_aleatorios(api):
    page = api.get("/panel-nodo").text
    assert 'id="btn-random"' in page and 'for="random-count"' in page and 'id="random-rows"' in page
    js = api.get("/static/panel-nodo.js").text
    assert "/api/v1/node/syllabus" in js and "/api/v1/node/sync-records" in js
    assert "Math.random" in js and "innerHTML" not in js and "localStorage" not in js


def test_la_api_acepta_el_formato_que_genera_el_boton(api, stores, active_node):
    """Mismo formato que arma panel-nodo.js: versión de syllabus, materia retirada, reprobada y en curso."""
    node_id, key = active_node
    record = {
        "student_id": "20241234567", "document_number": "1099887766", "full_name": "Ana Prueba Aleatoria",
        "program": "Ingeniería en Telemática", "academic_status": "ACTIVO", "password": "Demo-7766-42",
        "courses": [
            {"code": "TEL-101", "name": "Cálculo Diferencial", "credits": 3, "grade": 4.3, "semester": "2024-1", "syllabus_version": 1},
            {"code": "TEL-102", "name": "Álgebra Lineal", "credits": 3, "grade": 2.4, "semester": "2024-1", "syllabus_version": 1},
            {"code": "TEL-103", "name": "Fundamentos de Programación", "credits": 3, "grade": None, "semester": "2024-1", "syllabus_version": 1, "withdrawn": True},
            {"code": "TEL-201", "name": "Cálculo Integral", "credits": 3, "grade": None, "semester": "2024-2", "syllabus_version": 1},
        ],
    }
    response = api.post("/api/v1/node/sync-records", headers={"X-Node-API-Key": key}, json={"records": [record]})
    assert response.status_code == 200 and response.json()["created"] == 1
    statuses = [c["status"] for c in stores.records.get(node_id, "20241234567")["courses"]]
    assert statuses == ["APROBADA", "REPROBADA", "RETIRADA", "EN_CURSO"]
