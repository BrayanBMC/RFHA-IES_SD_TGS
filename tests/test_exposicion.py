"""Modo Exposición: el módulo existe, está aislado, no filtra secretos, explica cada paso y cubre toda la API."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from src.app import config
from src.app.exposicion.cobertura import COVERED, EXCLUDED, IGNORED_PREFIXES
from src.app.exposicion.router import STATIC_DIR
from src.app.main import app
from src.app.models import SyncRequest, Syllabus

PASOS = json.loads((STATIC_DIR / "pasos.json").read_text(encoding="utf-8"))
JS = (STATIC_DIR / "exposicion.js").read_text(encoding="utf-8")
HTML = (STATIC_DIR / "exposicion.html").read_text(encoding="utf-8")
CSS = (STATIC_DIR / "exposicion.css").read_text(encoding="utf-8")
BLOQUES = ("titulo", "problema", "hacer", "esperado", "dentro", "demuestra", "notas", "recorte")


def test_el_menu_de_inicio_tiene_la_opcion_modo_exposicion(api):
    page = api.get("/").text
    assert 'href="/exposicion"' in page and "Modo Exposición" in page


def test_la_pagina_y_sus_archivos_se_sirven_con_politica_de_seguridad(api):
    page = api.get("/exposicion")
    assert page.status_code == 200 and "Modo Exposición" in page.text
    assert "script-src 'self'" in page.headers["content-security-policy"]
    for name in ("exposicion.js", "exposicion.css", "pasos.json", "datos.js", "ejemplo.js"):
        assert api.get(f"/exposicion/static/{name}").status_code == 200


def test_no_usa_librerias_externas_ni_codigo_inseguro():
    for text in (HTML, JS, CSS):
        assert not re.search(r"https?://", text)  # funciona sin internet
    assert "innerHTML" not in JS and "eval(" not in JS and "document.write" not in JS
    assert 'style="' not in HTML  # la política de seguridad no permite estilos en línea


def test_ningun_secreto_llega_al_navegador(api, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_KEY", "clave-admin-secreta-de-prueba")
    for path in ("/exposicion", "/exposicion/static/exposicion.js", "/exposicion/static/pasos.json", "/exposicion/api/cobertura"):
        assert "clave-admin-secreta-de-prueba" not in api.get(path).text
    assert "X-Admin-Key" not in JS and "ADMIN_KEY" not in JS


def test_solo_se_aprueban_nodos_de_demostracion(api, pending_node):
    # pending_node es una universidad «real» (sin prefijo DEMO-): el módulo no puede aprobarla
    assert api.post(f"/exposicion/api/approve/{pending_node}").status_code == 403
    assert api.post("/exposicion/api/approve/IES-00000000").status_code == 404
    assert api.post("/exposicion/api/approve/no-es-un-id").status_code == 404


def test_un_nodo_demo_se_aprueba_una_sola_vez(api):
    node = {"nit": "900123456", "name": "DEMO-abcde Universidad Origen", "domain": "demo-abcde-a.example.com", "contact_email": "demo@demo-abcde-a.example.com"}
    node_id = api.post("/api/v1/nodes/register", json=node).json()["node_id"]
    first = api.post(f"/exposicion/api/approve/{node_id}")
    assert first.status_code == 200 and first.json()["api_key"]
    assert api.post(f"/exposicion/api/approve/{node_id}").status_code == 409


# ---------------------------------------------------------------- explicación de los pasos


def test_cada_paso_tiene_todos_sus_bloques_de_explicacion():
    ids = [p["id"] for p in PASOS]
    assert len(ids) == len(set(ids))
    for paso in PASOS:
        for bloque in BLOQUES:
            assert str(paso[bloque]).strip(), f"{paso['id']}: bloque «{bloque}» vacío"
        assert paso["glosario"] and all(g["termino"].strip() and g["definicion"].strip() for g in paso["glosario"])
        assert paso["componentes"] and paso["ruta"] in ("corta", "completa")
        assert all(dep in ids for dep in paso["requiere"])
        assert f"RUNNERS.{paso['id']} = " in JS, f"{paso['id']} no tiene lógica en exposicion.js"


def test_la_ruta_corta_cabe_en_diez_minutos():
    corta = sum(p["tiempo"] for p in PASOS if p["ruta"] == "corta")
    assert 0 < corta <= 540  # 9 minutos de pasos y al menos 1 de margen


# ---------------------------------------------------------------- cobertura


def _rutas_de_negocio() -> set[str]:
    found = set()
    for route in app.routes:
        if not getattr(route, "include_in_schema", False) or route.path.startswith(IGNORED_PREFIXES):
            continue
        for method in route.methods - {"HEAD", "OPTIONS"}:
            found.add(f"{method} {route.path}")
    return found


def test_toda_ruta_de_la_api_esta_cubierta_o_excluida_con_motivo():
    reales = _rutas_de_negocio()
    declaradas = set(COVERED) | set(EXCLUDED)
    assert reales - declaradas == set(), "rutas nuevas sin cubrir ni excluir en cobertura.py"
    assert declaradas - reales == set(), "entradas de cobertura.py que ya no existen en la API"
    assert not set(COVERED) & set(EXCLUDED)
    assert all(str(motivo).strip() for motivo in EXCLUDED.values())


def test_lo_cubierto_se_usa_de_verdad_en_el_codigo_de_la_demostracion():
    ids = {p["id"] for p in PASOS}
    for ruta, info in COVERED.items():
        assert info["paso"] in ids, ruta
        assert info["fragmento"] in JS, f"{ruta}: exposicion.js no llama a {info['fragmento']}"


def test_endpoint_de_cobertura(api):
    body = api.get("/exposicion/api/cobertura").json()
    assert body["total"] == len(COVERED) + len(EXCLUDED) and set(body["covered"]) == set(COVERED)


# ---------------------------------------------------------------- los datos que arma la demostración son válidos


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_los_datos_de_la_demostracion_son_validos_y_el_flujo_completo_funciona(api, tmp_path):
    script = (
        (STATIC_DIR / "catalogo_ejemplo.js").read_text(encoding="utf-8")
        + (STATIC_DIR / "datos.js").read_text(encoding="utf-8")
        + '\nconst est = {id: "91234567890", doc: "8123456789", pwd: "Demo-abcde-2026", name: "Estudiante Demo ABCDE"};'
        + "\nconsole.log(JSON.stringify({catalogos: catalogos(), reglas: reglasDestino(), estudiante: estudianteDemo(est), alumnos: estudiantesAleatorios(90)}));"
    )
    file = tmp_path / "datos.js"
    file.write_text(script, encoding="utf-8")
    out = subprocess.run(["node", str(file)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr[-800:]
    data = json.loads(out.stdout)
    for item in data["catalogos"]["origen"] + data["catalogos"]["destino"]:
        Syllabus(**item)  # horas = créditos × 48 y evaluación = 100
    SyncRequest(records=[data["estudiante"]])

    def nodo(nit, nombre, sufijo):
        body = {"nit": nit, "name": nombre, "domain": f"demo-abcde-{sufijo}.example.com", "contact_email": f"demo@demo-abcde-{sufijo}.example.com"}
        node_id = api.post("/api/v1/nodes/register", json=body).json()["node_id"]
        return node_id, {"X-Node-API-Key": api.post(f"/exposicion/api/approve/{node_id}").json()["api_key"]}

    origen, key_a = nodo("900000001", "DEMO-abcde Universidad Origen", "a")
    destino, key_b = nodo("900000002", "DEMO-abcde Universidad Destino", "b")
    assert api.post("/api/v1/node/sync-records", headers=key_a, json={"records": [data["estudiante"]]}).json()["created"] == 1
    assert api.post("/api/v1/node/syllabus", headers=key_a, json={"syllabi": data["catalogos"]["origen"]}).status_code == 200
    assert api.post("/api/v1/node/syllabus", headers=key_b, json={"syllabi": data["catalogos"]["destino"]}).status_code == 200
    assert api.put("/api/v1/node/homologation-rules", headers=key_b, json=data["reglas"]).status_code == 200

    # estudiantes al azar en distintos semestres: válidos, y cada uno con su plan de estudios completo (vistas y pendientes)
    alumnos = data["alumnos"]
    SyncRequest(records=alumnos)
    assert api.post("/api/v1/node/sync-records", headers=key_a, json={"records": alumnos}).status_code == 200
    semestre_de = {s["code"]: s["semester"] for s in data["catalogos"]["origen"]}
    assert len(semestre_de) == 40 and set(semestre_de.values()) == set(range(1, 9))  # 8 semestres × 5 asignaturas
    assert all(list(semestre_de.values()).count(n) == 5 for n in range(1, 9))
    por_tipo = {}
    for alumno in alumnos:
        nivel = max(semestre_de[c["code"]] for c in alumno["courses"])
        por_tipo.setdefault((nivel, alumno["academic_status"]), alumno)
        assert all(c["semester"] <= "2026-2" for c in alumno["courses"])  # ningún periodo futuro
    assert set(por_tipo) == {(n, "ACTIVO") for n in range(1, 9)} | {(8, "GRADUADO")}
    for (nivel, estado), alumno in por_tipo.items():
        acceso = {"document_number": alumno["document_number"], "password": alumno["password"]}
        permiso = api.post("/api/v1/student/auth-token", json={**acceso, "target_node_id": destino}).json()["student_auth_token"]
        plan = api.get(f"/api/v1/federated/curriculum/{alumno['student_id']}", headers={**key_b, "X-Student-Consent-Token": permiso}).json()
        assert plan["summary"]["plan_courses"] == 40 and sum(plan["summary"]["counts"].values()) == 40
        assert plan["summary"]["counts"]["PENDIENTE"] == (0 if estado == "GRADUADO" else 5 * (8 - nivel)), (nivel, estado)
        assert plan["summary"]["plan_semesters"] == 8 and plan["program"] == "Ingeniería en Telemática"
        assert plan["faculty"] and plan["origin_node_name"].startswith("DEMO-abcde")
        assert [c["plan_semester"] for c in plan["courses"]] == sorted(c["plan_semester"] for c in plan["courses"])

    credenciales = {"document_number": "8123456789", "password": "Demo-abcde-2026"}
    token = api.post("/api/v1/student/auth-token", json={**credenciales, "target_node_id": destino, "scopes": ["historial", "syllabus", "homologacion"]}).json()
    headers = {**key_b, "X-Student-Consent-Token": token["student_auth_token"]}
    history = api.get("/api/v1/federated/academic-history/91234567890", headers=headers)
    assert history.status_code == 200 and history.headers["x-data-source"] == "Primary"
    caido = api.get("/api/v1/federated/academic-history/91234567890", headers={**headers, "X-Simulate-Down": "true"})
    assert caido.status_code == 200 and caido.headers["x-data-source"] == "Replica"

    homologacion = api.get("/api/v1/federated/homologation/91234567890", headers=headers).json()
    aprobadas = {c["code"] for c in data["estudiante"]["courses"] if c["grade"] is not None and c["grade"] >= 3.0}
    assert {s["code"] for s in homologacion["suggestions"]} == aprobadas  # una sugerencia por asignatura aprobada
    assert homologacion["summary"]["SUGERIDA_TOTAL"] > 0  # Telemática (UD) y Sistemas (UN) comparten asignaturas
    assert api.get("/api/v1/federated/syllabus/91234567890", headers=headers).status_code == 200

    limitado = api.post("/api/v1/student/auth-token", json={**credenciales, "target_node_id": destino, "scopes": ["historial"]}).json()
    solo_historial = {**key_b, "X-Student-Consent-Token": limitado["student_auth_token"]}
    assert api.get("/api/v1/federated/homologation/91234567890", headers=solo_historial).status_code == 403

    # los cinco bloqueos del paso «bloqueos»
    assert api.get("/api/v1/federated/academic-history/91234567890", headers=key_b).status_code == 403
    assert api.get("/api/v1/federated/academic-history/91234567890", headers={**key_b, "X-Student-Consent-Token": "falso.falso.falso"}).status_code == 403
    assert api.get("/api/v1/federated/academic-history/91234567890", headers={**key_a, "X-Student-Consent-Token": token["student_auth_token"]}).status_code == 403
    assert api.get("/api/v1/federated/academic-history/00000000000", headers=headers).status_code == 403
    assert api.get("/api/v1/federated/academic-history/91234567890", headers={"X-Student-Consent-Token": token["student_auth_token"]}).status_code == 403

    # revocación
    assert api.post(f"/api/v1/student/tokens/{token['jti']}/revoke", json=credenciales).status_code == 200
    assert api.get("/api/v1/federated/academic-history/91234567890", headers=headers).status_code == 403
    logs = api.get("/api/v1/audit/logs?limit=50", headers=key_b).json()
    assert logs["total"] >= 4 and {"SUCCESS", "DENIED"} <= {entry["outcome"] for entry in logs["logs"]}


def test_el_catalogo_de_ejemplo_es_el_de_los_datos_de_prueba_y_es_valido():
    """catalogo_ejemplo.js es un plan real de 8 semestres; si cambian los datos de prueba hay que regenerarlo."""
    from scripts.exportar_catalogo_ejemplo import contenido, texto

    assert (STATIC_DIR / "catalogo_ejemplo.js").read_text(encoding="utf-8") == texto(), "ejecute python scripts/exportar_catalogo_ejemplo.py"
    datos = contenido()
    for rol in ("origen", "destino"):
        for item in datos[rol]["syllabi"]:
            Syllabus(**item)
        vigentes = {s["code"] for s in datos[rol]["syllabi"] if s["valid_until"] is None}
        assert len(vigentes) == 40 and datos[rol]["universidad"] and datos[rol]["facultad"]
    assert len(datos["origen"]["syllabi"]) <= 100 and len(datos["destino"]["syllabi"]) <= 100  # caben en una sola publicación
