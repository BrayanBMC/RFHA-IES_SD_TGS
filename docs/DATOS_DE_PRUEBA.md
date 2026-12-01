# Datos de prueba de syllabus y homologación

Todo es **sintético** (`synthetic: true`). Los nombres de universidades son los de los nodos de ejemplo del proyecto, pero **el contenido de los syllabus es inventado y no es información oficial de ninguna de ellas**. Los estudiantes, cédulas y notas son ficticios. La bibliografía son libros de texto conocidos asignados a cada área como sugerencia, no el listado oficial de ninguna universidad.

## 1. Cómo cargarlos

```powershell
.\.venv\Scripts\python.exe scripts\seed_syllabus.py --dry-run            # valida el esquema y cuenta (no llama a la app)
.\.venv\Scripts\python.exe scripts\seed_syllabus.py --target local       # app local (run-app.cmd): registra y aprueba las 4 universidades solo
.\.venv\Scripts\python.exe scripts\seed_syllabus.py --target aws         # app en AWS (usa las API Keys de docs/CREDENCIALES_Y_GUIA_AWS.md)
```

- **Idempotente:** se puede repetir; actualiza en vez de duplicar (upsert por código y versión).
- **Por lotes:** 50 syllabus y 20 estudiantes por petición. Muestra los conteos al final.
- **Local:** la app guarda en memoria; si ya registraste las universidades, reinicia la app antes de volver a cargar.
- Los datos se **generan de forma determinista** desde `scripts/seed_data/` (`subjects.py` con el contenido de cada materia, `programs.py` con universidades, programas y reglas, `builder.py` con el generador). Las pruebas `tests/test_seed_data.py` validan todo.

## 2. Qué contiene

| Universidad | Programas | Syllabus | Con dos versiones |
|---|---|---|---|
| Universidad Distrital (`UD`) | Ingeniería en Telemática · Ingeniería Industrial | 87 | 7 |
| Universidad Nacional (`UN`) | Ingeniería de Sistemas y Computación · Estadística | 91 | 11 |
| Pontificia Universidad Javeriana (`PUJ`) | Ingeniería Electrónica · Contaduría Pública | 90 | 10 |
| Universidad de los Andes (`UA`) | Economía · Administración de Empresas | 89 | 9 |
| **Total** | **8 programas** | **357** | **37** |

- **Plan completo por programa:** 8 semestres × 5 asignaturas (40), entre 100 y 150 créditos. Códigos como `TEL-301` (programa, semestre, posición).
- **Cada syllabus** trae código, nombre, facultad, programa, semestre, tipo (obligatoria, electiva, institucional), créditos, horas directas e independientes (suman créditos × 48), prerrequisitos, descripción, resultados de aprendizaje, unidades con sus temas, metodología, evaluación (suma 100 %), bibliografía, modalidad, versión y vigencia.
- **Materias comunes entre universidades** (Cálculo, Álgebra Lineal, Física, Programación, Bases de Datos, Estadística, Contabilidad, etc.): cada universidad dicta la misma materia con más o menos temas propios (UD completa, UN con un tema menos, PUJ con dos, UA con tres) y algunas con créditos distintos. Eso produce coincidencias altas, medias y bajas.
- **Versiones:** 37 asignaturas tienen versión 1 (2018–2023, con menos temas) y versión 2 (desde 2024). Los historiales apuntan a la versión que el estudiante cursó.

### Reglas de homologación de cada universidad (inventadas)

| | Coincidencia total | Parcial | Tolerancia de créditos | Nota mínima | Antigüedad máxima |
|---|---|---|---|---|---|
| UD | 60 % | 35 % | 1 | 3,0 | 10 años |
| UN | 65 % | 40 % | 1 | 3,5 | 8 años |
| PUJ | 60 % | 35 % | 0 | 3,0 | 5 años |
| UA | 70 % | 45 % | 1 | 3,5 | 6 años |

## 3. Estudiantes (13 fijos y los aleatorios de un clic)

**Estudiantes nuevos al azar:** en `/panel-nodo`, con la API Key de una universidad que tenga syllabus publicados, el botón **«Generar y sincronizar estudiantes aleatorios»** crea de 1 a 10 estudiantes **nuevos en cada clic**: nombre, documento, código y clave al azar, un programa de esa universidad, entre 1 y 8 semestres cursados, las materias de esos semestres con la **versión del syllabus vigente el año en que se cursaron**, notas entre 3,0 y 4,9, algunas reprobadas o retiradas y, si siguen activos, el semestre siguiente en curso. La tabla de resultado muestra el documento y la clave para entrar al portal. Un estudiante graduado cursó todos los semestres del programa.

**Los 13 estudiantes fijos (sembrados):**

La clave de todos sigue el patrón `Clave-<Nombre>-2026`. Entran en `/portal-estudiante` con su documento.

