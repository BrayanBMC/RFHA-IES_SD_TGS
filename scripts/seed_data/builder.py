"""Genera, de forma determinista, el catálogo de syllabus y los historiales de prueba (sin azar entre corridas)."""
import random
import zlib

from scripts.seed_data.programs import IES, PROGRAMS
from scripts.seed_data.subjects import (
    AREAS, BIBLIOGRAPHY, ELECTIVES, METHODOLOGY, PREREQUISITES, SUBJECTS,
)

HOURS_PER_CREDIT = 48
OLD_VERSION_UNTIL = 2023  # las asignaturas con dos versiones cambiaron de syllabus en 2024
EVALUATIONS = [
    [("Parcial 1", 25), ("Parcial 2", 25), ("Talleres y laboratorios", 20), ("Examen final", 30)],
    [("Quices", 15), ("Parcial 1", 25), ("Proyecto aplicado", 30), ("Examen final", 30)],
    [("Talleres", 30), ("Parcial", 30), ("Proyecto final", 40)],
    [("Seguimiento continuo", 40), ("Examen final", 30), ("Trabajo escrito", 30)],
]
ONLINE_OR_HYBRID = {"cloud": "HIBRIDA", "web": "HIBRIDA", "ml": "HIBRIDA", "metod": "HIBRIDA"}


def _h(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode())


def _ies(key: str) -> dict:
    return next(i for i in IES if i["key"] == key)


def _has_two_versions(ies_key: str, subject: str) -> bool:
    return _h("version", ies_key, subject) % 9 == 0


def _credits(ies_key: str, subject: str) -> int:
    base = SUBJECTS[subject][2]
    bump = _h("credits", ies_key, subject) % 7
    return base + 1 if bump == 0 else base - 1 if bump == 1 and base > 2 else base


def _topics(ies_key: str, subject: str, old_version: bool) -> list[str]:
    """Cada IES dicta la misma materia con más o menos temas propios: así hay coincidencias altas, medias y bajas."""
    base = [t.strip() for t in SUBJECTS[subject][3].split(";")]
    if old_version:
        return base[:-2]
    depth = _ies(ies_key)["depth"]
    order = sorted(range(len(base)), key=lambda i: _h("topic", ies_key, subject, i))
    dropped = set(order[:depth])
    extras = [f"Laboratorio aplicado de {base[i][0].lower()}{base[i][1:]}" for i in order[len(order) - min(depth, 2):]] if depth else []
    return [t for i, t in enumerate(base) if i not in dropped] + extras


