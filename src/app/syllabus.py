"""Comparación de syllabus y sugerencia de homologación (HU-14).

Método simple y explicable, sin IA: cuánto se parecen los temas (coeficiente de Jaccard sobre palabras
significativas) más unas reglas parametrizables por cada IES. El resultado es una SUGERENCIA; decide una persona.
"""
import re
import unicodedata
from datetime import datetime, timezone

from src.app.models import HomologationRules

STOPWORDS = frozenset(
    "para como entre sobre desde hasta donde cada sus del las los una uno unos unas con por que este esta estos "
    "estas tipos aplicaciones aplicacion conceptos introduccion fundamentos principios analisis basicos basico "
    "laboratorio aplicado taller casos estudio".split()
)
TOPIC_WEIGHT = 0.8  # el nombre de la asignatura pesa lo restante
MIN_WORD = 4

DECISIONS = ("SUGERIDA_TOTAL", "SUGERIDA_PARCIAL", "NO_SUGERIDA", "SIN_SYLLABUS")


def _words(text: str) -> set[str]:
    plain = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return {w for w in re.findall(r"[a-z0-9]+", plain) if len(w) >= MIN_WORD and w not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def syllabus_words(item: dict) -> tuple[set[str], set[str]]:
    topics = {w for unit in item["units"] for topic in unit["topics"] for w in _words(topic)}
    return topics, _words(item["name"])


def similarity(origin: dict, candidate: dict) -> float:
    """0 a 1: 80 % coincidencia de temas y 20 % del nombre de la asignatura."""
    t_a, n_a = syllabus_words(origin)
    t_b, n_b = syllabus_words(candidate)
    return round(TOPIC_WEIGHT * _jaccard(t_a, t_b) + (1 - TOPIC_WEIGHT) * _jaccard(n_a, n_b), 3)


def best_match(origin: dict, catalog: list[dict]) -> tuple[dict | None, float]:
    """La asignatura del catálogo destino más parecida (solo versiones vigentes)."""
    best, best_score = None, 0.0
    for candidate in catalog:
        if candidate.get("valid_until") is not None:
            continue
        score = similarity(origin, candidate)
        if score > best_score:
            best, best_score = candidate, score
    return best, best_score


def evaluate(
    course: dict, origin: dict | None, catalog: list[dict], rules: HomologationRules, today_year: int | None = None
) -> dict:
    """Decisión sobre UNA asignatura aprobada del estudiante frente al catálogo de la IES destino."""
    base = {
        "code": course["code"], "name": course["name"], "credits": course["credits"],
        "grade": course["grade"], "semester": course["semester"],
    }
    if origin is None:
        return {**base, "decision": "SIN_SYLLABUS", "similarity": 0.0, "match": None,
                "reasons": ["La asignatura no tiene syllabus publicado: no se puede comparar."]}

    year = today_year or datetime.now(timezone.utc).year
    match, score = best_match(origin, catalog)
    reasons = [f"Coincidencia de contenidos: {round(score * 100)} % (mínimo para reconocimiento total: {round(rules.min_similarity * 100)} %)."]
    blocking: list[str] = []

    if match is None:
        return {**base, "decision": "NO_SUGERIDA", "similarity": 0.0, "match": None,
                "reasons": ["El catálogo de la universidad destino no tiene syllabus vigentes."]}

    gap = abs(origin["credits"] - match["credits"])
    if gap > rules.credit_tolerance:
        blocking.append(f"Diferencia de créditos ({origin['credits']} frente a {match['credits']}) mayor a la tolerancia de {rules.credit_tolerance}.")
    else:
        reasons.append(f"Créditos: {origin['credits']} frente a {match['credits']} (tolerancia {rules.credit_tolerance}).")
    if course["grade"] is None or course["grade"] < rules.min_grade:
        blocking.append(f"La nota {course['grade']} no alcanza el mínimo de {rules.min_grade}.")
    else:
        reasons.append(f"Nota {course['grade']} (mínimo {rules.min_grade}).")
    age = year - int(course["semester"][:4])
    if age > rules.max_age_years:
        blocking.append(f"La asignatura tiene {age} años; el máximo es {rules.max_age_years}.")
    else:
        reasons.append(f"Antigüedad {age} años (máximo {rules.max_age_years}).")

    if score >= rules.min_similarity and not blocking:
        decision = "SUGERIDA_TOTAL"
    elif score >= rules.partial_similarity and not any("nota" in b or "años" in b for b in blocking):
        decision = "SUGERIDA_PARCIAL"
        if gap > rules.credit_tolerance:
            reasons.append("Se sugiere reconocimiento parcial: faltarían créditos o contenidos por complementar.")
    else:
        decision = "NO_SUGERIDA"
    return {
        **base, "decision": decision, "similarity": score,
        "match": {"code": match["code"], "name": match["name"], "credits": match["credits"], "program": match["program"]},
        "reasons": reasons + blocking,
    }
