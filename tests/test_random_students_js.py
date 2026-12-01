"""Ejecuta de verdad el generador de estudiantes aleatorios de panel-nodo.js (con Node) y valida lo que produce
con los mismos modelos que usa la API. Se omite si Node no está instalado."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.seed_data.builder import build_catalog
from src.app.models import SyncRequest

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "src" / "app" / "static" / "panel-nodo.js").read_text(encoding="utf-8")
SUMMARY_FIELDS = ("code", "name", "program", "semester", "credits", "version", "valid_from", "valid_until")

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")


def run_generator(tmp_path, syllabi, count):
    """Extrae del archivo real los datos y funciones del generador y los ejecuta sin navegador."""
    # el prefijo «//» comenta el resto de la línea del encabezado que queda al cortar el texto
    data = "//" + JS.split("// ---- Generador de datos de ejemplo")[1].split("function generateExample")[0]
    helpers = "//" + JS.split("// ---- Estudiantes aleatorios")[1].split("function showRandomResult")[0]
    script = f"""
const catalog = {json.dumps(syllabi)};
{data}
{helpers}
const programs = [...groupByProgram(catalog)];
const used = new Set();
const students = Array.from({{ length: {count} }}, () => {{
  const [name, byCode] = _rnd(programs);
  const {{ _done, ...record }} = randomStudent(name, byCode, used);
  return record;
}});
console.log(JSON.stringify(students));
"""
    path = tmp_path / "gen.js"
    path.write_text(script, encoding="utf-8")
    out = subprocess.run(["node", str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def catalog_summary():
    return [{k: s[k] for k in SUMMARY_FIELDS} for s in build_catalog()["UD"]]


def test_los_estudiantes_generados_pasan_la_validacion_de_la_api(tmp_path, catalog_summary):
    students = run_generator(tmp_path, catalog_summary, 60)
    SyncRequest(records=students[:60])  # lanza si algún dato no cumple las reglas de la API


def test_cada_ejecucion_genera_estudiantes_nuevos_y_distintos(tmp_path, catalog_summary):
    first = run_generator(tmp_path, catalog_summary, 10)
    second = run_generator(tmp_path, catalog_summary, 10)
    ids = {s["student_id"] for s in first + second}
    documents = {s["document_number"] for s in first + second}
    assert len(ids) == 20 and len(documents) == 20  # nunca se repiten entre ejecuciones
    assert {s["full_name"] for s in first} != {s["full_name"] for s in second}


def test_hay_variedad_de_programas_semestres_y_syllabus(tmp_path, catalog_summary):
    students = run_generator(tmp_path, catalog_summary, 200)  # muestra grande: el generador es aleatorio
    assert len({s["program"] for s in students}) == 2  # los 2 programas de la universidad
    semesters = {len({c["semester"] for c in s["courses"]}) for s in students}
    assert len(semesters) >= 4  # distinta cantidad de periodos cursados
    assert len({len(s["courses"]) for s in students}) >= 6  # distinta cantidad de materias
    codes = {c["code"] for s in students for c in s["courses"]}
    assert len(codes) >= 40  # materias (syllabus) distintas
    assert {s["academic_status"] for s in students} >= {"ACTIVO", "GRADUADO"}
    courses = [c for s in students for c in s["courses"]]
    assert any(c.get("withdrawn") for c in courses) and any(c["grade"] is not None and c["grade"] < 3.0 for c in courses)
    assert any(c["grade"] is None and not c.get("withdrawn") for c in courses)  # materias en curso


def test_cada_materia_apunta_al_syllabus_y_version_vigentes_ese_anio(tmp_path, catalog_summary):
    students = run_generator(tmp_path, catalog_summary, 60)
    versions = {}
    for s in catalog_summary:
        versions.setdefault(s["code"], []).append(s)
    for student in students:
        for course in student["courses"]:
            year = int(course["semester"][:4])
            match = next(v for v in versions[course["code"]] if v["version"] == course["syllabus_version"])
            assert match["name"] == course["name"] and match["credits"] == course["credits"]
            if len(versions[course["code"]]) > 1:
                expected = next(v for v in versions[course["code"]] if v["valid_from"] <= year and (v["valid_until"] is None or year <= v["valid_until"]))
                assert expected["version"] == course["syllabus_version"]
            assert year <= 2026
