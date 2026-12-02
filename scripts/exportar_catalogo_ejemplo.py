"""Genera src/app/exposicion/static/catalogo_ejemplo.js con dos planes de estudio reales de los datos de prueba.

Los botones «Cargar ejemplo válido» y el Modo Exposición usan estos planes completos (8 semestres, 5 asignaturas por
semestre, créditos y prerrequisitos) en lugar de un plan de juguete. Una prueba falla si el archivo deja de coincidir
con scripts/seed_data, así que tras cambiar los datos de prueba basta con volver a ejecutar:

    python scripts/exportar_catalogo_ejemplo.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.seed_data.builder import build_catalog, build_rules  # noqa: E402
from scripts.seed_data.programs import IES  # noqa: E402

DESTINO_ARCHIVO = ROOT / "src" / "app" / "exposicion" / "static" / "catalogo_ejemplo.js"
# Universidad de origen y de destino, con un programa cada una (comparten muchas asignaturas: la homologación tiene sentido).
PLANES = {"origen": ("UD", "Ingeniería en Telemática"), "destino": ("UN", "Ingeniería de Sistemas y Computación")}


def contenido() -> dict:
    catalogo, reglas = build_catalog(), build_rules()
    datos = {}
    for rol, (clave, programa) in PLANES.items():
        ies = next(i for i in IES if i["key"] == clave)
        datos[rol] = {
            "universidad": ies["name"], "facultad": ies["faculty"], "programa": programa, "reglas": reglas[clave],
            "syllabi": [s for s in catalogo[clave] if s["program"] == programa],
        }
    return datos


def texto() -> str:
    cuerpo = json.dumps(contenido(), ensure_ascii=False, separators=(",", ":"))
    return (
        '"use strict";\n'
        "/* Generado por scripts/exportar_catalogo_ejemplo.py a partir de scripts/seed_data (datos sintéticos). No editar a mano. */\n"
        f"const CATALOGO_EJEMPLO = {cuerpo};\n"
    )


if __name__ == "__main__":
    DESTINO_ARCHIVO.write_text(texto(), encoding="utf-8")
    datos = contenido()
    print(f"{DESTINO_ARCHIVO.relative_to(ROOT)}: " + ", ".join(f"{rol} {len(d['syllabi'])} syllabus" for rol, d in datos.items()))
