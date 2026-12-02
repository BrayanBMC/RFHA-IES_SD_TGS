# Glosario de términos (español de Colombia, Bogotá)

Una sola forma aceptada por término, para la interfaz, los mensajes de la API y la documentación. Trato de **usted** o redacción impersonal; botones con verbo en infinitivo («Consultar historial», «Reiniciar demostración»). `scripts/revisar_textos.py` revisa estas reglas.

| Término aceptado | No usar | Uso en RFHA-IES | Fuente |
|---|---|---|---|
| **institución de educación superior (IES)** | centro educativo, facultad (como sinónimo) | Cada universidad de la red; en la red se llama **nodo**. | Ley 30 de 1992. |
| **programa académico** | carrera (en textos formales) | «Ingeniería en Telemática». | MEN, SNIES. |
| **facultad** | escuela (salvo nombre propio) | Unidad que ofrece el programa. | Uso de las IES colombianas. |
| **periodo académico** | ciclo, cuatrimestre | Formato `aaaa-n`: `2026-2`. | Uso de las IES colombianas. |
| **semestre** | curso (como nivel) | Nivel del plan de estudios: «semestre 5 de 8». | Uso de las IES colombianas. |
| **asignatura** | materia, ramo | Única forma en la interfaz y la API. | Decreto 1330 de 2019 y reglamentos estudiantiles. |
| **crédito académico** | crédito (solo, en definiciones) | Equivale a 48 horas de trabajo académico del estudiante. | [Decreto 1330 de 2019](https://www.mineducacion.gov.co/portal/normativa/Decretos/387348:Decreto-1330-de-julio-25-de-2019). |
| **syllabus** | sílabo, silabo, sillabo, microcurrículo | Documento con contenidos, créditos, evaluación y bibliografía de una asignatura. El equipo eligió la forma «syllabus». | Decisión del equipo (D-46). |
| **prerrequisito / correquisito** | requisito previo, pre-requisito | Asignaturas que deben aprobarse antes o cursarse a la vez. | Reglamentos estudiantiles. |
| **homologación** | convalidación | Reconocimiento que una IES hace de asignaturas cursadas en otra. **Convalidación** es otra cosa: el reconocimiento que hace el Ministerio de un título obtenido en el exterior. | [MEN, convalidación de títulos](https://mineducacion.gov.co/portal/Educacion-superior/Informacion-Destacada/196471:Convalidacion-de-titulos-otorgados-por-instituciones-de-educacion-superior-extranjeras); [MEN, preguntas frecuentes](https://www.mineducacion.gov.co/portal/convalidaciones/Convalidaciones-Educacion-Superior/355353:Preguntas-Frecuentes). |
| **historial académico** | expediente, récord | Datos del estudiante, asignaturas por periodo, notas y promedio. | Uso de las IES colombianas. |
| **nota** | calificación (en tablas), puntaje | Escala de **0,0 a 5,0**; se aprueba con 3,0. | Reglamentos estudiantiles. |
| **aprobada / reprobada / cancelada / en curso / pendiente** | retirada (para asignaturas), suspendida | Estado de una asignatura. La API guarda `RETIRADA`; en pantalla se muestra «Cancelada». | Reglamentos estudiantiles. |
| **promedio ponderado** | promedio simple, GPA | Promedio de las notas ponderado por créditos. | Reglamentos estudiantiles. |
| **cédula de ciudadanía** | DNI, carné de identidad | El estudiante ingresa con su número de documento. | Registraduría Nacional. |
| **código estudiantil** | matrícula, legajo | Identificador del estudiante en su universidad. | Uso de las IES colombianas. |
| **NIT** | CIF, RUT | Identificación tributaria de la institución. | DIAN. |
| **autorización (para el tratamiento de datos personales)** | consentimiento, permiso | El estudiante autoriza a una sola universidad, por 24 horas y con un alcance. | [Ley 1581 de 2012](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=49981). |
| **clave** | contraseña, password | Clave del estudiante en el portal y clave del administrador. | Uso común en Colombia. |
| **API Key** (clave de API) | token de nodo | Clave secreta de una universidad; se explica como «clave de API». | Término técnico. |
| **token** | ficha | Autorización firmada que el estudiante entrega a una universidad. Se explica la primera vez. | Término técnico. |
| **middleware** | intermediario (solo) | Capa que valida y enruta cada consulta. Se explica la primera vez. | Término técnico. |
| **réplica** / **failover** (conmutación a la réplica) | respaldo espejo | Copia de los historiales que responde si el nodo de origen falla. | Término técnico. |
| **computador / celular / archivo / correo electrónico** | ordenador / móvil / fichero / email | Vocabulario de Colombia. | Diccionario de americanismos (ASALE). |
| **registro calificado / SNIES** | — | Se mencionan con su nombre oficial cuando aplique. | MEN. |

## Formatos (decisión D-47)

- **Números:** coma decimal y punto de miles (`es-CO`): `4,5`; `1.250`. Solo en lo que se muestra; la API sigue enviando `4.5`.
- **Fechas y horas:** `dd/mm/aaaa`, hora de 12 horas con «a. m.» y «p. m.», en la zona `America/Bogota` (UTC−5, sin horario de verano). Ejemplo: `02/12/2026, 3:45 p. m.`.
- **Teléfonos:** con indicativo `+57`.
- **Mayúsculas:** solo la primera palabra y los nombres propios en títulos y botones («Reportes ejecutivos», no «Reportes Ejecutivos»).
- **Comillas:** angulares «…» en textos; las rectas solo dentro de código.
- **Abreviaturas:** «a. m.», «p. m.», «n.º», «p. ej.».
