# Estado actual del proyecto (9 de noviembre de 2026)

Foto tomada al iniciar la fase de mejoras, sobre el commit `c50ff06` de `main` (PR #31 fusionado). Lo marcado «verificado» lo comprobé yo con un comando o una prueba; lo demás sale de leer el código y los documentos.

## Repositorio

| Dato | Valor |
|---|---|
| Rama más reciente | `main` = `dev` en `c50ff06` (sin ramas con trabajo sin fusionar visibles). |
| Pruebas locales | **185 pasan** (verificado, Python 3.15 local con las versiones fijadas). |
| Rama de esta fase | `mejora/syllabus`. |

## Componentes

| Componente | Estado en el repositorio | Estado en AWS (us-east-2) | Evidencia |
|---|---|---|---|
| Demo del middleware (`demo/`, tag `demo-martes`) | Completa; sus 39 pruebas pasan | Desplegada antes con `DemoMode=1`; **no la volví a comprobar en esta fase** | `docs/DEMO.md` |
| App final, stack `rfha-app` | HU-01 a HU-10 en el código | **Desplegada con `c50ff06` y comprobada** | `scripts/smoke_aws.py app …` → 18 de 18 `[OK]` (verificado) |
| HU-01 a HU-07 | Documentadas en `docs/historias/` | Funcionando | pruebas + smoke |
| HU-08 (réplica y `X-Data-Source`) | En el código y con pruebas (`test_hu08_failover.py`) | Desplegada (tabla `ReplicasTable`) | `docs/ARQUITECTURA_Y_MODULOS.md` |
| HU-09 (auditoría) | En el código y con pruebas (`test_hu09_audit.py`); pantalla `/auditoria` responde en AWS | Desplegada (tabla `AuditLogsTable`) | `GET /auditoria` → 200 (verificado) |
| HU-10 (interfaz completa) | Pantallas `/`, `/registro-nodo`, `/admin`, `/panel-nodo`, `/portal-estudiante`, `/consulta`, `/auditoria`, `/reportes` | Desplegada | `test_hu10_frontend_full.py` |
| Reportes PDF | En el código con pruebas (`test_admin_reports.py`) | Desplegada | `docs/ARQUITECTURA_Y_MODULOS.md` §9 |
| Tablas DynamoDB | `NodesTable`, `RecordsTable`, `ReplicasTable`, `TokensTable`, `AuditLogsTable` | 5 tablas | `template.yaml` |
| Datos de ejemplo en AWS | 4 universidades y 6 estudiantes (`scripts/seed_sample_data.py`) | Cargados según `docs/CREDENCIALES_Y_GUIA_AWS.md` (no re-verificado) | — |

## Problemas conocidos al iniciar
1. `docs/CREDENCIALES_Y_GUIA_AWS.md` publica la clave de administrador y las API Keys de las 4 universidades en un repositorio público. **El usuario decidió dejarlo así** (proyecto universitario). Queda registrado como riesgo aceptado.
2. `docs/ARQUITECTURA_Y_MODULOS.md` menciona `sa-east-1` en dos lugares; el despliegue real es `us-east-2`.
3. Faltan `docs/historias/HU-08.md`, `HU-09.md` y `HU-10.md`.
4. La prueba de humo del 9 de noviembre dejó una universidad de prueba («Universidad de Prueba Humo») registrada y aprobada en AWS.
5. La sesión de AWS (`aws login`) vence a las 12 horas: hace falta renovarla para desplegar.
