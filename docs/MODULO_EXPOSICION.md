# Modo Exposición

Guía de demostración **dentro de la propia aplicación**: recorre el sistema paso a paso, solo con botones, con llamadas **reales** a la API (nada simulado en el navegador).

- **Dónde está:** tarjeta «🎬 Modo Exposición» del menú de inicio (`/`) o directamente `/exposicion`. Funciona igual en local y en AWS, porque llama a la misma dirección que lo sirve.
- **Código:** `src/app/exposicion/` (router y cobertura) y `src/app/exposicion/static/` (página, estilos, `pasos.json` con los textos y `exposicion.js` con la lógica). No cambia ningún endpoint existente.
- **Sin dependencias:** HTML, CSS y JavaScript puros. No usa internet ni CDN.

## Cómo usarlo

1. Abre `/exposicion`. Elige **Ruta corta (10 min)** o **Ruta completa** (agrega 3 pasos de casos de borde).
2. Pulsa **▶ Ejecutar paso**. Los datos (claves, token, identificadores) pasan solos al siguiente paso.
3. Mira **Lo que pasa por dentro** (eventos reales, con milisegundos), el **diagrama** que ilumina los componentes y **Petición y respuesta reales** (las claves salen enmascaradas).
4. Cada tarjeta explica: qué vamos a hacer, qué problema resuelve, qué debe pasar, qué pasó, qué demuestra y un mini glosario.

| Tecla | Acción |
|---|---|
| Espacio o → | Ejecuta el paso; si ya se ejecutó, avanza |
| R | Repetir el paso |
| S | Saltar el paso (si otro paso lo necesita, se ejecuta solo) |
| N | Notas del presentador |
| D | Ver más (problema, resultado esperado y componentes) |

Botones inferiores: **Ensayar todo** (ejecuta la ruta seguida y muestra cuántos pasos salieron bien y cuánto tardó) y **Reiniciar demo** (empieza una corrida nueva con universidades y estudiante nuevos).

## Botón «Cargar ejemplo válido» en cada módulo

Si un profesor pide ver **cualquier** módulo, abre su pantalla y pulsa **Cargar ejemplo válido**: deja los campos listos con datos que funcionan y el módulo se puede usar con un clic más. La primera vez en una pestaña crea (llamadas reales) dos universidades `DEMO-…` aprobadas, los planes de estudio reales de los datos de prueba (Ingeniería en Telemática en el origen y Sistemas y Computación en el destino: **8 semestres × 5 asignaturas**, con créditos, prerrequisitos y syllabus completo) y **8 estudiantes** en distintos semestres, del primero al octavo y alguno graduado, con asignaturas aprobadas, reprobadas y repetidas, canceladas, en curso y pendientes. Después reutiliza esos datos y **cada clic elige un estudiante al azar**.

| Módulo | Qué carga el botón | Siguiente clic |
|---|---|---|
| `/registro-nodo` | NIT, nombre (al azar), dominio y correo válidos | «Solicitar registro» |
| `/admin` | Clave del administrador, registra **3 universidades pendientes** con nombres al azar y carga la lista | «Aprobar» en cualquier fila |
| `/panel-nodo` | API Key de la universidad origen y **5 estudiantes nuevos al azar** en el JSON, de distintos semestres | «Sincronizar historiales» |
| `/portal-estudiante` | Cédula y clave de un estudiante **al azar**, inicia sesión y elige la universidad destino con los tres alcances | «Generar autorización» |
| `/consulta` | API Key de la universidad destino, un estudiante **al azar** (de distinto semestre cada vez) y un token vigente | «Consultar historial»: muestra sus materias vistas y el plan de estudios completo con las pendientes |
| `/homologacion` | Lo mismo, con un estudiante al azar que ya tenga materias aprobadas | «Sugerir homologación» |
| `/auditoria` | Hace consultas de varios estudiantes al azar (y un intento bloqueado) y carga la bitácora de la universidad destino | — |
| `/reportes` | Clave del administrador y un tipo de reporte al azar | «Generar y Descargar Reporte PDF» |

- **Código:** `src/app/exposicion/static/ejemplo.js` (lógica por módulo) y `datos.js` (datos compartidos con el Modo Exposición). Cada página los carga al final.
- **Clave del administrador:** `/admin` y `/reportes` la necesitan. El botón la pide a `GET /exposicion/api/ejemplo/clave-admin`. **Riesgo aceptado por el equipo:** la clave ya está publicada en `docs/CREDENCIALES_Y_GUIA_AWS.md` (proyecto universitario). Para apagarlo: variable de entorno `EXPOSICION_CLAVE_ADMIN=0` en la función; entonces el botón avisa y la clave se escribe a mano.
- **Verificación:** `tests/test_ejemplos.py` comprueba que cada módulo tiene su botón, que los campos que rellena existen y que la clave no viaja en archivos estáticos. Además se probó cada módulo contra AWS con un navegador simulado (jsdom): se pulsa el botón y se llama a la API con lo que quedó en los campos.

## Qué hace por dentro

