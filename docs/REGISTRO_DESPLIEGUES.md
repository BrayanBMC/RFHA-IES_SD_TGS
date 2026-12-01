# Registro de despliegues en AWS

Cada fila prueba que lo que está en git corre en AWS. `GET /health` devuelve el commit desplegado. Región `us-east-2`, stack `rfha-app`.

| Fecha | Rama | Commit | Stack | Verificación | URL |
|---|---|---|---|---|---|
| 2026-11-09 | `dev` / `main` | `c50ff06` | `rfha-app` | `pytest` 185 en verde; `smoke_aws.py app` 18 de 18 `[OK]`. `/health` aún no existía en este commit. | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `8a87432` | `rfha-app` | `/health` devolvió `8a87432`; creó la tabla `SyllabusTable`. Al sembrar se descubrió el error de la firma con notas enteras (ver `BITACORA.md`). | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `3358a2f` | `rfha-app` | `/health` devolvió `3358a2f+local` («+local»: había documentos sin commit al desplegar). `seed_syllabus.py --target aws` (357 sílabos, 13 estudiantes) y `smoke_syllabus.py`: **TODO BIEN**; escenarios 1 y 12 de `DATOS_DE_PRUEBA.md` = (16, 2, 2) y (0, 2, 23). `demo_distribuido.py`: **TODO BIEN** (consulta entre universidades 200 en 0,37 s; failover a `Replica`; 20 consultas simultáneas, todas 200; token de otra universidad 403; revocación 403). | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `47a2d72` | `rfha-app` | `/health` devolvió `47a2d72` (sin «+local»): AWS corre exactamente este commit. Cambia solo documentos y scripts respecto de `3358a2f`; el código de la aplicación es el mismo. 588 pruebas en verde antes de desplegar. | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `c154e5e` | `rfha-app` | `/health` devolvió `c154e5e+local` («+local»: solo estaba sin commit `scripts/smoke_aleatorios.py`, que no forma parte del paquete). 602 pruebas en verde; `smoke_aws.py app` 18 de 18 `[OK]`; `smoke_syllabus.py` TODO BIEN (16,2,2 y 0,2,23); `demo_distribuido.py` TODO BIEN (20 consultas simultáneas, todas 200). Incluye contador de intentos atómico, tiempo de espera de 2 s al primario, bitácora de solo anexado y botón de estudiantes aleatorios. | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |

**Verificación del commit `47a2d72` (ejecutada por `scripts/desplegar_y_registrar.ps1` tras el despliegue):** `GET /health` = `47a2d72`; `smoke_aws.py app` 18 de 18 `[OK]`; `smoke_syllabus.py` TODO BIEN; `demo_distribuido.py` TODO BIEN (20 consultas simultáneas en 3,7 s, todas 200). La prueba de humo deja una universidad de prueba registrada en AWS en cada corrida.
