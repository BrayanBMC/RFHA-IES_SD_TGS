# Auditoría de sistema distribuido (con ojos de profesor escéptico)

Revisión de solo lectura del código (`src/app/`, `template.yaml`) y de la documentación, al 9 de noviembre de 2026. **No cambié ninguna funcionalidad**; los arreglos de la sección 4 esperan tu aprobación. Valores: **cumple**, **parcial**, **no cumple**. «Evidencia» es el archivo donde se ve.

## 1. Veredicto en una frase
RFHA-IES hoy es un **middleware serverless multi-institución con datos particionados por universidad**, no un conjunto de nodos autónomos que cooperan. Es defendible como *federación lógica*; no lo es si el profesor exige nodos físicamente independientes, comunicación entre nodos y fallos reales.

## 2. Evaluación por propiedad

> Los «Hallazgos» describen el estado **antes** de los arreglos del 1 de diciembre de 2026; los puntos 4, 7 y 10 ya se mejoraron (sección 4).

| # | Propiedad | Estado | Evidencia | Hallazgo | Arreglo simple |
|---|---|---|---|---|---|
| 1 | **Nodos autónomos** (cada IES con su almacenamiento y punto de entrada) | **Parcial** | `template.yaml`: una función, una HTTP API, tablas compartidas | Todas las universidades pasan por la misma Lambda y las mismas tablas, separadas por `node_id` en la clave. La autonomía es lógica (API Key y propiedad por nodo). | Un segundo stack `rfha-node-b` con su propia Lambda y tabla, y el middleware que lo consulta por HTTP. |
| 2 | **Distribución y propiedad de los datos** | **Parcial** | `routers/sync.py` (el dueño sale de la API Key), `routers/syllabus.py` | Cada nodo solo escribe lo suyo y es dueño de sus syllabus (se cumple por software), pero físicamente están en la misma tabla. | Igual que el punto 1, o una tabla por IES (más recursos, mismo código). |
| 3 | **Replicación y modelo de consistencia (CAP)** | **Parcial** | `routers/sync.py` (`records.upsert` y luego `replicas.upsert`), `routers/federated.py` | La réplica se escribe **en la misma petición, de forma síncrona**, en otra tabla de la misma cuenta y región. No hay retraso de replicación, por eso no se puede demostrar consistencia eventual. Si falla la segunda escritura, el primario queda adelantado (no hay compensación). | Replicar de forma asíncrona (DynamoDB Streams) y mostrar el desfase; o dejar documentado que es replicación síncrona (CP en escritura, AP en lectura). |
| 4 | **Tolerancia a fallos con failover demostrable** | **Parcial → mejorado (D-41)** | `federated.py` (`x_simulate_down`, `SIMULATE_NODE_DOWN`) | El failover cambia a la réplica cuando el primario **falla o se simula**. La caída se activa con un encabezado o una variable de entorno, no por una falla real. El requisito de 2000 ms (RF-09) **no está implementado como tiempo de espera**: solo se atrapan excepciones. | Agregar un tiempo de espera real a la lectura del primario y una prueba que lo exceda; mantener el simulador como herramienta de demostración. |
| 5 | **Transparencia** | **Cumple** (con matices) | `claims["origin"]` del token, `X-Data-Source` | Ubicación: quien consulta no sabe dónde está el dato (una URL, el origen sale del token). Acceso: mismo formato para todos. Replicación: visible solo por `X-Data-Source`, a propósito. Fallos: oculta el cambio a la réplica. | Ninguno. |
| 6 | **Comunicación entre nodos** (tiempos de espera, reintentos, idempotencia) | **No cumple** | `routers/federated.py` | No hay mensajes entre nodos: el middleware lee las tablas directamente. No hay reintentos ni tiempos de espera hacia un «nodo». Lo único idempotente son los upserts y las lecturas. | Resuelto si se hace el punto 1: el middleware llama a cada nodo por HTTP con tiempo de espera y un reintento. |
| 7 | **Concurrencia** | **Parcial → mejorado (D-42)** | `repositories.py` (`DynamoRecordRepository.upsert`, SD-01) | Hay control optimista de escritura por `synced_at`. **Hallazgo nuevo:** el contador de 5 intentos del portal (`LOCK#cédula`) hace *leer y luego escribir*, sin condición: con peticiones paralelas se pueden superar los 5 intentos. No hay pruebas de concurrencia real. | Contador atómico con `UpdateItem ADD failures :1`; una prueba que lance peticiones simultáneas. |
| 8 | **Escalabilidad** | **Cumple por diseño**, sin medición | `template.yaml` (on-demand, Lambda) | Lambda y DynamoDB bajo demanda escalan solos. Pero hay **`Scan` en rutas calientes** (búsqueda por cédula, por hash de API Key, catálogo por nodo): costo lineal con el tamaño de la tabla. | Índices secundarios (GSI) para `document_number` y `api_key_hash`. |
| 9 | **Heterogeneidad y apertura** | **Parcial** | OpenAPI en `/docs` | API REST/JSON abierta y documentada. Pero todos los nodos usan el mismo esquema y el mismo almacenamiento: no hay heterogeneidad real. | Aceptar y explicarlo: la apertura está en el contrato. |
| 10 | **Seguridad distribuida** | **Cumple** (bitácora ya de solo anexado, D-43) | `tokens.py`, `routers/audit.py`, `template.yaml` | Consentimiento por token con destino y alcance, revocación inmediata, bitácora de cada consulta. **Observación:** la bitácora se llama «inmutable», pero la Lambda tiene permisos `Crud` sobre `AuditLogsTable`, no solo `PutItem` (BRECHAS B8). | Cambiar la política de esa tabla a solo `PutItem` y `Query/Scan`. |
| 11 | **Orden y tiempo** | **Parcial** | `synced_at`, `version` de syllabus, `exp` del token | Se usan marcas de tiempo ISO y versiones; no hay relojes lógicos. La vigencia del token depende del reloj de la Lambda (sincronizado por AWS). | Documentar el supuesto; no hace falta más para este alcance. |

