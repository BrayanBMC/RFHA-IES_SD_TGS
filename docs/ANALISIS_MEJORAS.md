# Análisis de lo mejorado (9 de noviembre de 2026)

Comparación de lo planeado en `docs/PROMPT-AGENTE-RFHA-IES.md` y `docs/BRECHAS.md` con lo que hay en el repositorio. Solo lectura: no cambié nada para escribir este análisis. Lo que no pude verificar lo digo.

## 1. Historias

| Historia | Estado | Evidencia |
|---|---|---|
| HU-01 a HU-05 | Completas | Documentos `docs/historias/HU-01.md` a `HU-05.md`, pruebas y despliegue verificado |
| HU-06 y HU-07 | Completas (consulta federada con DynamoDB; 6 controles de bloqueo) | `HU-06.md`, `HU-07.md`, `tests/test_hu06_07_federated.py` |
| HU-08 (réplica) | Hecha en el código, sin documento de historia | `tests/test_hu08_failover.py`, tabla `ReplicasTable`, encabezado `X-Simulate-Down` |
| HU-09 (auditoría) | Hecha en el código, sin documento de historia | `tests/test_hu09_audit.py`, `src/app/routers/audit.py` |
| HU-10 (interfaz) | Hecha en gran parte; la revisión manual con lector de pantalla **no** se ha hecho | `tests/test_hu10_frontend_full.py` |
| Extra | Reportes PDF para el administrador | `src/app/reports.py` |

## 2. Brechas (`docs/BRECHAS.md`)
Cerradas por el desarrollo: B1 (clave del estudiante), B2 (administrador), B5 (lista negra), B11 (límites de entrada), B12 (upsert), y el límite de intentos. Parciales: B3 y B6 (cerradas en HU-06 por el claim `origin` y la verificación de firma, pero el documento no lo refleja del todo), B4 (claims emitidos y validados). **Abiertas:** A3/A7 (tiempo de respuesta frente a 1,5 s sin medir en AWS), B7 (réplica: ver riesgo 2), B8 (inmutabilidad de la bitácora: la Lambda tiene permisos `Crud` sobre `AuditLogsTable`, no solo `PutItem`), C1 (costos reales sin revisar en Billing).

## 3. Diferencias entre el documento de requerimientos y el código
- El levantamiento original no está en el repositorio (D-20); la adenda de frontend sí.
- Dos de las 5 tablas (`ReplicasTable`, `AuditLogsTable`) no estaban en el modelo de datos inicial.
- El README y `ARQUITECTURA_Y_MODULOS.md` se actualizaron muchas veces desde fuera de este flujo; puede haber contradicciones menores (por ejemplo la región).

## 4. Calidad
- **Pruebas:** 185 pasan en local antes de esta fase (39 de la demo y 146 de la app final). Sin medir la cobertura.
- **Sin prueba automática:** el despliegue real (solo la prueba de humo manual), el comportamiento de DynamoDB real (se usa `moto`) y la accesibilidad con lector de pantalla.
- **Deuda visible:** `Scan` en lugar de índices en las tablas; `ReplicasTable` escrita por el mismo proceso que escribe el primario; reportes PDF añaden `reportlab` al paquete (17 MB).

## 5. Primer vistazo (solo lectura): los 5 mayores riesgos de «esto no es un sistema distribuido»
No los arreglé; se tratan en la Fase 4.

1. **Una sola Lambda y una sola base de datos compartida.** Todas las universidades pasan por el mismo código y comparten las mismas tablas (separadas solo por `node_id`). Un profesor puede decir que es una aplicación centralizada con varios inquilinos.
2. **La «réplica» es otra tabla de la misma cuenta y región.** El failover se activa con un encabezado o una variable de entorno, no por una caída real; no hay nodos independientes que fallen.
3. **Los nodos no se comunican entre sí.** No hay mensajes entre universidades: el middleware lee las tablas directamente. No hay reintentos, tiempos de espera ni idempotencia entre nodos.
4. **No hay región ni zona secundaria.** Es un despliegue de una región; la tolerancia a fallos real depende de lo que AWS ya ofrece (varias zonas), no de lo construido.
5. **Consistencia y concurrencia sin demostración.** Hay control optimista de escritura (SD-01), pero no hay pruebas que simulen particiones, latencia ni escrituras simultáneas reales.

## 6. Oportunidades que abre el trabajo reciente
Los syllabus con versión y vigencia dan un caso de uso donde cada IES **publica y es dueña** de su catálogo, y el middleware solo lo federa: eso refuerza el argumento de distribución de datos (HU-11 a HU-14).