def _units(topics: list[str]) -> list[dict]:
    size = max(1, -(-len(topics) // 4))  # 4 unidades como máximo
    chunks = [topics[i:i + size] for i in range(0, len(topics), size)]
    weeks = 16 // len(chunks)
    return [
        {"title": f"Unidad {n + 1}: {chunk[0]}", "weeks": f"{n * weeks + 1}-{(n + 1) * weeks}", "topics": chunk}
        for n, chunk in enumerate(chunks)
    ]


def _lower(text: str) -> str:
    return text[0].lower() + text[1:]


def _syllabus(ies: dict, prefix: str, program: str, sem: int, subject: str, code: str, prereqs: list[str], version: int, versions: int) -> dict:
    name, area, _, _ = SUBJECTS[subject]
    old = versions == 2 and version == 1
    topics = _topics(ies["key"], subject, old)
    credits = _credits(ies["key"], subject) + (-1 if old and _credits(ies["key"], subject) > 2 else 0)
    direct = credits * ies["direct_per_credit"]
    kind = "INSTITUCIONAL" if area == "HUM" else "ELECTIVA" if subject in ELECTIVES else "OBLIGATORIA"
    evaluation = EVALUATIONS[_h("eval", ies["key"], subject) % (2 if area == "HUM" else 4)]
    modality = "VIRTUAL" if ies["key"] == "UA" and subject in ("ingl1", "ingl2") else ONLINE_OR_HYBRID.get(subject, "PRESENCIAL")
    outcomes = [
        f"Explicar los fundamentos de {_lower(topics[0])}.",
        f"Aplicar {_lower(topics[1 % len(topics)])} en la solución de problemas del programa de {program}.",
        f"Analizar situaciones reales usando {_lower(topics[2 % len(topics)])}.",
        f"Comunicar con rigor los resultados obtenidos sobre {_lower(topics[-1])}.",
    ]
    biblio = BIBLIOGRAPHY[area]
    start = _h("biblio", ies["key"], subject) % len(biblio)
    return {
        "code": code, "name": name, "faculty": ies["faculty"], "program": program, "semester": sem, "kind": kind,
        "credits": credits, "direct_hours": direct, "independent_hours": credits * HOURS_PER_CREDIT - direct,
        "prerequisites": prereqs, "corequisites": [],
        "description": (
            f"Asignatura {kind.lower()} de {AREAS[area].lower()} del programa de {program} que aborda "
            f"{_lower(topics[0])}, {_lower(topics[1 % len(topics)])} y {_lower(topics[2 % len(topics)])}, con énfasis en su aplicación profesional."
        ),
        "learning_outcomes": outcomes, "units": _units(topics), "methodology": METHODOLOGY[area],
        "evaluation": [{"activity": a, "weight": w} for a, w in evaluation],
        "bibliography": [biblio[(start + k) % len(biblio)] for k in range(3)],
        "language": "es", "modality": modality, "version": version,
        "valid_from": 2018 if old else 2024 if versions == 2 else 2021 + _h("from", ies["key"], subject) % 2,
        "valid_until": OLD_VERSION_UNTIL if old else None, "synthetic": True,
    }


def _plans() -> list[dict]:
    """Un elemento por programa, con sus asignaturas ya codificadas y sus requisitos resueltos."""
    plans = []
    for ies in IES:
        for prefix, program, semesters in PROGRAMS[ies["key"]]:
            entries, position = [], {}
            for sem, row in enumerate(semesters, start=1):
                for idx, subject in enumerate(row.split(), start=1):
                    code = f"{prefix}-{sem}{idx:02d}"
                    position[subject] = (sem, code)
                    entries.append({"sem": sem, "subject": subject, "code": code})
            for entry in entries:
                entry["prereqs"] = [
                    position[p][1] for p in PREREQUISITES.get(entry["subject"], []) if p in position and position[p][0] < entry["sem"]
                ]
                entry["versions"] = 2 if _has_two_versions(ies["key"], entry["subject"]) else 1
            plans.append({"ies": ies, "prefix": prefix, "program": program, "entries": entries})
    return plans


def build_catalog() -> dict[str, list[dict]]:
    """Syllabus de cada IES: {clave_ies: [syllabus, ...]} (320 asignaturas, algunas con dos versiones)."""
    catalog: dict[str, list[dict]] = {ies["key"]: [] for ies in IES}
    for plan in _plans():
        for entry in plan["entries"]:
            for version in range(1, entry["versions"] + 1):
                catalog[plan["ies"]["key"]].append(_syllabus(
                    plan["ies"], plan["prefix"], plan["program"], entry["sem"], entry["subject"],
                    entry["code"], entry["prereqs"], version, entry["versions"],
                ))
    return catalog


def build_rules() -> dict[str, dict]:
    return {ies["key"]: dict(ies["rules"]) for ies in IES}


# ---------------------------------------------------------------- estudiantes

PROFILES = {"alto": (4.0, 4.9), "medio": (3.4, 4.4), "bajo": (3.0, 3.5)}

STUDENTS = [
    # ies, programa(s), nombre, documento, código estudiantil, clave, año de inicio, semestres cursados, perfil, estado, extras
    ("UD", ["TEL"], "Ana María Rojas Pineda", "1001001001", "20231000101", "Clave-Ana-2026", 2023, 6, "alto", "ACTIVO", {}),
    ("UD", ["IND"], "Camilo Ernesto Vargas Mora", "1001001002", "20231000102", "Clave-Camilo-2026", 2023, 4, "medio", "ACTIVO", {"fail": ["fis1"], "withdraw": ["calc2"]}),
    ("UN", ["SIS"], "Daniela Soto Echeverri", "1001001003", "20221000103", "Clave-Daniela-2026", 2022, 8, "alto", "GRADUADO", {}),
    ("UN", ["EST"], "Esteban Quintero Lara", "1001001004", "20241000104", "Clave-Esteban-2026", 2024, 3, "medio", "ACTIVO", {}),
    ("PUJ", ["ELE"], "Fabiola Cárdenas Ruiz", "1001001005", "20231000105", "Clave-Fabiola-2026", 2023, 5, "medio", "ACTIVO", {"withdraw": ["circ2"]}),
    ("PUJ", ["CON"], "Gustavo Adolfo Peña Salazar", "1001001006", "20221000106", "Clave-Gustavo-2026", 2022, 6, "medio", "ACTIVO", {}),
    ("UA", ["ECO"], "Helena Márquez Duque", "1001001007", "20221000107", "Clave-Helena-2026", 2022, 7, "alto", "ACTIVO", {}),
    ("UA", ["ADE"], "Iván Darío Cortés Nieto", "1001001008", "20251000108", "Clave-Ivan-2026", 2025, 2, "bajo", "ACTIVO", {}),
    ("UD", ["TEL"], "Juliana Beltrán Osorio", "1001001009", "20221000109", "Clave-Juliana-2026", 2022, 4, "medio", "RETIRADO", {}),
    ("UA", ["ECO", "ADE"], "Kevin Steven Ramírez Gil", "1001001010", "20231000110", "Clave-Kevin-2026", 2023, 3, "alto", "ACTIVO", {}),
    ("PUJ", ["ELE"], "Laura Sofía Medina Castaño", "1001001011", "20211000111", "Clave-Laura-2026", 2021, 8, "alto", "GRADUADO", {}),
    ("UN", ["SIS"], "Mateo Alejandro Ortiz Barón", "1001001012", "20231000112", "Clave-Mateo-2026", 2023, 5, "bajo", "ACTIVO", {}),
    ("UD", ["IND"], "Natalia Prieto Guzmán", "1001001013", "20221000113", "Clave-Natalia-2026", 2022, 6, "alto", "ACTIVO", {"fail": ["estinf"]}),
]


def _period(start: int, semester: int) -> tuple[int, str]:
    year = start + (semester - 1) // 2
    return year, f"{year}-{1 + (semester - 1) % 2}"


def _courses(plan: dict, start: int, done: int, profile: str, extras: dict, rng: random.Random, in_progress: bool) -> list[dict]:
    low, high = PROFILES[profile]
    by_sem: dict[int, list[dict]] = {}
    for entry in plan["entries"]:
        by_sem.setdefault(entry["sem"], []).append(entry)
    courses: list[dict] = []
    repeats: dict[int, list[dict]] = {}

    def make(entry, sem, grade, withdrawn=False):
        year, period = _period(start, sem)
        versions = [
            _syllabus(plan["ies"], plan["prefix"], plan["program"], entry["sem"], entry["subject"], entry["code"],
                      entry["prereqs"], v, entry["versions"])
            for v in range(1, entry["versions"] + 1)
        ]
        syllabus = next((s for s in versions if s["valid_from"] <= year and (s["valid_until"] is None or year <= s["valid_until"])), versions[-1])
        course = {"code": entry["code"], "name": syllabus["name"], "credits": syllabus["credits"], "grade": grade,
                  "semester": period, "syllabus_version": syllabus["version"]}
        if withdrawn:
            course["withdrawn"] = True
        return course

    for sem in range(1, min(done + 1, 9)):
        entries = list(by_sem.get(sem, [])) + repeats.get(sem, [])
        for entry in entries:
            if entry["subject"] in extras.get("withdraw", []) and entry not in repeats.get(sem, []):
                courses.append(make(entry, sem, None, withdrawn=True))
            elif entry["subject"] in extras.get("fail", []) and entry not in repeats.get(sem, []):
                courses.append(make(entry, sem, 2.4))
                repeats.setdefault(sem + 1, []).append(entry)
            elif entry in repeats.get(sem, []):
                courses.append(make(entry, sem, 3.4))
            else:
                courses.append(make(entry, sem, round(rng.uniform(low, high), 1)))
    if in_progress and done < 8:  # semestre en curso
        courses += [make(entry, done + 1, None) for entry in by_sem.get(done + 1, [])]
    return courses


def build_students() -> dict[str, list[dict]]:
    """Historiales de prueba por IES: {clave_ies: [registro, ...]} (13 estudiantes con trayectorias distintas)."""
    plans = {(p["ies"]["key"], p["prefix"]): p for p in _plans()}
    result: dict[str, list[dict]] = {ies["key"]: [] for ies in IES}
    for ies_key, prefixes, name, document, student_id, password, start, done, profile, status, extras in STUDENTS:
        rng = random.Random(_h("student", student_id))
        courses: list[dict] = []
        for prefix in prefixes:
            courses += _courses(plans[(ies_key, prefix)], start, done, profile, extras, rng, status == "ACTIVO")
        program = " y ".join(plans[(ies_key, p)]["program"] for p in prefixes) + (" (doble programa)" if len(prefixes) > 1 else "")
        result[ies_key].append({
            "student_id": student_id, "document_number": document, "full_name": name, "program": program,
            "academic_status": status, "password": password, "courses": courses,
        })
    return result
