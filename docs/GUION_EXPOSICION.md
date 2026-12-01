# Guion de la demostración (10 minutos)

Antes de empezar: abre `/exposicion` en **AWS** (plan A) y, en otra pestaña, la versión local (plan B). Elige **Ruta corta**. Pulsa **Espacio** para ejecutar cada paso; el cronómetro arranca solo con el primer paso. Ten abierto este guion y la tecla **N** (notas) a mano.

Antes de salir: `python scripts/ensayo_exposicion.py https://ypybm0azfg.execute-api.us-east-2.amazonaws.com` debe terminar en «TODO BIEN».

## Minuto a minuto

| Min | Paso | Qué decir | Qué señalar en pantalla |
|---|---|---|---|
| 0:00 | **1. Presentación** | «RFHA-IES conecta universidades sin centralizar los datos. Esto corre ahora en AWS.» | La barra superior: AWS, dirección y versión; el diagrama. |
| 0:30 | **2. Preparar universidades** | «Dos universidades piden entrar, el administrador las aprueba y recibe una API Key que se muestra una sola vez. La de origen carga un estudiante.» | Los 5 eventos ✔ y el estado `PENDIENTE_APROBACION` → aprobada. |
| 1:30 | **3. Syllabus** | «Cada universidad conserva su propio catálogo y sus propias reglas.» | Syllabus público con su versión. |
| 2:15 | **4. Consentimiento** | «El estudiante decide a quién autoriza, qué puede ver y por cuánto tiempo.» | El token (enmascarado) y la fecha de vencimiento. |
| 3:00 | **5. Consulta federada** | «La universidad destino ve el historial sin tocar la base del origen.» | `X-Data-Source = Primary` y el evento de la bitácora. |
| 4:00 | **6. Bloqueos** | «Sin permiso válido, nada pasa, y queda registrado.» | Los cinco 403 y los DENIED. |
| 4:45 | **7. Homologación** | «Compara contenidos de syllabus y sugiere equivalencias. La decisión final es humana.» | Cálculo Diferencial: reconocimiento total; Programación: no sugerida. |
| 5:45 | **8. Caída de un nodo** | «Simulamos que el origen se cae. La consulta no falla.» | `X-Data-Source = Replica`, mismos datos, milisegundos. |
| 6:45 | **9. Revocación** | «El estudiante retira el permiso y se bloquea al instante.» | Mismo token: antes 200, ahora 403. |
| 7:30 | **10. Auditoría y resumen** | «Todo quedó registrado. Esto resume lo que acabamos de ver.» | La tabla de resumen y la de propiedades de sistemas distribuidos y TGS. |
| 8:30 | Cierre | Una frase sobre qué aprendimos. | Margen de 1:30 para preguntas. |

**Si voy atrasado:** recorta primero el paso 3 (Syllabus) y el 7 (Homologación) con **S**; después muestra solo el resumen del paso 6. Los pasos 2, 4, 5, 8, 9 y 10 no se recortan.

**Si un profesor pide ver un módulo al azar:** abre su pantalla desde el menú de inicio y pulsa **Cargar ejemplo válido** (la primera vez tarda unos segundos en crear los datos). Después pulsa el botón principal de esa pantalla. Detalle por módulo en `docs/MODULO_EXPOSICION.md`.

**Si sobra tiempo:** cambia a **Ruta completa** y muestra «Casos de error», «Clave incorrecta» y «Alcance limitado».

## Qué hacer si algo falla (plan B)

1. **Un paso sale ✖:** lee «¿Qué pasó?»; pulsa **R**. Si el error es de conexión, repite una vez.
2. **AWS no responde o va lento:** cambia a la pestaña local (`python -m uvicorn src.app.main:app --port 8000` y abre `http://127.0.0.1:8000/exposicion`). Local usa memoria: funciona sin internet.
3. **Datos raros de una corrida anterior:** botón **Reiniciar demo** (crea datos nuevos).
4. **La aprobación falla con 403 o 500:** falta `ADMIN_KEY` en el servidor (en AWS está en la función `rfha-app`; en local, en `.env`).

## Las 10 preguntas más probables

1. **¿Por qué es un sistema distribuido?** Cada universidad es un nodo autónomo con sus datos; la red coopera mediante API y hay réplica; ningún lugar concentra todo.
2. **¿Qué pasa si se cae un nodo?** La consulta pasa a la réplica (paso 8), con los mismos datos y la firma verificada; queda anotado en la bitácora.
3. **¿Cómo se garantiza que el estudiante dio permiso?** Con un token firmado (JWT) emitido solo tras autenticarse, para una sola universidad, con vencimiento de 24 h y alcance limitado.
4. **¿Qué pasa si revoca?** El identificador del token queda en una lista de revocados que se revisa en cada consulta; el efecto es inmediato (paso 9).
5. **¿Los datos son reales?** No. Son sintéticos (nombres, notas y syllabus de demostración); los syllabus están marcados `synthetic`.
6. **¿La homologación es automática?** Es una **sugerencia** por coincidencia de contenidos (80 % temas, 20 % nombre) con reglas de cada universidad; decide una persona. No usa IA.
7. **¿Qué ley respalda esto?** La homologación y los créditos se apoyan en la Ley 30 de 1992 y el Decreto 1330 de 2019 (48 horas por crédito). El tratamiento de datos personales se rige por la Ley 1581 de 2012 (su aplicación detallada no está verificada en este proyecto).
8. **¿Cuánto cuesta?** USD 0: AWS Free Tier (Lambda, API Gateway y DynamoDB bajo demanda).
9. **¿Cómo se detecta que alguien alteró un historial?** Cada historial lleva una firma digital que se recalcula y compara en cada consulta; si no coincide, responde error.
10. **¿Se puede escalar?** Sí: Lambda y DynamoDB escalan solos. Lo que falta (segundo nodo real, replicación asíncrona, índices en lugar de Scan) está en `docs/AUDITORIA_DISTRIBUIDO.md`.
