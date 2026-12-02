# Revisión de la interfaz y los textos (rama `fix/revision-ui`)

Herramientas: `scripts/revision_visual.py` (Playwright: 8 pantallas, de 1920×1080 a 390×844 y zoom 125/150 %) y `scripts/revisar_textos.py` (usted, glosario, tildes, signos, formatos). Resultados en `docs/revision_visual/`. Términos en `docs/GLOSARIO_TERMINOS.md`.

| Id | Página | Problema | Severidad | Evidencia | Solución | Estado |
|---|---|---|---|---|---|---|
| REV-01 | /consulta | La consulta no mostraba programa, facultad, universidad de origen, plan completo ni homologación; el ejemplo tenía 3 asignaturas por semestre | alta | pedido del usuario | Endpoint `curriculum` (D-45), consulta con datos del estudiante, historial por periodo, plan de 8 semestres × 5 asignaturas con syllabus y homologación; datos reales de los planes de prueba (D-49) | corregido |
| REV-02 | /exposicion | `datos.js` y `exposicion.js` declaraban `historial` a la vez (error de sintaxis al cargar juntos) | alta | `ensayo_exposicion.py`: «Identifier 'historial' has already been declared» | La función de `datos.js` se llama `construirHistorial` | corregido |
| REV-03 | todas | Menú distinto en cada página y que desaparecía al hacer scroll | alta | revisión visual (menu-distinto) | Mismo menú de 10 enlaces, cabecera fija (D-48) | corregido |
| REV-04 | todas (768 y 390 px) | Enlaces del menú fuera de la pantalla | alta | resultado_local.md (boton-recortado) | Tableta: menú en dos filas; celular: fila deslizable con borde desvanecido y página actual a la vista | corregido |
| REV-05 | /consulta | Columnas distintas en cada semestre; códigos y periodos partidos en dos líneas | media | captura `local_consulta_historial_completo.jpg` | Tablas con columnas fijas, `nowrap` en código, periodo y botón; deslizamiento dentro del marco en celular | corregido |
| REV-06 | /exposicion | Duraciones con punto («0.3 s») y fecha ISO del token | media | captura `local_exposicion_ruta_completa.jpg` | Coma decimal, espacio de no separación y fecha dd/mm/aaaa con hora de Bogotá (D-47) | corregido |
| REV-07 | todas (390 px) | Marca «RFHA-IES» y selector de ruta con área táctil menor de 44 px | media | resultado_local.md (area-tactil) | Alto mínimo de 2,75rem | corregido |
| REV-08 | interfaz y API | Tuteo, «materia», «consentimiento», «contraseña», «retirada» | media | textos.md | Usted y glosario; la API conserva el valor `RETIRADA` | corregido (0 hallazgos en interfaz y API) |
| REV-09 | /registro-nodo | Descripción con tuteo («Solicita… tu universidad») | baja | textos.md | «Solicite el alta de su universidad» | corregido |

Notas:

- Los hallazgos «botón tapado» de «Saltar al contenido» eran falsos positivos: el enlace está fuera de la pantalla hasta recibir el foco. La revisión ahora lo comprueba con el primer Tab.
- El diccionario español de `pyspellchecker` no trae muchas formas conjugadas; por eso el script solo marca tildes faltantes de alta confianza y el resto se revisó leyendo los textos.
- `demo/` (stack `rfha-demo`) no se tocó.
- La revisión visual completa contra AWS quedó pendiente por tiempo antes de la exposición; se verificó en AWS con `ensayo_exposicion.py --completa`, los 8 botones «Cargar ejemplo válido» y `smoke_aws.py`.
