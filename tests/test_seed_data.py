"""Valida los datos de prueba de syllabus (scripts/seed_data) sin tocar la app ni AWS."""
import pytest

from scripts.seed_data.builder import build_catalog, build_rules, build_students
from src.app.models import HomologationRules, Syllabus

CATALOG = build_catalog()
STUDENTS = build_students()
ALL = [item for items in CATALOG.values() for item in items]


def test_hay_4_universidades_y_8_programas():
    assert len(CATALOG) == 4
    assert len({(ies, s["program"]) for ies, items in CATALOG.items() for s in items}) == 8


def test_cada_programa_tiene_8_semestres_y_creditos_realistas():
    for ies, items in CATALOG.items():
        for program in {s["program"] for s in items}:
            current = [s for s in items if s["program"] == program and s["valid_until"] is None]
            assert {s["semester"] for s in current} == set(range(1, 9))
            assert len(current) == 40
            assert 100 <= sum(s["credits"] for s in current) <= 150, (ies, program)


@pytest.mark.parametrize("item", ALL, ids=lambda s: f"{s['code']}-v{s['version']}")
def test_cada_syllabus_cumple_el_esquema_y_las_reglas(item):
    syllabus = Syllabus(**item)  # horas = créditos × 48 y evaluación = 100 %
    assert syllabus.synthetic is True
    assert len(item["units"]) >= 2 and len(item["learning_outcomes"]) >= 3
    assert "lorem" not in item["description"].lower()


def test_los_codigos_y_versiones_no_se_repiten():
    for items in CATALOG.values():
        keys = [(s["code"], s["version"]) for s in items]
        assert len(keys) == len(set(keys))


def test_los_prerrequisitos_existen_y_son_de_semestres_anteriores():
    for items in CATALOG.values():
        semester = {s["code"]: s["semester"] for s in items}
        for s in items:
            for req in s["prerequisites"]:
                assert req in semester, f"{s['code']} pide {req}, que no existe"
                assert semester[req] < s["semester"], f"ciclo o requisito posterior en {s['code']}"


def test_hay_materias_con_dos_versiones_y_la_vieja_ya_no_rige():
    versioned = [s for s in ALL if s["version"] == 2]
    assert len(versioned) >= 10
    old = [s for s in ALL if s["version"] == 1 and s["valid_until"] is not None]
    assert len(old) == len(versioned)


def test_la_misma_materia_se_parece_distinto_entre_universidades():
    """Hay coincidencias altas, medias y bajas: requisito para probar la homologación."""
    from src.app.syllabus import similarity

    def find(ies, name):
        return next(s for s in CATALOG[ies] if s["name"] == name and s["valid_until"] is None)

    scores = [similarity(find("UD", "Cálculo Diferencial"), find(other, "Cálculo Diferencial")) for other in ("UN", "PUJ", "UA")]
    assert scores == sorted(scores, reverse=True) and scores[0] > 0.5 and scores[-1] < scores[0]
    different = similarity(find("UD", "Cálculo Diferencial"), find("UN", "Sistemas Operativos"))
    assert different < 0.2


def test_hay_12_o_mas_estudiantes_con_trayectorias_distintas():
    students = [s for items in STUDENTS.values() for s in items]
    assert len(students) >= 12
    assert {s["academic_status"] for s in students} == {"ACTIVO", "GRADUADO", "RETIRADO"}
    courses = [c for s in students for c in s["courses"]]
    assert any(c.get("withdrawn") for c in courses)
    assert any(c["grade"] is not None and c["grade"] < 3.0 for c in courses)
    assert any("doble programa" in s["program"] for s in students)
    assert len({s["document_number"] for s in students}) == len(students)


def test_todas_las_materias_del_historial_apuntan_a_un_syllabus_existente():
    for ies, records in STUDENTS.items():
        index = {(s["code"], s["version"]): s for s in CATALOG[ies]}
        for record in records:
            assert len(record["courses"]) <= 80
            for c in record["courses"]:
                found = index.get((c["code"], c["syllabus_version"]))
                assert found is not None, f"{record['full_name']}: {c['code']} v{c['syllabus_version']}"
                assert found["name"] == c["name"] and found["credits"] == c["credits"]


def test_los_datos_se_generan_igual_cada_vez():
    assert build_catalog() == CATALOG
    assert build_students() == STUDENTS


def test_las_reglas_de_cada_universidad_son_validas_y_distintas():
    rules = build_rules()
    assert len(rules) == 4
    for rule in rules.values():
        HomologationRules(**rule)
    assert len({rule["min_grade"] for rule in rules.values()}) >= 2