- Cada corrida crea universidades llamadas `DEMO-<código>` y un estudiante de demostración con datos nuevos, para no chocar con nada ni repetir NIT.
- El único privilegio especial es **aprobar** las universidades de la demostración (`POST /exposicion/api/approve/{id}`). La clave del administrador **se queda en el servidor** y el endpoint solo aprueba nodos cuyo nombre empiece por `DEMO-`.
- La caída de un nodo se simula con el encabezado `X-Simulate-Down` que **ya existía** (HU-08) y que afecta solo a esa petición.
- «Lo que pasa por dentro» muestra las respuestas reales y los eventos reales de la **bitácora de auditoría** (`GET /api/v1/audit/logs`), no un texto escrito de antemano.

## Variables de entorno

Usa las que la aplicación ya tiene (`ADMIN_KEY`, `JWT_SECRET`, tablas). Opcional: `EXPOSICION_CLAVE_ADMIN=0` apaga la entrega de la clave al botón de ejemplo (por defecto está activa). Con `ADMIN_KEY` vacía no se puede aprobar ningún nodo y el primer paso de preparación falla con un mensaje claro.

## Datos que quedan

La demostración **no borra** datos: cada corrida deja dos universidades `DEMO-…` y un estudiante en las tablas (unos pocos registros, dentro del Free Tier). **Reiniciar demo** crea datos nuevos, no borra los anteriores. Si quieres limpiarlos, `scripts/clean_aws_data.py` vacía las tablas (borra también los datos de ejemplo: úsalo con cuidado).

## Riesgo conocido y aceptado

Como el módulo está siempre disponible y es público, cualquiera puede registrar una universidad llamada «DEMO-…» y aprobarla con el endpoint del módulo. Ese nodo solo podría cargar sus propios historiales y consultar con tokens que un estudiante emita para él; no ve datos de nadie más. Es aceptable para un proyecto universitario; en producción se protegería con una clave propia del módulo o se apagaría.

## Ensayo sin interfaz

```
python scripts/ensayo_exposicion.py http://127.0.0.1:8000
python scripts/ensayo_exposicion.py https://ypybm0azfg.execute-api.us-east-2.amazonaws.com --completa
```
Ejecuta la misma lógica de los pasos (Node 18 o superior), imprime ✔/✖ y el tiempo de cada paso, y avisa si alguno tarda más de 5 s. Úsalo antes de salir a exponer.

## Cobertura de funcionalidades

Fuente: `src/app/exposicion/cobertura.py`. Una prueba automática falla si se agrega una ruta a la API sin cubrirla ni excluirla con motivo.

| Funcionalidad | Paso que la demuestra |
|---|---|
| `GET /health` | Presentación del sistema |
| `GET /api/v1/nodes/active` | Presentación del sistema |
| `POST /api/v1/nodes/register` | Preparar dos universidades y un estudiante (y casos de error) |
| `POST /api/v1/admin/nodes/{id}/approve` | Preparar (a través del endpoint del módulo, que usa la misma lógica) |
| `POST /api/v1/node/sync-records` | Preparar |
| `POST` y `GET /api/v1/node/syllabus` | Cada universidad publica sus syllabus |
| `PUT /api/v1/node/homologation-rules` | Cada universidad publica sus syllabus |
| `GET /api/v1/syllabus/{nodo}/{código}` | Cada universidad publica sus syllabus |
| `POST /api/v1/student/auth-token` | El estudiante da su consentimiento (y clave incorrecta, alcance limitado) |
| `GET /api/v1/federated/academic-history/{id}` | Consulta federada, bloqueos y caída de nodo |
| `GET /api/v1/federated/curriculum/{id}` | Consulta federada (plan de estudios con materias vistas y pendientes) |
| `GET /api/v1/federated/syllabus/{id}` | Homologación sugerida |
| `GET /api/v1/federated/homologation/{id}` | Homologación sugerida |
| `POST /api/v1/student/tokens/list` y `.../{jti}/revoke` | El estudiante revoca el permiso |
| `GET /api/v1/audit/logs` | Auditoría y resumen |
| `GET /api/v1/admin/nodes` | **Excluida:** exige la clave del administrador (no sale del servidor). Se ve en `/admin`. En la ruta completa se demuestra que sin clave da 403. |
| `PATCH /api/v1/admin/nodes/{id}/status` | **Excluida:** exige la clave del administrador. Se ve en `/admin`. |
| `GET /api/v1/admin/reports/network-summary` | **Excluida:** exige la clave del administrador y descarga un PDF. Se ve en `/reportes`. |

**No se puede demostrar en vivo:** el token expirado (vence a las 24 horas; solo se puede probar con una prueba automática que fije el reloj) y el bloqueo de 15 minutos tras 5 fallos (se muestra el primer intento fallido con los intentos restantes; el bloqueo completo lo cubre la prueba automática de concurrencia).

## Qué no se hizo y por qué

- **Cabecera `X-Demo-Trace`:** no se agregó. La traza interna sale de las respuestas reales y de la bitácora de auditoría, sin tocar los endpoints existentes.
- **Borrado de datos `DEMO-`:** no hay endpoints de borrado en la API; agregarlos habría creado una puerta nueva. Cada corrida usa datos nuevos.
- **Simulación de caída con un encabezado propio:** ya existía `X-Simulate-Down`; se reutiliza.
