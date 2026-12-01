"""Prueba de humo de «estudiantes aleatorios» contra AWS: ejecuta con Node el MISMO generador que usa el botón de
/panel-nodo, sobre el catálogo real de una universidad, y sincroniza el resultado por la API.

    python scripts/smoke_aleatorios.py https://xxxx.execute-api.us-east-2.amazonaws.com [UD|UN|PUJ|UA] [cantidad]

Crea estudiantes nuevos cada vez (datos ficticios). Requiere Node y los syllabus sembrados.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_syllabus import NODES, call  # noqa: E402

JS = (Path(__file__).resolve().parent.parent / "src" / "app" / "static" / "panel-nodo.js").read_text(encoding="utf-8")


def generate(syllabi: list, count: int) -> list:
    data = "//" + JS.split("// ---- Generador de datos de ejemplo")[1].split("function generateExample")[0]
    helpers = "//" + JS.split("// ---- Estudiantes aleatorios")[1].split("function showRandomResult")[0]
    script = f"""const catalog = {json.dumps(syllabi)};
{data}
{helpers}
const programs = [...groupByProgram(catalog)];
const used = new Set();
console.log(JSON.stringify(Array.from({{ length: {count} }}, () => {{
  const [name, byCode] = _rnd(programs);
  const {{ _done, ...record }} = randomStudent(name, byCode, used);
  return record;
}})));"""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "gen.js"
        path.write_text(script, encoding="utf-8")
        out = subprocess.run(["node", str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if out.returncode != 0:
        sys.exit(f"El generador falló: {out.stderr[-500:]}")
    return json.loads(out.stdout)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    base = sys.argv[1].rstrip("/")
    ies = sys.argv[2] if len(sys.argv) > 2 else "UD"
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    header = {"X-Node-API-Key": NODES[ies]["aws_key"]}

    status, catalog = call("GET", f"{base}/api/v1/node/syllabus", headers=header)
    print(f"Catálogo de {ies}: HTTP {status}, {catalog.get('count')} syllabus")
    students = generate(catalog["syllabi"], count)
    status, result = call("POST", f"{base}/api/v1/node/sync-records", {"records": students}, header)
    print(f"Sincronización: HTTP {status} {result}")
    for s in students:
        print(f"  {s['full_name']:38} {s['program'][:28]:28} {len(s['courses']):2} materias · {s['document_number']} / {s['password']}")
    return 0 if status == 200 and result.get("created") == count else 1


if __name__ == "__main__":
    sys.exit(main())
