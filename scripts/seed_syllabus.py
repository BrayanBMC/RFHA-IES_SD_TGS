"""Siembra el catálogo de syllabus, las reglas de homologación y los historiales de prueba (HU-11 a HU-14).

Usa la API de la app final, así que sirve igual en local y en AWS y es idempotente (upsert: se puede repetir).

    python scripts/seed_syllabus.py --dry-run                      # valida los datos y muestra los conteos
    python scripts/seed_syllabus.py --target local                 # app local en http://127.0.0.1:8001
    python scripts/seed_syllabus.py --target aws                   # app desplegada en AWS

Local: la app guarda todo en memoria, así que el script registra y aprueba las 4 universidades por la API de
administración (usa ADMIN_KEY de .env). En AWS usa las API Keys de las 4 universidades de ejemplo.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.seed_data.builder import build_catalog, build_rules, build_students  # noqa: E402
from scripts.seed_data.programs import IES  # noqa: E402

AWS_URL = "https://ypybm0azfg.execute-api.us-east-2.amazonaws.com"
LOCAL_URL = "http://127.0.0.1:8001"
SYLLABUS_BATCH = 50
STUDENT_BATCH = 20

# Universidades de ejemplo del proyecto (datos ficticios; las claves están en docs/CREDENCIALES_Y_GUIA_AWS.md).
NODES = {
    "UD": {"nit": "899999230-7", "domain": "udistrital.edu.co", "email": "admisiones@udistrital.edu.co", "aws_key": "rfha_udistrital_prod_key_2026_sec"},
    "UN": {"nit": "899999063-3", "domain": "unal.edu.co", "email": "admisiones@unal.edu.co", "aws_key": "rfha_unal_prod_key_2026_secure99"},
    "PUJ": {"nit": "860007386", "domain": "javeriana.edu.co", "email": "registro@javeriana.edu.co", "aws_key": "rfha_javeriana_prod_key_2026_sec"},
    "UA": {"nit": "860007373-4", "domain": "uniandes.edu.co", "email": "admisiones@uniandes.edu.co", "aws_key": "rfha_uniandes_prod_key_2026_sec9"},
}


def call(method: str, url: str, body: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    for key, value in {**({"Content-Type": "application/json"} if body is not None else {}), **(headers or {})}.items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def read_env(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name]
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith(f"{name}="):
                return line.split("=", 1)[1].strip()
    return ""


def local_keys(base: str) -> dict[str, str]:
    """Registra y aprueba las 4 universidades en la app local (memoria) y devuelve sus API Keys."""
    admin = {"X-Admin-Key": read_env("ADMIN_KEY")}
    keys = {}
    for ies in IES:
        info = NODES[ies["key"]]
        status, body = call("POST", f"{base}/api/v1/nodes/register", {
            "nit": info["nit"], "name": ies["name"], "domain": info["domain"], "contact_email": info["email"]})
        if status == 409:
            sys.exit("Las universidades ya están registradas en la app local y sus claves no se pueden volver a ver. Reinicia la app local (run-app.cmd) y repite.")
        if status != 201:
            sys.exit(f"No se pudo registrar {ies['name']}: {status} {body}")
        status, approval = call("POST", f"{base}/api/v1/admin/nodes/{body['node_id']}/approve", headers=admin)
        if status != 200:
            sys.exit(f"No se pudo aprobar {ies['name']}: {status} {approval} (¿ADMIN_KEY en .env?)")
        keys[ies["key"]] = approval["api_key"]
    return keys


def batches(items: list, size: int):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def seed(base: str, keys: dict[str, str], catalog: dict, students: dict, rules: dict) -> None:
    for ies in IES:
        header = {"X-Node-API-Key": keys[ies["key"]]}
        created = updated = 0
        for chunk in batches(catalog[ies["key"]], SYLLABUS_BATCH):
            status, body = call("POST", f"{base}/api/v1/node/syllabus", {"syllabi": chunk}, header)
            if status != 200:
                sys.exit(f"{ies['key']}: error al publicar syllabus: {status} {body}")
            created += body["created"]
            updated += body["updated"]
        print(f"{ies['key']}: syllabus nuevos {created}, actualizados {updated}")

        status, body = call("PUT", f"{base}/api/v1/node/homologation-rules", rules[ies["key"]], header)
        if status != 200:
            sys.exit(f"{ies['key']}: error al guardar las reglas: {status} {body}")

        created = updated = 0
        for chunk in batches(students[ies["key"]], STUDENT_BATCH):
            status, body = call("POST", f"{base}/api/v1/node/sync-records", {"records": chunk}, header)
            if status != 200:
                sys.exit(f"{ies['key']}: error al cargar historiales: {status} {body}")
            created += body["created"]
            updated += body["updated"]
        print(f"{ies['key']}: estudiantes nuevos {created}, actualizados {updated}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Siembra syllabus y estudiantes de prueba")
    parser.add_argument("--target", choices=["local", "aws"], default="local")
    parser.add_argument("--base-url", help="sobrescribe la dirección de la app")
    parser.add_argument("--dry-run", action="store_true", help="solo valida y cuenta, sin llamar a la app")
    args = parser.parse_args()

    catalog, students, rules = build_catalog(), build_students(), build_rules()
    total = sum(len(v) for v in catalog.values())
    print(f"Catálogo: {total} syllabus en {len(catalog)} universidades · Estudiantes: {sum(len(v) for v in students.values())}")
    if args.dry_run:
        from src.app.models import HomologationRules, Syllabus

        for items in catalog.values():
            for item in items:
                Syllabus(**item)
        for rule in rules.values():
            HomologationRules(**rule)
        print("Validación del esquema: OK (no se llamó a la app).")
        return 0

    base = (args.base_url or (AWS_URL if args.target == "aws" else LOCAL_URL)).rstrip("/")
    keys = local_keys(base) if args.target == "local" else {k: v["aws_key"] for k, v in NODES.items()}
    seed(base, keys, catalog, students, rules)
    print("Siembra terminada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
