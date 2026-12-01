"""Demostración en vivo de las propiedades distribuidas que HOY existen (docs/AUDITORIA_DISTRIBUIDO.md).

    python scripts/demo_distribuido.py https://xxxx.execute-api.us-east-2.amazonaws.com

Usa los datos sembrados con scripts/seed_syllabus.py (estudiante Ana, de la Universidad Distrital, consultada por
la Universidad Nacional). No borra ni modifica datos: solo crea y revoca un token de prueba.
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seed_syllabus import NODES, call  # noqa: E402

DESTINATION, OTHER = "IES-2222BBBB", "PUJ"  # Nacional consulta; Javeriana intenta usar un permiso que no es suyo
STUDENT_CODE = "20231000101"
CREDENTIALS = {"document_number": "1001001001", "password": "Clave-Ana-2026"}
BURST = 20


def title(text: str) -> None:
    print(f"\n=== {text}")


def consult(base: str, token: str, key: str, simulate_down: bool = False) -> tuple[int, dict, float]:
    headers = {"X-Node-API-Key": key, "X-Student-Consent-Token": token}
    if simulate_down:
        headers["X-Simulate-Down"] = "true"
    started = time.time()
    status, body = call("GET", f"{base}/api/v1/federated/academic-history/{STUDENT_CODE}", headers=headers)
    return status, body, time.time() - started


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    base = sys.argv[1].rstrip("/")
    key = NODES["UN"]["aws_key"]
    ok: list[bool] = []

    status, issued = call("POST", f"{base}/api/v1/student/auth-token", {**CREDENTIALS, "target_node_id": DESTINATION})
    if status != 201:
        print(f"No se pudo emitir el token ({status}): {issued}. ¿Se sembraron los datos con seed_syllabus.py?")
        return 1
    token = issued["student_auth_token"]

    title("1. Transparencia de ubicación: la Nacional pide un historial que vive en la Distrital")
    status, body, seconds = consult(base, token, key)
    print(f"HTTP {status} en {seconds:.2f} s · nodo de origen: {body.get('data', {}).get('node_id')} · fuente: {body.get('data_source')}")
    ok.append(status == 200 and body.get("data_source") == "Primary")

    title("2. Failover: el nodo de origen «se cae» y la consulta no falla")
    status, body, seconds = consult(base, token, key, simulate_down=True)
    print(f"HTTP {status} en {seconds:.2f} s · fuente: {body.get('data_source')}  (esperado: Replica)")
    ok.append(status == 200 and body.get("data_source") == "Replica")

    title("3. Concurrencia: ráfaga de consultas simultáneas desde varios hilos")
    started = time.time()
    with ThreadPoolExecutor(max_workers=BURST) as pool:
        results = list(pool.map(lambda _: consult(base, token, key), range(BURST)))
    total = time.time() - started
    codes = sorted({r[0] for r in results})
    times = [r[2] for r in results]
    print(f"{BURST} consultas en {total:.2f} s · códigos {codes} · latencia mín {min(times):.2f} s, máx {max(times):.2f} s")
    ok.append(codes == [200])

    title("4. Permiso intransferible: otra universidad intenta usar el mismo token")
    status, body, _ = consult(base, token, NODES[OTHER]["aws_key"])
    print(f"HTTP {status}: {body.get('detail')}")
    ok.append(status == 403)

    title("5. Revocación distribuida: el estudiante revoca y la siguiente consulta se bloquea")
    status, _ = call("POST", f"{base}/api/v1/student/tokens/{issued['jti']}/revoke", CREDENTIALS)
    print(f"Revocación: HTTP {status}")
    status, body, _ = consult(base, token, key)
    print(f"Consulta posterior: HTTP {status}: {body.get('detail')}")
    ok.append(status == 403)

    print("\nRESULTADO:", "TODO BIEN" if all(ok) else "HAY FALLOS")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