## 3. Señales de alarma que un profesor buscaría

| Señal | ¿Está? |
|---|---|
| Una sola tabla compartida por todas las IES | **Sí** (`RecordsTable`, `SyllabusTable`, `NodesTable`). |
| Una sola Lambda que hace todo | **Sí** (`rfha-app`). |
| Réplica sin demostración | No: hay un simulador, pero la «caída» es un interruptor. |
| Failover que solo existe en el documento | No: existe en el código y tiene pruebas; falta el tiempo de espera real. |
| «Distribuido» entendido como «está en la nube» | **Riesgo:** el README y la arquitectura insisten en AWS; hay que defender la distribución por *datos y control*, no por la nube. |
| Ausencia de pruebas que simulen fallos | **Parcial:** hay pruebas de failover y de integridad, no de latencia, particiones ni concurrencia. |

## 4. Plan de arreglos (de mayor a menor impacto en la defensa)

**Hechos el 1 de diciembre de 2026** (con pruebas): prioridad 2 (tiempo de espera real de 2000 ms, D-41), prioridad 3 (contador atómico, D-42) y prioridad 5 (bitácora de solo anexado, D-43). **Siguen pendientes** las prioridades 1, 4 y 6 (segundo nodo real, replicación asíncrona e índices), que son trabajos grandes.

**Cómo quedaron:**
- **Tiempo de espera (D-41):** la lectura del primario corre con un límite de `PRIMARY_TIMEOUT_SECONDS` (2,0 s por defecto). Si se pasa o da error, la consulta responde desde la réplica y la bitácora anota «por tiempo de espera» o «por error del nodo». Prueba con un primario simulado lento.
- **Intentos atómicos (D-42):** el intento se cuenta **antes** de revisar la clave, con `UpdateItem ADD` en DynamoDB. Con 20 peticiones simultáneas, solo se revisan 4 claves (401) y el resto recibe 429. Antes, una ráfaga podía adivinar más de 5 veces.
- **Bitácora (D-43):** la Lambda tiene solo `PutItem`, `GetItem`, `Query`, `Scan` y `DescribeTable` sobre `AuditLogsTable`; sin `UpdateItem` ni `DeleteItem`. Una prueba revisa la plantilla.

| Prioridad | Arreglo | Estado | Esfuerzo | Costo | Demostrable en vivo |
|---|---|---|---|---|---|
| 1 | **Segundo nodo real** (otra Lambda y otra tabla) consultado por HTTP con tiempo de espera y reintento. Cierra los puntos 1, 2 y 6. | **Pendiente** | Alto | USD 0 | Sí: apagar el nodo B |
| 2 | Tiempo de espera real de 2000 ms. | **Hecho** | Bajo | USD 0 | Sí |
| 3 | Contador atómico y prueba concurrente. | **Hecho** | Bajo | USD 0 | Sí |
| 4 | Replicación asíncrona con DynamoDB Streams. | **Pendiente** | Medio | USD 0 | Sí, con el desfase visible |
| 5 | Bitácora de solo anexado. | **Hecho** | Bajo | USD 0 | Sí |
| 6 | Índices en lugar de `Scan`. | **Pendiente** | Medio | USD 0 | Sí |

### (Tabla original, antes de los arreglos)

| Prioridad | Arreglo | Esfuerzo | Costo | Demostrable en vivo |
|---|---|---|---|---|
| 1 | **Segundo nodo real** (`rfha-node-b`: otra Lambda y otra tabla) y el middleware lo consulta por HTTP con tiempo de espera y reintento. Cierra los puntos 1, 2 y 6. | Alto (un stack nuevo y un cliente HTTP) | USD 0 (Free Tier) | Sí: apagar el nodo B y ver el failover real |
| 2 | **Tiempo de espera real de 2000 ms** en la lectura del primario, con prueba. Cierra el punto 4. | Bajo | USD 0 | Sí |
| 3 | **Contador atómico** de intentos y prueba concurrente. Cierra el hallazgo del punto 7. | Bajo | USD 0 | Sí (`demo_distribuido.py`) |
| 4 | **Replicación asíncrona** con DynamoDB Streams para mostrar consistencia eventual. Punto 3. | Medio | USD 0 | Sí, con el desfase visible |
| 5 | **Bitácora de solo anexado** de verdad (política `PutItem`). Punto 10. | Bajo | USD 0 | Sí |
| 6 | **Índices** en lugar de `Scan`. Punto 8. | Medio | USD 0 | Sí (medición de tiempos) |

## 5. Qué ya se puede demostrar hoy
`scripts/demo_distribuido.py` (solo lectura de lo existente, contra AWS): revocación que corta una consulta al instante, failover con la réplica, y una ráfaga de consultas simultáneas desde varios hilos. Ver `docs/DEFENSA_SISTEMA_DISTRIBUIDO.md`.
