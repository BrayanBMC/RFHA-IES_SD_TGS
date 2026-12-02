"""Botón «Cargar ejemplo válido» en cada módulo de la aplicación, y ortografía de lo que se muestra al público."""
import re
from pathlib import Path

import pytest

from src.app import config
from src.app.exposicion.router import STATIC_DIR as EXPOSICION_STATIC
from src.app.main import PAGES, STATIC_DIR

ROOT = Path(__file__).resolve().parent.parent
EJEMPLO_JS = (EXPOSICION_STATIC / "ejemplo.js").read_text(encoding="utf-8")
DATOS_JS = (EXPOSICION_STATIC / "datos.js").read_text(encoding="utf-8")
MODULOS = {path: file for path, file in PAGES.items() if path != "/"}  # todo lo que no es el menú de inicio


def _bloques_de_modulos() -> dict[str, str]:
    """Texto de cada entrada del objeto MODULOS de ejemplo.js, por ruta."""
    cuerpo = EJEMPLO_JS.split("const MODULOS = {", 1)[1].split("function instalar()", 1)[0]
    partes = re.split(r'\n    "(/[a-z-]+)": \{', cuerpo)
    return {partes[i]: partes[i + 1] for i in range(1, len(partes), 2)}


def test_cada_modulo_tiene_su_boton_cargar_ejemplo_valido():
    assert set(_bloques_de_modulos()) == set(MODULOS), "un módulo de PAGES no tiene (o tiene de más) su ejemplo en ejemplo.js"


@pytest.mark.parametrize("path,file", sorted(MODULOS.items()))
def test_la_pagina_carga_los_datos_y_el_ejemplo(path, file, api):
    html = (STATIC_DIR / file).read_text(encoding="utf-8")
    catalogo, datos, ejemplo = "/exposicion/static/catalogo_ejemplo.js", "/exposicion/static/datos.js", "/exposicion/static/ejemplo.js"
    assert catalogo in html and datos in html and ejemplo in html
    assert html.index(catalogo) < html.index(datos) < html.index(ejemplo)
    assert api.get(path).status_code == 200


@pytest.mark.parametrize("path,file", sorted(MODULOS.items()))
def test_los_campos_que_rellena_el_ejemplo_existen_en_la_pagina(path, file):
    html = (STATIC_DIR / file).read_text(encoding="utf-8")
    bloque = _bloques_de_modulos()[path]
    selectores = set(re.findall(r'"#([\w-]+)"', bloque))
    assert selectores, "el ejemplo no usa ningún campo de la pantalla"
    for selector in selectores:
        assert f'id="{selector}"' in html, f"{path}: el ejemplo usa #{selector}, que no existe en {file}"


def test_los_ejemplos_traen_varios_estudiantes_al_azar_de_distintos_semestres():
    assert "estudiantesAleatorios(ALUMNOS_POR_ESCENA" in EJEMPLO_JS and "const ALUMNOS_POR_ESCENA = 7" in EJEMPLO_JS
    assert EJEMPLO_JS.count("alumnoAlAzar(") >= 5  # consulta, homologación, portal y auditoría eligen un estudiante al azar
    assert "estudiantesAleatorios(5" in EJEMPLO_JS  # el panel del nodo carga varios a la vez


def test_el_boton_que_ya_existia_en_el_panel_del_nodo_se_llama_cargar_ejemplo_valido():
    html = (STATIC_DIR / "panel-nodo.html").read_text(encoding="utf-8")
    assert 'id="btn-example">Cargar ejemplo válido<' in html


def test_los_scripts_de_ejemplo_no_usan_codigo_inseguro_ni_internet():
    for texto in (EJEMPLO_JS, DATOS_JS):
        assert "innerHTML" not in texto and "eval(" not in texto and not re.search(r"https?://", texto)


# ---------------------------------------------------------------- clave del administrador para el ejemplo


def test_el_ejemplo_de_administracion_obtiene_la_clave_del_servidor(api, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_KEY", "clave-admin-de-prueba-ejemplo")
    respuesta = api.get("/exposicion/api/ejemplo/clave-admin")
    assert respuesta.status_code == 200 and respuesta.json() == {"admin_key": "clave-admin-de-prueba-ejemplo"}
    assert respuesta.headers["cache-control"] == "no-store"


def test_la_clave_del_ejemplo_se_puede_apagar_y_nunca_viaja_en_archivos_estaticos(api, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_KEY", "clave-admin-de-prueba-ejemplo")
    monkeypatch.setenv("EXPOSICION_CLAVE_ADMIN", "0")
    assert api.get("/exposicion/api/ejemplo/clave-admin").status_code == 404
    for name in ("ejemplo.js", "datos.js", "exposicion.js"):
        assert "clave-admin-de-prueba-ejemplo" not in api.get(f"/exposicion/static/{name}").text


def test_sin_clave_configurada_el_endpoint_no_responde(api, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_KEY", "")
    assert api.get("/exposicion/api/ejemplo/clave-admin").status_code == 404


# ---------------------------------------------------------------- ortografía


def test_el_termino_del_proyecto_siempre_se_escribe_syllabus():
    """El equipo escribe «syllabus» (no «sílabo», «silabo» ni «sillabo») en pantallas, documentos, pruebas y scripts."""
    otras_escrituras = re.compile(r"s[ií]l{1,2}abos?", re.IGNORECASE)
    erroneos = []
    for carpeta in ("src", "docs", "tests", "scripts"):
        for archivo in (ROOT / carpeta).rglob("*"):
            if archivo.name == "GLOSARIO_TERMINOS.md":  # el glosario cita las formas que no se deben usar
                continue
            if archivo.suffix in {".py", ".md", ".js", ".html", ".json", ".ps1", ".yaml"} and archivo != Path(__file__) and "__pycache__" not in archivo.parts:
                if otras_escrituras.search(archivo.read_text(encoding="utf-8", errors="ignore")):
                    erroneos.append(str(archivo.relative_to(ROOT)))
    assert erroneos == []