| Estudiante | Documento | Clave | Universidad y programa | Estado | Trayectoria |
|---|---|---|---|---|---|
| Ana María Rojas Pineda | `1001001001` | `Clave-Ana-2026` | UD · Telemática | Activo | 6 semestres, notas altas, 7.º en curso |
| Camilo Ernesto Vargas Mora | `1001001002` | `Clave-Camilo-2026` | UD · Industrial | Activo | Reprobó Física Mecánica (2,4) y la repitió (3,4); **retiró** Cálculo Integral |
| Juliana Beltrán Osorio | `1001001009` | `Clave-Juliana-2026` | UD · Telemática | **Retirado** | 4 semestres; caso de **transferencia** hacia otra universidad |
| Natalia Prieto Guzmán | `1001001013` | `Clave-Natalia-2026` | UD · Industrial | Activo | 6 semestres; reprobó y repitió Estadística Inferencial |
| Daniela Soto Echeverri | `1001001003` | `Clave-Daniela-2026` | UN · Sistemas | **Graduado** | 8 semestres completos, notas altas |
| Esteban Quintero Lara | `1001001004` | `Clave-Esteban-2026` | UN · Estadística | Activo | 3 semestres |
| Mateo Alejandro Ortiz Barón | `1001001012` | `Clave-Mateo-2026` | UN · Sistemas | Activo | 5 semestres con **notas bajas** (3,0 a 3,5) |
| Fabiola Cárdenas Ruiz | `1001001005` | `Clave-Fabiola-2026` | PUJ · Electrónica | Activo | 5 semestres; **retiró** Circuitos II |
| Gustavo Adolfo Peña Salazar | `1001001006` | `Clave-Gustavo-2026` | PUJ · Contaduría | Activo | 6 semestres |
| Laura Sofía Medina Castaño | `1001001011` | `Clave-Laura-2026` | PUJ · Electrónica | **Graduada** | 8 semestres, notas altas |
| Helena Márquez Duque | `1001001007` | `Clave-Helena-2026` | UA · Economía | Activo | 7 semestres, notas altas |
| Iván Darío Cortés Nieto | `1001001008` | `Clave-Ivan-2026` | UA · Administración | Activo | 2 semestres, notas bajas |
| Kevin Steven Ramírez Gil | `1001001010` | `Clave-Kevin-2026` | UA · **doble programa** | Activo | Economía y Administración a la vez (3 semestres de cada una) |

Cada estudiante también tiene su código estudiantil (`student_id`), visible en `scripts/seed_data/builder.py` (`STUDENTS`).

## 4. Escenarios de homologación con el resultado esperado

Resultados con la fecha de 2026 y las reglas de la tabla anterior. Se comprueban en `/homologacion`: la universidad destino usa **su** API Key y un token que el estudiante generó **para esa universidad** marcando «sugerencia de homologación».

| # | Estudiante → Destino | Qué ilustra (lectura prevista; las cifras sí están calculadas) | Aprobadas | Total | Parcial | No | Créditos sugeridos (total) |
|---|---|---|---|---|---|---|---|
| 1 | Juliana (UD) → UN | **Transferencia** de una estudiante retirada: la mayoría se reconoce | 20 | 16 | 2 | 2 | 47 |
| 2 | Ana (UD) → UN | Mismo contenido base, UN dicta con un tema menos | 30 | 24 | 2 | 4 | 72 |
| 3 | Ana (UD) → UA | Misma estudiante frente a una universidad más exigente: baja el reconocimiento | 30 | 7 | 4 | 19 | 19 |
| 4 | Daniela (UN) → UD | **Graduada**: casi todo se reconoce | 40 | 36 | 2 | 2 | 100 |
| 5 | Laura (PUJ) → UN | Programa distinto de otra universidad (Electrónica frente a catálogo de UN) | 40 | 22 | 4 | 14 | 60 |
| 6 | Gustavo (PUJ) → UA | Contaduría hacia una universidad con Economía y Administración | 30 | 22 | 6 | 2 | 61 |
| 7 | Helena (UA) → UD | Contenidos económicos frente a un catálogo técnico | 35 | 23 | 1 | 11 | 64 |
| 8 | Camilo (UD) → PUJ | **Tolerancia de créditos 0** en PUJ: diferencias de créditos bajan a parcial | 19 | 11 | 4 | 4 | 30 |
| 9 | Natalia (UD) → UN | Nota mínima de UN (3,5) deja fuera varias materias aprobadas con 3,0 a 3,4 | 30 | 17 | 0 | 13 | 50 |
| 10 | Kevin (UA, doble programa) → UD | Historial con dos programas | 30 | 20 | 1 | 9 | 52 |
| 11 | Iván (UA) → UN | **Notas bajas** frente a nota mínima de 3,5 | 10 | 1 | 1 | 8 | 2 |
| 12 | Mateo (UN) → UA | **Ninguna** materia alcanza la nota mínima de UA (3,5) | 25 | 0 | 2 | 23 | 0 |

Las cifras salen del mismo motor que usa la API (`src/app/syllabus.py`). Si cambias los datos o las reglas, vuelven a calcularse; la prueba `tests/test_hu11_14_syllabus.py` fija el comportamiento por regla (créditos, nota, antigüedad, sin syllabus, materia repetida).

## 5. Estados del consentimiento

| Estado | Cómo reproducirlo |
|---|---|
| **Vigente** | En `/portal-estudiante`, genera una autorización y úsala en `/consulta` o `/homologacion`. |
| **Revocado** | Revoca esa autorización en el portal y repite la consulta: 403 «revocado». |
| **Sin el alcance** | Genera la autorización sin marcar «syllabus» o «homologación»: `/homologacion` responde 403 «no autorizó el alcance». |
| **Expirado** | No se puede esperar 24 horas en una demostración; está cubierto por las pruebas (`test_token_expirado_devuelve_403`, `test_verify_token_rechaza_un_token_expirado`). |

## 6. Límites conocidos de los datos
- Un estudiante (cédula) tiene un solo historial: no hay dos registros con la misma cédula en nodos distintos (el portal toma el primero que coincide). La «transferencia» se representa con una estudiante **retirada** en su universidad de origen.
- Las materias **retiradas** se guardan con `withdrawn: true` y estado `RETIRADA`; no cuentan como aprobadas ni reprobadas.
- Los syllabus de universidades reales no se cargaron: no fue posible ni apropiado presentar contenido inventado como oficial.
