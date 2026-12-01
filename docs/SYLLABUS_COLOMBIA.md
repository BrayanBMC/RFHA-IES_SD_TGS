# Syllabus y homologación en Colombia (consulta de noviembre de 2026)

Investigación breve que sustenta el diseño de HU-11 a HU-14. **Separa lo verificado de lo que no pude verificar.** Las fuentes se parafrasean; los enlaces permiten leer el texto completo.

## 1. Lo que sí se verificó

| Tema | Hallazgo | Fuente |
|---|---|---|
| **Marco de calidad** | El Decreto 1330 de 2019 reglamenta el registro calificado de programas de educación superior: condiciones de calidad y crédito académico. | [Función Pública, Decreto 1330 de 2019](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=98270), [Presentación del decreto](https://es.scribd.com/presentation/727448633/Presentacio-n-Contextualizacio-n-Normativa) |
| **Cambio de 2024** | El Decreto 529 de 2024 modifica parcialmente el capítulo del Decreto 1075 de 2015 sobre registro calificado, con énfasis en autonomía institucional y diversidad; derogó resoluciones anteriores sobre programas en zonas rurales. | [Ministerio de Educación](https://mineducacion.gov.co/portal/salaprensa/Comunicados/420551:Expedido-el-Decreto-que-cumple-con-la-transformacion-del-Sistema-de-Aseguramiento-de-la-Calidad-de-la-Educacion-Superior), [Alcaldía de Bogotá, Decreto 529](https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=154517&q) |
| **La homologación la define cada IES** | Los reglamentos de cada universidad fijan sus reglas. Ejemplo: la Universidad de Pamplona la define como el reconocimiento de asignaturas aprobadas cuando objetivos, contenidos, intensidad horaria y/o créditos son equivalentes y similares. | [Procedimiento PGA-17, Universidad de Pamplona](https://www.unipamplona.edu.co/unipamplona/portalIG/home_13/recursos/gestion_academica/procedimientos/21042026/pga_17_homologaciones_v_02.pdf) |
| **Criterios típicos** | La Universidad Nacional indica que sus consejos de facultad pueden homologar asignaturas cursadas en otras instituciones cuando son similares por contenido, intensidad o tipología. Otras exigen anexar notas con intensidad horaria y contenido programático. | [Universidad Nacional, Enfermería](https://enfermeria.bogota.unal.edu.co/fileadmin/Portafolio_de_Servicios/Area_Curricular_Enfermeria/5_HOMOLOGACION_CONVALIDACIONES.pdf), [Universidad Militar Nueva Granada](https://umng.edu.co/estudiantes/homologaciones/) |
| **Hay reglamentos propios de homologación** | La Universidad de los Andes publica un «Reglamento de Homologación y Validación de Materias» que aplica a transferencias externas. | [Uniandes](https://www.uniandes.edu.co/es/descargar/documento-reglamento-de-homologacion-y-validacion-de-materias-uniandes) |
| **Momento del estudio** | Algunas universidades hacen el estudio una sola vez, al admitir al aspirante. | [Compensar](https://ucompensar.edu.co/inscripciones/homologacion/) |
| **Crédito académico = 48 horas** | Varias fuentes secundarias y reglamentos de crédito coinciden en 48 horas de trabajo del estudiante por crédito, incluidas las horas con acompañamiento docente y las independientes. | [Reglamento de créditos (ejemplo)](https://es.scribd.com/document/623949651/reglamento-sistema-credito-academico) |

## 2. Lo que NO pude verificar (queda «por verificar»)

- **El texto oficial del artículo del crédito académico** en el Decreto 1330 (la página oficial no cargó en mi herramienta). El proyecto asume 48 horas por crédito, que coincide con las fuentes secundarias; la constante es `HOURS_PER_CREDIT` en `src/app/models.py` y se cambia en un solo lugar.
- **Porcentajes concretos** de coincidencia de contenidos, número máximo de créditos homologables y nota mínima de cada universidad: los PDF de reglamentos no se pudieron leer con la herramienta. Por eso las reglas del proyecto **son parámetros por universidad** y los valores de los datos de prueba son **inventados** (ver `docs/DATOS_DE_PRUEBA.md`).
- **Formato exacto del syllabus** de cada IES. No revisé 4 o 5 formatos reales; los campos usados salen del conocimiento general de un microcurrículo (código, créditos, horas, prerrequisitos, resultados de aprendizaje, contenidos por unidades, metodología, evaluación, bibliografía) y quedan como propuesta.
- **Ley 1581 de 2012 (habeas data):** no la consulté en esta fase. El diseño ya exige consentimiento explícito, acotado en el tiempo y revocable; falta una revisión jurídica de cómo aplica a compartir historiales entre IES.
- **Ajustes de 2025–2026** al marco normativo: no encontré ni busqué más allá del Decreto 529 de 2024.

## 3. Qué decisiones de diseño salen de esto

| Decisión | Motivo |
|---|---|
| Las reglas de reconocimiento son **parámetros de cada IES** (`PUT /api/v1/node/homologation-rules`). | La homologación es autonomía de cada universidad, y no pude verificar valores reales. |
| El resultado es una **sugerencia** (`SUGERIDA_TOTAL`, `SUGERIDA_PARCIAL`, `NO_SUGERIDA`, `SIN_SYLLABUS`) con las razones. | Decide el consejo o comité de facultad, no el sistema. |
| Se comparan **contenidos** (80 %) y nombre (20 %), más créditos, nota y antigüedad. | Son los criterios que repiten los reglamentos revisados: contenido, intensidad/créditos y notas. |
| El syllabus guarda **versión y vigencia**, y el historial apunta a la versión que se cursó. | Un syllabus cambia con el tiempo; se compara lo que realmente se vio. |
| El permiso del estudiante tiene **alcance** (`historial`, `syllabus`, `homologacion`). | Cada uso de los datos necesita su consentimiento. |
| La escala 0,0 a 5,0 con aprobación en 3,0 sigue como supuesto del proyecto. | Es la escala más común; se parametriza con `min_grade` por IES. |

Content was rephrased for compliance with licensing restrictions.
