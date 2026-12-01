# Registro de despliegues en AWS

Cada fila prueba que lo que está en git corre en AWS. `GET /health` devuelve el commit desplegado. Región `us-east-2`, stack `rfha-app`.

| Fecha | Rama | Commit | Stack | Verificación | URL |
|---|---|---|---|---|---|
| 2026-11-09 | `dev` / `main` | `c50ff06` | `rfha-app` | `pytest` 185 en verde; `smoke_aws.py app` 18 de 18 `[OK]`. `/health` aún no existía en este commit. | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
