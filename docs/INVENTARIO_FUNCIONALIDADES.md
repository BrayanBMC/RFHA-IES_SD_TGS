# Inventario de funcionalidades de RFHA-IES

Sacado del código real (`src/app/routers/` y `src/app/main.py`). Roles: **Admin** (administrador general, `X-Admin-Key`), **IES** (universidad con API Key, `X-Node-API-Key`), **Estudiante** (cédula y clave), **Público** (sin credencial).

| # | Funcionalidad | Endpoint | Rol | Reglas principales | Errores que devuelve |
|---|---|---|---|---|---|
| 1 | Estado del sistema y versión desplegada | `GET /health` | Público | Devuelve el commit de la variable `APP_COMMIT` | — |
| 2 | Registro de una universidad (HU-01) | `POST /api/v1/nodes/register` | Público | Queda en `PENDIENTE_APROBACION`; NIT único | 422 datos inválidos · 409 NIT repetido |
| 3 | Universidades activas (HU-04) | `GET /api/v1/nodes/active` | Público | Solo código y nombre | — |
| 4 | Listar solicitudes y nodos (HU-02) | `GET /api/v1/admin/nodes` | Admin | Filtro por estado; nunca devuelve claves | 403 sin clave |
| 5 | Aprobar nodo y emitir API Key (HU-02) | `POST /api/v1/admin/nodes/{id}/approve` | Admin | La clave se muestra una sola vez; se guarda su hash SHA-256 | 403 · 404 · 409 ya aprobado |
| 6 | Cambiar estado del nodo | `PATCH /api/v1/admin/nodes/{id}/status` | Admin | `ACTIVO` o `DEGRADADO` | 403 · 404 |
| 7 | Reportes PDF | `GET /api/v1/admin/reports/network-summary` | Admin | Tipos: general, auditoría, resiliencia, nodos | 403 · 422 |
| 8 | Sincronizar historiales (HU-03) | `POST /api/v1/node/sync-records` | IES | Escribe en primario y réplica; calcula la firma digital; el dueño sale de la API Key | 403 · 422 · 409 conflicto |
| 9 | Publicar syllabus (HU-11, HU-12) | `POST /api/v1/node/syllabus` | IES | Horas = créditos × 48; evaluación suma 100 %; versiones | 403 · 422 |
| 10 | Catálogo propio de syllabus | `GET /api/v1/node/syllabus` | IES | Resumen de todas las versiones | 403 |
| 11 | Reglas de homologación de la IES (HU-14) | `PUT /api/v1/node/homologation-rules` | IES | Umbrales, tolerancia de créditos, nota mínima, antigüedad | 403 · 422 |
| 12 | Syllabus público | `GET /api/v1/syllabus/{nodo}/{código}` | Público | Sin versión devuelve la vigente | 404 |
| 13 | Autenticar y emitir token de consentimiento (HU-04) | `POST /api/v1/student/auth-token` | Estudiante | JWT HS256 de 24 h para UNA universidad destino; alcance `historial`, `syllabus`, `homologacion` | 401 clave incorrecta · 404 destino inactivo · 429 bloqueada 15 min tras 5 fallos |
| 14 | Listar permisos del estudiante (HU-05) | `POST /api/v1/student/tokens/list` | Estudiante | Estado ACTIVO, EXPIRADO o REVOCADO | 401 · 429 |
| 15 | Revocar permiso (HU-05) | `POST /api/v1/student/tokens/{jti}/revoke` | Estudiante | Inmediato; idempotente | 401 · 404 |
| 16 | Consulta federada del historial (HU-06 a HU-08) | `GET /api/v1/federated/academic-history/{id}` | IES | Valida API Key, token, audiencia, revocación y estudiante; lee primario (2 s) o réplica; verifica la firma | 403 · 404 · 500 integridad |
| 17 | Syllabus del estudiante (HU-13) | `GET /api/v1/federated/syllabus/{id}` | IES | Exige alcance `syllabus` | 403 · 404 |
| 18 | Sugerencia de homologación (HU-14) | `GET /api/v1/federated/homologation/{id}` | IES | Exige alcance `homologacion`; 80 % temas + 20 % nombre; reglas de la IES que consulta | 403 · 404 |
| 18b | Plan de estudios completo del estudiante | `GET /api/v1/federated/curriculum/{id}` | IES | Cruza el historial con el catálogo de syllabus vigente del programa del estudiante: materias aprobadas, en curso, reprobadas, retiradas y **pendientes**; créditos y avance; las cursadas que ya no están en el plan salen aparte. Alcance `historial`. | 403 · 404 |
| 19 | Bitácora de auditoría (HU-09) | `GET /api/v1/audit/logs` | Admin o IES | Admin ve todo; la IES solo donde participa; solo anexar | 403 · 422 |
| 20 | Pantallas web | `/`, `/registro-nodo`, `/admin`, `/panel-nodo`, `/portal-estudiante`, `/consulta`, `/auditoria`, `/reportes`, `/homologacion` | Todos | HTML estático con política de seguridad estricta | — |
| 21 | Modo Exposición | `/exposicion` | Todos | Guía de demostración paso a paso; ver `MODULO_EXPOSICION.md` | — |

## Reglas transversales

- **Tokens:** firmados (HS256), con vencimiento de 24 horas y lista de revocados consultada en cada petición.
- **Intentos:** 5 fallos por cédula bloquean 15 minutos; el contador es atómico.
- **Tolerancia a fallos:** si el nodo primario no responde en 2 s o se simula caído (`X-Simulate-Down`), responde la réplica y la bitácora lo anota.
- **Integridad:** cada historial lleva una firma digital que se verifica en cada consulta.
- **Bitácora:** la función Lambda solo puede anexar y leer `AuditLogsTable`.

## Casos de error y de borde

Token ausente, inválido, de otra universidad o de otro estudiante (403) · token revocado (403) · token sin el alcance pedido (403) · token expirado (403, no se puede demostrar en vivo sin esperar 24 h) · API Key ausente o falsa (403) · NIT repetido (409) · datos inválidos (422) · doble aprobación (409) · clave incorrecta (401) y bloqueo (429) · nodo primario caído (200 desde la réplica).
