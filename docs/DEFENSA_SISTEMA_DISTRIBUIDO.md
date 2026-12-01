# Defensa: «¿esto es un sistema distribuido?»

Las 15 preguntas más difíciles de un profesor escéptico, con una respuesta corta y honesta, la evidencia y cómo demostrarla. Se basa en `docs/AUDITORIA_DISTRIBUIDO.md`: **donde el proyecto es débil, la respuesta lo dice**. Para demostrar en vivo: `python scripts/demo_distribuido.py <url>` (pasos 1 a 5 abajo).

## Idea central para empezar
> «RFHA-IES es una **federación**: cada universidad es dueña de sus datos y de su catálogo, y un middleware sin estado coordina quién puede ver qué. La distribución es de **datos y de control**, no de servidores propios por universidad. Hoy los nodos son lógicos; un nodo físico independiente es la mejora siguiente.»

| # | Pregunta del profesor | Respuesta corta | Evidencia | Cómo demostrarlo |
|---|---|---|---|---|
| 1 | ¿Dónde está lo distribuido si todo corre en una Lambda? | Los datos tienen dueño por universidad y el control está desacoplado de los datos (el middleware decide, las tablas guardan). Lo físico es una sola Lambda, y lo reconozco. | `template.yaml`, `routers/sync.py` | Mostrar que una universidad no puede escribir datos de otra (API Key) |
| 2 | ¿Cada universidad tiene su propia base de datos? | Lógicamente sí (clave `node_id`); físicamente comparten tablas. Es una limitación consciente de costo cero. | `repositories.py` | Mostrar `RecordsTable` por nodo en la consola |
| 3 | ¿Qué pasa si se cae una universidad? | La consulta cae a la réplica y devuelve el historial con `X-Data-Source: Replica`. La caída es simulada (encabezado), no real. | `routers/federated.py`, `tests/test_hu08_failover.py` | Paso 2 de la demo |
| 4 | ¿Cómo sabes que el failover funciona en 2 segundos? | La lectura del primario tiene un tiempo de espera de 2,0 s (`PRIMARY_TIMEOUT_SECONDS`); si se pasa o falla, responde la réplica y la bitácora anota el motivo. Probado con un primario simulado lento. La caída sigue siendo simulada, no real. | `routers/federated.py` (`_read_primary`), `tests/test_fase4_mejoras.py` | Paso 2 de la demo |
| 5 | ¿Cómo se replican los datos y qué consistencia ofrece? | La réplica se escribe en la misma petición (síncrona): lecturas del primario son consistentes; si falla la segunda escritura queda un desfase sin compensar. En CAP: consistencia en escritura, disponibilidad en lectura. | `routers/sync.py` | Sincronizar y consultar con `X-Simulate-Down` |
| 6 | ¿Qué es un «nodo» aquí? | Una universidad con API Key, estado (`ACTIVO`), historiales y syllabus propios. | `routers/admin.py` | Aprobar un nodo en `/admin` |
| 7 | ¿Los nodos se hablan entre sí? | **No.** Todo pasa por el middleware; no hay mensajes entre nodos, reintentos ni tiempos de espera hacia ellos. | `AUDITORIA_DISTRIBUIDO.md` punto 6 | — |
| 8 | ¿Qué transparencias tiene? | Ubicación (una URL; el origen sale del token), acceso (mismo contrato), replicación y fallos (el cambio a la réplica es invisible salvo por `X-Data-Source`). | `tokens.py`, `federated.py` | Pasos 1 y 2 |
| 9 | ¿Qué pasa con peticiones simultáneas? | Lambda crea varios entornos en paralelo y las escrituras llevan control optimista. El contador de intentos del portal es atómico (`UpdateItem ADD`) y cuenta antes de revisar la clave: con 20 peticiones simultáneas solo se revisan 4 claves. | `repositories.py` (SD-01 y `count_attempt`), `test_fase4_mejoras.py` | Paso 3 de la demo |
| 10 | ¿Cómo evitas que alguien use un permiso ajeno? | El token lleva destino (`aud`), titular (`sub`), alcance (`scp`) y `jti`; se verifica firma, vigencia, destino y lista negra. | `tokens.py` | Paso 4 |
| 11 | ¿Cómo se revoca un permiso en un sistema sin estado? | El `jti` se marca revocado en `TokensTable` y cada consulta lo verifica: efecto inmediato en todas las instancias, porque el estado vive en la base, no en la Lambda. | `routers/students.py` | Paso 5 |
| 12 | ¿Cómo sabes que los datos no fueron alterados? | Firma SHA-256 del historial, recalculada en cada lectura; si no coincide, responde 500. | `security.py`, `test_hu06_07_federated.py` | Alterar una nota en la tabla y consultar |
| 13 | ¿La bitácora es realmente inmutable? | Para la aplicación sí: la Lambda solo puede escribir y leer `AuditLogsTable`; no tiene `UpdateItem` ni `DeleteItem`. Quien tenga permisos de administrador de la cuenta de AWS sí podría borrar, y eso se reconoce. | `template.yaml`, `test_la_lambda_solo_puede_anexar_y_leer_la_bitacora` | Mostrar la política del rol en IAM |
| 14 | ¿Escala? | Lambda y DynamoDB bajo demanda escalan solos; pero hay `Scan` en rutas calientes que crecen con la tabla. Se medirían y se cambiarían por índices. | `repositories.py` | Ráfaga del paso 3 |
| 15 | ¿Y si te digo que esto es una app web normal en la nube? | Sería cierto si solo hubiera una base y un dueño. Aquí cada institución es dueña de sus datos, decide a quién los comparte y puede retirar el permiso; esa gobernanza descentralizada es lo que se federa. El siguiente paso para reforzarlo es un segundo nodo real. | `docs/ARQUITECTURA_Y_MODULOS.md` | Todo el recorrido de `demo_distribuido.py` |

## Guion de la demostración (5 minutos)
1. **Ubicación:** la Universidad Nacional consulta un historial que vive en la Distrital; el origen sale del token.
2. **Failover:** misma consulta con el origen «caído»: responde la réplica.
3. **Concurrencia:** 20 consultas simultáneas desde hilos distintos; todas 200.
4. **Permiso intransferible:** la Javeriana usa el token de la Nacional: 403.
5. **Revocación:** el estudiante revoca; la siguiente consulta: 403.

## Qué NO decir
- «Está en AWS, por eso es distribuido.»
- «Tiene alta disponibilidad probada»: la conmutación a réplica está simulada y no se midió su tiempo.
- «La bitácora es inmutable» sin la salvedad de los permisos.
