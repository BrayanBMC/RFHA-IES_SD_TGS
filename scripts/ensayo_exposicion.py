"""Ensayo sin interfaz del Modo Exposición: ejecuta de verdad la lógica de cada paso (la misma de /exposicion)
contra una dirección y muestra ✔/✖ y el tiempo de cada paso.

    python scripts/ensayo_exposicion.py http://127.0.0.1:8000            # ruta corta
    python scripts/ensayo_exposicion.py https://xxxx.execute-api.us-east-2.amazonaws.com --completa

Requiere Node 18 o superior (usa su fetch). Crea universidades «DEMO-…» y un estudiante de demostración nuevos en cada corrida.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "src" / "app" / "exposicion" / "static"
LENTO_SEGUNDOS = 5

DRIVER = """
const fs = require("fs");
PASOS = JSON.parse(fs.readFileSync(%(pasos)s, "utf8"));
(async () => {
  nuevaCorrida();
  let fallos = 0;
  const pasos = PASOS.filter((p) => %(completa)s || p.ruta === "corta");
  for (const [i, p] of pasos.entries()) {
    const t0 = performance.now();
    pasoCalls = [];
    let r;
    try { r = await RUNNERS[p.id](); } catch (e) { r = { ok: false, obtenido: e.message, eventos: [] }; }
    const segundos = (performance.now() - t0) / 1000;
    if (!r.ok) fallos++;
    console.log(`${r.ok ? "✔" : "✖"} ${i + 1}. ${p.titulo}  (${segundos.toFixed(1)} s${segundos > %(lento)d ? " · LENTO" : ""}, previsto ${p.tiempo} s)`);
    console.log(`     ${r.obtenido}`);
    if (!r.ok) r.eventos.filter((e) => !e.ok).forEach((e) => console.log(`     ✖ ${e.texto}`));
  }
  console.log(fallos === 0 ? "\\nRESULTADO: TODO BIEN" : `\\nRESULTADO: ${fallos} paso(s) con error`);
  process.exit(fallos === 0 ? 0 : 1);
})();
"""


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    if shutil.which("node") is None:
        print("Hace falta Node 18 o superior (https://nodejs.org).")
        return 2
    datos = (STATIC / "catalogo_ejemplo.js").read_text(encoding="utf-8") + (STATIC / "datos.js").read_text(encoding="utf-8")
    logic = datos + (STATIC / "exposicion.js").read_text(encoding="utf-8").split("// ---------------------------------------------------------------- interfaz")[0]
    driver = DRIVER % {
        "pasos": json.dumps(str(STATIC / "pasos.json")), "completa": "true" if "--completa" in sys.argv else "false", "lento": LENTO_SEGUNDOS,
    }
    script = f'const location = {{ origin: {json.dumps(args[0].rstrip("/"))}, pathname: "/exposicion" }};\n{logic}\n{driver}'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "ensayo.js"
        path.write_text(script, encoding="utf-8")
        return subprocess.run(["node", str(path)], encoding="utf-8").returncode


if __name__ == "__main__":
    sys.exit(main())
