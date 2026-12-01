"""Prueba de humo de HU-11 a HU-14 en AWS con los datos de prueba sembrados (docs/DATOS_DE_PRUEBA.md, sección 4).

    python scripts/smoke_syllabus.py https://xxxx.execute-api.us-east-2.amazonaws.com

Comprueba los escenarios 1 y 12 contra el resultado esperado y los rechazos de seguridad.
Usa los códigos de nodo y las API Keys de las 4 universidades de ejemplo (solo valen en AWS).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_syllabus import NODES, call  # noqa: E402

NODE_IDS = {"UD": "IES-1111AAAA", "UN": "IES-2222BBBB", "PUJ": "IES-3333CCCC", "UA": "IES-4444DDDD"}
# (documento, código estudiantil, clave, universidad destino, esperado: total, parcial, no)
SCENARIOS = [
    ("1001001009", "20221000109", "Clave-Juliana-2026", "UN", (16, 2, 2)),  # escenario 1: Juliana (UD, retirada) a UN
    ("1001001012", "20231000112", "Clave-Mateo-2026", "UA", (0, 2, 23)),  # escenario 12: Mateo (UN, notas bajas) a UA
]


def show(name: str, ok: bool, detail: str = "") -> bool:
    print(f"[{'OK' if ok else 'FALLO'}] {name} {detail}")
    return ok


def check_scenario(base: str, document: str, student_id: str, password: str, dest: str, expected: tuple) -> list[bool]:
    credentials = {"document_number": document, "password": password}
    status, issued = call("POST", f"{base}/api/v1/student/auth-token",
                          {**credentials, "target_node_id": NODE_IDS[dest], "scopes": ["homologacion"]})
    if status != 201:
        return [show(f"Token de {document}", False, f"HTTP {status} {issued}")]
    headers = {"X-Node-API-Key": NODES[dest]["aws_key"], "X-Student-Consent-Token": issued["student_auth_token"]}

    status, report = call("GET", f"{base}/api/v1/federated/homologation/{student_id}", headers=headers)
    summary = report.get("summary", {})
    got = (summary.get("SUGERIDA_TOTAL"), summary.get("SUGERIDA_PARCIAL"), summary.get("NO_SUGERIDA"))
    results = [show(f"Homologación {document} -> {dest}", status == 200 and got == expected, f"obtenido {got}, esperado {expected}")]

    status, _ = call("GET", f"{base}/api/v1/federated/syllabus/{student_id}", headers=headers)
    results.append(show("  sin el alcance «syllabus» -> 403", status == 403))
    call("POST", f"{base}/api/v1/student/tokens/{issued['jti']}/revoke", credentials)
    status, _ = call("GET", f"{base}/api/v1/federated/homologation/{student_id}", headers=headers)
    results.append(show("  token revocado -> 403", status == 403))
    return results


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    base = sys.argv[1].rstrip("/")
    status, body = call("GET", f"{base}/health")
    results = [show("GET /health", status == 200, f"commit {body.get('commit')}")]
    status, body = call("GET", f"{base}/api/v1/syllabus/{NODE_IDS['UD']}/TEL-101")
    results.append(show("Syllabus público TEL-101 (UD)", status == 200 and body.get("name") == "Cálculo Diferencial"))
    for scenario in SCENARIOS:
        results += check_scenario(base, *scenario)
    print("RESULTADO:", "TODO BIEN" if all(results) else "HAY FALLOS")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
