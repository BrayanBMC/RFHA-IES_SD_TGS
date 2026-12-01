# Registro de despliegues en AWS

Cada fila prueba que lo que está en git corre en AWS. `GET /health` devuelve el commit desplegado. Región `us-east-2`, stack `rfha-app`.

| Fecha | Rama | Commit | Stack | Verificación | URL |
|---|---|---|---|---|---|
| 2026-11-09 | `dev` / `main` | `c50ff06` | `rfha-app` | `pytest` 185 en verde; `smoke_aws.py app` 18 de 18 `[OK]`. `/health` aún no existía en este commit. | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `8a87432` | `rfha-app` | `/health` devolvió `8a87432`; creó la tabla `SyllabusTable`. Al sembrar se descubrió el error de la firma con notas enteras (ver `BITACORA.md`). | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `3358a2f` | `rfha-app` | `/health` devolvió `3358a2f+local` («+local»: había documentos sin commit al desplegar). `seed_syllabus.py --target aws` (357 sílabos, 13 estudiantes) y `smoke_syllabus.py`: **TODO BIEN**; escenarios 1 y 12 de `DATOS_DE_PRUEBA.md` = (16, 2, 2) y (0, 2, 23). `demo_distribuido.py`: **TODO BIEN** (consulta entre universidades 200 en 0,37 s; failover a `Replica`; 20 consultas simultáneas, todas 200; token de otra universidad 403; revocación 403). | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
| 2026-12-01 | `mejora/syllabus` | `47a2d72` | `rfha-app` | `/health` devolvió `47a2d72` (sin «+local»): AWS corre exactamente este commit. Cambia solo documentos y scripts respecto de `3358a2f`; el código de la aplicación es el mismo. 588 pruebas en verde antes de desplegar. | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |

**Pendiente de verificar:** `smoke_aws.py` (18 comprobaciones) y `smoke_syllabus.py` no se volvieron a ejecutar contra `47a2d72`; su resultado vale para `3358a2f`, con el mismo código de aplicación.
| 2026-12-01 | `mejora/syllabus` | `47a2d72` | `rfha-app` | `GET /health` coincide; `smoke_aws.py`, `smoke_syllabus.py` y `demo_distribuido.py` en `C:\Users\Usuario\AppData\Local\Temp\rfha_desplegar.txt` | https://ypybm0azfg.execute-api.us-east-2.amazonaws.com |
