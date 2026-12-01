"""Pool de asignaturas SINTÉTICAS para generar los planes de estudio de los datos de prueba.

Cada entrada: clave -> (nombre, área, créditos base, temas separados por «;»).
El contenido es de ejemplo y no representa el syllabus oficial de ninguna universidad.
"""

AREAS = {
    "MAT": "Matemáticas", "FIS": "Ciencias básicas", "SIS": "Ingeniería de sistemas", "TEL": "Telemática",
    "ELE": "Electrónica", "IND": "Ingeniería industrial", "ADM": "Ciencias económicas y administrativas",
    "EST": "Estadística", "HUM": "Formación humanística",
}

BIBLIOGRAPHY = {
    "MAT": ["Stewart, J. Cálculo de una variable. Cengage Learning.", "Larson, R. Cálculo. McGraw-Hill.", "Strang, G. Álgebra lineal y sus aplicaciones. Cengage Learning.", "Kreyszig, E. Matemáticas avanzadas para ingeniería. Limusa."],
    "FIS": ["Sears, F.; Zemansky, M. Física universitaria. Pearson.", "Serway, R. Física para ciencias e ingeniería. Cengage Learning.", "Halliday, D.; Resnick, R. Fundamentos de física. Patria.", "Chang, R. Química. McGraw-Hill."],
    "SIS": ["Cormen, T. et al. Introduction to Algorithms. MIT Press.", "Silberschatz, A. et al. Fundamentos de bases de datos. McGraw-Hill.", "Sommerville, I. Ingeniería de software. Pearson.", "Tanenbaum, A.; Van Steen, M. Distributed Systems. Maarten van Steen.", "Russell, S.; Norvig, P. Inteligencia artificial: un enfoque moderno. Pearson."],
    "TEL": ["Kurose, J.; Ross, K. Redes de computadoras: un enfoque descendente. Pearson.", "Stallings, W. Comunicaciones y redes de computadores. Pearson.", "Forouzan, B. Transmisión de datos y redes de comunicaciones. McGraw-Hill.", "Tanenbaum, A. Redes de computadoras. Pearson."],
    "ELE": ["Boylestad, R.; Nashelsky, L. Electrónica: teoría de circuitos. Pearson.", "Oppenheim, A.; Willsky, A. Señales y sistemas. Pearson.", "Ogata, K. Ingeniería de control moderna. Pearson.", "Alexander, C.; Sadiku, M. Fundamentos de circuitos eléctricos. McGraw-Hill."],
    "IND": ["Hillier, F.; Lieberman, G. Introducción a la investigación de operaciones. McGraw-Hill.", "Chase, R. et al. Administración de operaciones. McGraw-Hill.", "Niebel, B.; Freivalds, A. Ingeniería industrial: métodos, estándares y diseño del trabajo. McGraw-Hill.", "Callister, W. Introducción a la ciencia e ingeniería de los materiales. Reverté."],
    "ADM": ["Horngren, C. et al. Contabilidad. Pearson.", "Mankiw, N. G. Principios de economía. Cengage Learning.", "Kotler, P.; Armstrong, G. Fundamentos de marketing. Pearson.", "Brealey, R. et al. Principios de finanzas corporativas. McGraw-Hill.", "Gujarati, D. Econometría. McGraw-Hill."],
    "EST": ["Montgomery, D.; Runger, G. Probabilidad y estadística aplicadas a la ingeniería. Limusa.", "Casella, G.; Berger, R. Statistical Inference. Cengage Learning.", "Hogg, R. et al. Introduction to Mathematical Statistics. Pearson.", "Wickham, H.; Grolemund, G. R for Data Science. O'Reilly."],
    "HUM": ["Cassany, D. La cocina de la escritura. Anagrama.", "Hernández, R. et al. Metodología de la investigación. McGraw-Hill.", "Constitución Política de Colombia de 1991.", "Ley 1581 de 2012: protección de datos personales."],
}

METHODOLOGY = {
    "MAT": "Clases magistrales con resolución guiada de problemas, talleres semanales y uso de software matemático.",
    "FIS": "Clases magistrales, laboratorios experimentales y talleres de resolución de problemas.",
    "SIS": "Clases teórico-prácticas, laboratorios de programación y proyecto aplicado en equipo.",
    "TEL": "Clases teórico-prácticas, laboratorios de redes y proyecto aplicado con equipos reales o simulados.",
    "ELE": "Clases magistrales, prácticas de laboratorio con instrumentación y simulación de circuitos.",
    "IND": "Clases magistrales, estudio de casos, visitas a plantas y proyecto aplicado.",
    "ADM": "Clases magistrales, estudio de casos del contexto colombiano y talleres con información financiera real.",
    "EST": "Clases teórico-prácticas, laboratorios con software estadístico y análisis de bases de datos reales.",
    "HUM": "Seminario-taller con lectura crítica, discusión en clase y producción escrita.",
}

# clave: (nombre, área, créditos, temas)
SUBJECTS = {
    # ---- Matemáticas
    "calc1": ("Cálculo Diferencial", "MAT", 3, "Funciones y modelos; Límites y continuidad; Definición de derivada; Reglas de derivación; Regla de la cadena; Derivación implícita; Razones de cambio y optimización; Teorema del valor medio"),
    "calc2": ("Cálculo Integral", "MAT", 3, "Integral definida; Teorema fundamental del cálculo; Técnicas de integración; Integración por partes; Fracciones parciales; Integrales impropias; Aplicaciones de la integral; Sucesiones y series"),
    "calc3": ("Cálculo Multivariable", "MAT", 3, "Funciones de varias variables; Derivadas parciales; Gradiente y derivada direccional; Extremos con restricciones; Integrales dobles; Integrales triples; Coordenadas polares y cilíndricas; Teoremas de Green y Stokes"),
    "alg": ("Álgebra Lineal", "MAT", 3, "Sistemas de ecuaciones lineales; Matrices y determinantes; Espacios vectoriales; Transformaciones lineales; Valores y vectores propios; Ortogonalidad; Diagonalización; Descomposición en valores singulares"),
    "edo": ("Ecuaciones Diferenciales", "MAT", 3, "Ecuaciones de primer orden; Ecuaciones lineales de orden superior; Transformada de Laplace; Sistemas de ecuaciones diferenciales; Series de potencias; Modelado con ecuaciones diferenciales; Estabilidad de soluciones; Métodos numéricos para ecuaciones diferenciales"),
    "disc": ("Matemáticas Discretas", "MAT", 3, "Lógica proposicional; Teoría de conjuntos; Relaciones y funciones; Inducción matemática; Combinatoria; Teoría de grafos; Árboles; Álgebra booleana"),
    "numer": ("Métodos Numéricos", "MAT", 3, "Errores y aritmética de punto flotante; Raíces de ecuaciones; Interpolación polinomial; Integración numérica; Sistemas lineales iterativos; Ajuste de curvas; Ecuaciones diferenciales numéricas; Análisis de convergencia"),
    "optim": ("Optimización", "MAT", 3, "Modelos de programación lineal; Método simplex; Dualidad; Análisis de sensibilidad; Programación entera; Redes y flujos; Programación no lineal; Heurísticas de búsqueda"),
    "prob": ("Probabilidad", "MAT", 3, "Espacio muestral y eventos; Probabilidad condicional; Teorema de Bayes; Variables aleatorias discretas; Variables aleatorias continuas; Esperanza y varianza; Distribuciones conjuntas; Teorema del límite central"),
    "estinf": ("Estadística Inferencial", "MAT", 3, "Muestreo y distribuciones muestrales; Estimación puntual; Intervalos de confianza; Pruebas de hipótesis; Pruebas t y chi cuadrado; Análisis de varianza; Regresión lineal simple; Correlación"),
    # ---- Ciencias básicas
    "fis1": ("Física Mecánica", "FIS", 4, "Cinemática; Leyes de Newton; Trabajo y energía; Conservación del momento lineal; Rotación y torque; Equilibrio estático; Oscilaciones; Gravitación"),
    "fis2": ("Electromagnetismo", "FIS", 4, "Carga y campo eléctrico; Ley de Gauss; Potencial eléctrico; Capacitancia y dieléctricos; Corriente y resistencia; Campo magnético; Inducción electromagnética; Ecuaciones de Maxwell"),
    "fis3": ("Ondas y Óptica", "FIS", 3, "Movimiento ondulatorio; Ondas sonoras; Ondas electromagnéticas; Reflexión y refracción; Interferencia; Difracción; Polarización; Óptica geométrica"),
    "quim": ("Química General", "FIS", 3, "Estructura atómica; Tabla periódica; Enlace químico; Estequiometría; Estados de la materia; Termoquímica; Equilibrio químico; Ácidos y bases"),
    # ---- Computación
    "prog1": ("Fundamentos de Programación", "SIS", 3, "Algoritmos y pseudocódigo; Variables y tipos de datos; Estructuras de control; Funciones; Arreglos y cadenas; Manejo de archivos; Depuración y pruebas; Introducción a la recursión"),
    "prog2": ("Programación Orientada a Objetos", "SIS", 3, "Clases y objetos; Encapsulamiento; Herencia; Polimorfismo; Interfaces y clases abstractas; Manejo de excepciones; Patrones de diseño básicos; Pruebas unitarias"),
    "ed": ("Estructuras de Datos", "SIS", 3, "Listas enlazadas; Pilas y colas; Árboles binarios; Árboles balanceados; Tablas hash; Grafos; Montículos; Complejidad de operaciones"),
    "algo": ("Análisis de Algoritmos", "SIS", 3, "Notación asintótica; Divide y vencerás; Programación dinámica; Algoritmos voraces; Algoritmos sobre grafos; Ordenamiento y búsqueda; Clases P y NP; Algoritmos aleatorizados"),
    "bd": ("Bases de Datos", "SIS", 3, "Modelo entidad-relación; Modelo relacional; Álgebra relacional; Lenguaje SQL; Normalización; Transacciones; Control de concurrencia; Bases de datos NoSQL"),
    "so": ("Sistemas Operativos", "SIS", 3, "Procesos e hilos; Planificación de CPU; Sincronización; Interbloqueos; Gestión de memoria; Memoria virtual; Sistemas de archivos; Protección y seguridad"),
    "redes": ("Redes de Computadores", "SIS", 3, "Modelo OSI y TCP/IP; Capa de aplicación; Capa de transporte; Direccionamiento IP; Enrutamiento; Capa de enlace; Redes inalámbricas; Seguridad en redes"),
    "sd": ("Sistemas Distribuidos", "SIS", 3, "Arquitecturas distribuidas; Comunicación y middleware; Servicios web y APIs REST; Replicación y consistencia; Tolerancia a fallos; Transparencias de distribución; Relojes y orden de eventos; Computación sin servidor"),
    "is1": ("Ingeniería de Software", "SIS", 3, "Ciclo de vida del software; Levantamiento de requerimientos; Historias de usuario; Modelado UML; Metodologías ágiles; Pruebas de software; Gestión de configuración; Calidad del software"),
    "is2": ("Arquitectura de Software", "SIS", 3, "Estilos arquitectónicos; Atributos de calidad; Patrones de arquitectura; Microservicios; Diseño de APIs; Despliegue continuo; Evaluación de arquitecturas; Documentación arquitectónica"),
    "seg": ("Seguridad Informática", "SIS", 3, "Principios de seguridad; Criptografía simétrica; Criptografía asimétrica; Autenticación y autorización; Seguridad web; Gestión de vulnerabilidades; Seguridad en la nube; Normativa y protección de datos"),
    "web": ("Desarrollo Web", "SIS", 3, "HTML y CSS; Lenguaje JavaScript; Diseño responsivo; Servicios REST; Frameworks de servidor; Accesibilidad web; Autenticación en aplicaciones web; Despliegue de aplicaciones"),
    "ia": ("Inteligencia Artificial", "SIS", 3, "Agentes inteligentes; Búsqueda en espacios de estados; Representación del conocimiento; Lógica y razonamiento; Planificación; Manejo de la incertidumbre; Aprendizaje supervisado; Ética de la inteligencia artificial"),
    "ml": ("Aprendizaje Automático", "SIS", 3, "Regresión y clasificación; Evaluación de modelos; Árboles y ensambles; Máquinas de vectores de soporte; Redes neuronales; Aprendizaje no supervisado; Reducción de dimensionalidad; Despliegue de modelos"),
    "comp": ("Teoría de la Computación", "SIS", 3, "Autómatas finitos; Lenguajes regulares; Gramáticas libres de contexto; Autómatas de pila; Máquinas de Turing; Decidibilidad; Complejidad computacional; Reducciones"),
    "arq": ("Arquitectura de Computadores", "SIS", 3, "Representación de datos; Lógica combinacional; Lógica secuencial; Organización del procesador; Jerarquía de memoria; Segmentación del procesador; Entrada y salida; Procesadores multinúcleo"),
    "tgs": ("Teoría General de Sistemas", "SIS", 2, "Enfoque sistémico; Sistemas abiertos y cerrados; Entropía y sinergia; Retroalimentación; Jerarquía de sistemas; Cibernética; Modelado de sistemas; Pensamiento sistémico en organizaciones"),
    "proyG": ("Proyecto de Grado", "SIS", 4, "Formulación del proyecto; Estado del arte; Diseño de la solución; Implementación; Validación de resultados; Documentación técnica; Sustentación; Evaluación de impacto"),
    # ---- Telemática
    "comdat": ("Comunicación de Datos", "TEL", 3, "Señales analógicas y digitales; Medios de transmisión; Modulación; Multiplexación; Detección y corrección de errores; Capacidad del canal; Codificación de línea; Conmutación de circuitos"),
    "redes2": ("Conmutación y Enrutamiento", "TEL", 3, "Conmutación de capa 2; Redes VLAN; Spanning tree; Enrutamiento dinámico OSPF; Protocolo BGP; Calidad de servicio; Redes definidas por software; Alta disponibilidad"),
    "telecom": ("Telecomunicaciones", "TEL", 3, "Sistemas de radiocomunicación; Antenas y propagación; Telefonía móvil; Fibra óptica; Redes de acceso; Regulación de telecomunicaciones; Espectro radioeléctrico; Redes 5G"),
    "iot": ("Internet de las Cosas", "TEL", 3, "Arquitectura IoT; Sensores y actuadores; Protocolos MQTT y CoAP; Redes de bajo consumo; Plataformas en la nube; Seguridad en IoT; Analítica de datos de sensores; Proyecto integrador IoT"),
    "voz": ("Servicios Convergentes", "TEL", 3, "Voz sobre IP; Protocolo SIP; Códecs y calidad de voz; Video y streaming; Comunicaciones unificadas; Dimensionamiento de tráfico; Seguridad en VoIP; Telefonía en la nube"),
    "cloud": ("Computación en la Nube", "TEL", 3, "Modelos de servicio; Virtualización; Contenedores; Servicios sin servidor; Almacenamiento y bases de datos en la nube; Redes en la nube; Costos y optimización; Infraestructura como código"),
    "proyT": ("Proyecto Telemático", "TEL", 4, "Formulación del proyecto telemático; Diseño de la red; Implementación de servicios; Pruebas de integración; Despliegue; Documentación técnica; Sustentación; Evaluación de impacto"),
    # ---- Electrónica
    "circ1": ("Circuitos Eléctricos I", "ELE", 3, "Leyes de Kirchhoff; Análisis nodal; Análisis de mallas; Teoremas de Thévenin y Norton; Capacitores e inductores; Circuitos de primer orden; Circuitos de segundo orden; Respuesta en régimen permanente"),
    "circ2": ("Circuitos Eléctricos II", "ELE", 3, "Fasores; Potencia en corriente alterna; Sistemas trifásicos; Resonancia; Acoplamiento magnético; Transformadores; Cuadripolos; Respuesta en frecuencia"),
    "elecA": ("Electrónica Análoga", "ELE", 3, "Diodos; Transistor BJT; Transistor MOSFET; Polarización; Amplificadores de pequeña señal; Amplificadores operacionales; Realimentación; Filtros activos"),
    "elecD": ("Electrónica Digital", "ELE", 3, "Sistemas numéricos; Compuertas lógicas; Circuitos combinacionales; Flip-flops; Contadores y registros; Máquinas de estados; Memorias; Lenguajes de descripción de hardware"),
    "sen": ("Señales y Sistemas", "ELE", 3, "Señales continuas y discretas; Sistemas lineales invariantes; Convolución; Series de Fourier; Transformada de Fourier; Transformada de Laplace; Muestreo; Transformada Z"),
    "ctrl": ("Control Automático", "ELE", 3, "Modelado de sistemas dinámicos; Función de transferencia; Respuesta temporal; Estabilidad de Routh; Lugar de las raíces; Controladores PID; Respuesta en frecuencia; Control digital"),
    "micro": ("Microcontroladores", "ELE", 3, "Arquitectura del microcontrolador; Programación en C embebido; Puertos de entrada y salida; Temporizadores; Interrupciones; Comunicación serial; Conversión analógica digital; Sistemas operativos de tiempo real"),
    "dsp": ("Procesamiento Digital de Señales", "ELE", 3, "Muestreo y cuantización; Transformada discreta de Fourier; Transformada rápida de Fourier; Filtros FIR; Filtros IIR; Análisis espectral; Procesamiento de audio; Implementación en procesadores DSP"),
    "comm": ("Sistemas de Comunicaciones", "ELE", 3, "Modulación AM y FM; Modulación digital; Ruido en comunicaciones; Probabilidad de error; Codificación de canal; Espectro ensanchado; Sistemas multiportadora; Enlaces de radio"),
    "potencia": ("Electrónica de Potencia", "ELE", 3, "Semiconductores de potencia; Rectificadores; Convertidores CC-CC; Inversores; Control de motores; Disipación térmica; Fuentes conmutadas; Calidad de la energía"),
    "instr": ("Instrumentación Electrónica", "ELE", 3, "Sensores; Acondicionamiento de señal; Amplificadores de instrumentación; Medición de magnitudes físicas; Adquisición de datos; Calibración e incertidumbre; Ruido y blindaje; Buses industriales"),
    # ---- Industrial
    "ii": ("Introducción a la Ingeniería Industrial", "IND", 2, "Historia de la ingeniería industrial; Sistemas productivos; Productividad; Estudio del trabajo; Cadenas de valor; Perfil profesional; Ética en ingeniería; Innovación industrial"),
    "dib": ("Dibujo Técnico", "IND", 2, "Normas de dibujo; Proyecciones ortogonales; Cortes y secciones; Acotado; Perspectivas isométricas; Dibujo asistido por computador; Planos de conjunto; Tolerancias dimensionales"),
    "proc": ("Procesos de Manufactura", "IND", 3, "Fundición; Conformado de metales; Mecanizado; Soldadura; Procesamiento de plásticos; Metrología; Automatización básica; Manufactura esbelta"),
    "mat": ("Ciencia de Materiales", "IND", 3, "Estructura cristalina; Propiedades mecánicas; Diagramas de fase; Aleaciones ferrosas; Polímeros; Cerámicos; Materiales compuestos; Corrosión"),
    "ergo": ("Ergonomía y Seguridad Industrial", "IND", 3, "Antropometría; Biomecánica; Carga física y mental; Diseño de puestos de trabajo; Factores de riesgo; Normativa de seguridad y salud en el trabajo; Matriz de peligros; Planes de emergencia"),
    "inv": ("Investigación de Operaciones", "IND", 3, "Modelado matemático; Programación lineal; Problemas de transporte y asignación; Modelos de redes; Teoría de colas; Teoría de inventarios; Decisión bajo incertidumbre; Simulación básica"),
    "logi": ("Logística y Cadena de Suministro", "IND", 3, "Diseño de la cadena de suministro; Gestión de inventarios; Almacenamiento; Transporte; Pronósticos de demanda; Abastecimiento; Logística inversa; Indicadores logísticos"),
    "calid": ("Gestión de la Calidad", "IND", 3, "Conceptos de calidad; Norma ISO 9001; Control estadístico de procesos; Gráficos de control; Herramientas de mejora; Seis sigma; Auditoría de calidad; Costos de calidad"),
    "prod": ("Planeación de la Producción", "IND", 3, "Pronósticos; Plan agregado; Plan maestro de producción; Planeación de requerimientos de materiales; Programación de operaciones; Control de piso; Sistema Kanban; Balanceo de líneas"),
    "costos": ("Costos y Presupuestos", "IND", 3, "Clasificación de costos; Costeo por órdenes; Costeo por procesos; Costeo ABC; Punto de equilibrio; Presupuesto maestro; Análisis de variaciones; Toma de decisiones con costos"),
    "sim": ("Simulación de Sistemas", "IND", 3, "Modelado de eventos discretos; Generación de números aleatorios; Análisis de entradas; Software de simulación; Verificación y validación; Análisis de resultados; Optimización con simulación; Modelos industriales"),
    "plantas": ("Diseño de Plantas", "IND", 3, "Localización de plantas; Distribución en planta; Análisis de flujo de materiales; Manejo de materiales; Capacidad instalada; Diseño de almacenes; Evaluación económica de distribuciones; Proyecto de diseño"),
    # ---- Ciencias económicas y administrativas
    "conta1": ("Contabilidad Financiera", "ADM", 3, "Ecuación contable; Registro de transacciones; Ciclo contable; Estados financieros; Inventarios; Propiedad planta y equipo; Pasivos; Patrimonio"),
    "conta2": ("Contabilidad de Costos", "ADM", 3, "Elementos del costo; Costeo por órdenes de producción; Costeo por procesos; Costeo basado en actividades; Costos estándar; Presupuestos; Análisis costo-volumen-utilidad; Informes gerenciales"),
    "tribut": ("Contabilidad Tributaria", "ADM", 3, "Sistema tributario colombiano; Impuesto de renta; Impuesto al valor agregado; Retención en la fuente; Impuesto de industria y comercio; Procedimiento tributario; Declaraciones; Planeación tributaria"),
    "audit": ("Auditoría", "ADM", 3, "Normas de auditoría; Planeación de la auditoría; Evaluación del riesgo; Pruebas de control; Pruebas sustantivas; Papeles de trabajo; Informe del auditor; Revisoría fiscal"),
    "niif": ("Normas Internacionales de Información Financiera", "ADM", 3, "Marco conceptual de las normas internacionales; Presentación de estados financieros; Instrumentos financieros; Ingresos de actividades ordinarias; Arrendamientos; Deterioro de activos; Consolidación; Convergencia en Colombia"),
    "cint": ("Control Interno", "ADM", 3, "Marco COSO; Ambiente de control; Evaluación de riesgos; Actividades de control; Información y comunicación; Monitoreo; Fraude organizacional; Gobierno corporativo"),
    "finan": ("Finanzas Corporativas", "ADM", 3, "Valor del dinero en el tiempo; Valoración de bonos y acciones; Presupuesto de capital; Costo de capital; Estructura de capital; Política de dividendos; Riesgo y rendimiento; Capital de trabajo"),
    "mfin": ("Matemáticas Financieras", "ADM", 3, "Interés simple y compuesto; Tasas equivalentes; Anualidades; Tablas de amortización; Gradientes; Evaluación de proyectos; Valor presente neto; Tasa interna de retorno"),
    "micro_e": ("Microeconomía", "ADM", 3, "Oferta y demanda; Elasticidad; Teoría del consumidor; Teoría de la producción; Costos de producción; Competencia perfecta; Monopolio; Fallas de mercado"),
    "macro": ("Macroeconomía", "ADM", 3, "Contabilidad nacional; Consumo e inversión; Modelo IS-LM; Inflación y desempleo; Política monetaria; Política fiscal; Economía abierta; Crecimiento económico"),
    "econom": ("Econometría", "ADM", 3, "Modelo de regresión lineal; Estimación por mínimos cuadrados; Pruebas de hipótesis; Multicolinealidad; Heterocedasticidad; Autocorrelación; Variables ficticias; Series de tiempo económicas"),
    "polit": ("Política Económica", "ADM", 3, "Objetivos de la política económica; Política fiscal; Política monetaria; Política cambiaria; Política comercial; Instituciones económicas colombianas; Evaluación de políticas; Economía política"),
    "desarr": ("Economía del Desarrollo", "ADM", 3, "Medición del desarrollo; Teorías del crecimiento; Pobreza y desigualdad; Instituciones y desarrollo; Desarrollo regional en Colombia; Comercio y desarrollo; Desarrollo sostenible; Políticas sociales"),
    "publica": ("Finanzas Públicas", "ADM", 3, "Bienes públicos; Presupuesto público; Ingresos tributarios; Gasto público; Deuda pública; Descentralización fiscal; Regla fiscal; Evaluación de proyectos públicos"),
    "comext": ("Comercio Internacional", "ADM", 3, "Teorías del comercio; Ventajas comparativas; Aranceles y barreras; Acuerdos comerciales; Balanza de pagos; Tasa de cambio; Logística de comercio exterior; Inversión extranjera"),
    "admin": ("Fundamentos de Administración", "ADM", 3, "Evolución del pensamiento administrativo; Planeación; Organización; Dirección; Control; Cultura organizacional; Responsabilidad social; Toma de decisiones"),
    "mkt": ("Mercadeo", "ADM", 3, "Concepto de mercadeo; Comportamiento del consumidor; Segmentación; Mezcla de mercadeo; Investigación de mercados; Marca; Canales de distribución; Mercadeo digital"),
    "rrhh": ("Gestión del Talento Humano", "ADM", 3, "Planeación del talento; Reclutamiento y selección; Capacitación; Evaluación del desempeño; Compensación; Clima laboral; Legislación laboral colombiana; Salud ocupacional"),
    "estrat": ("Estrategia Empresarial", "ADM", 3, "Análisis del entorno; Análisis interno; Ventaja competitiva; Estrategias corporativas; Cuadro de mando integral; Implementación estratégica; Innovación; Casos de estrategia"),
    "dcom": ("Derecho Comercial", "ADM", 3, "Persona y comerciante; Sociedades comerciales; Contratos mercantiles; Títulos valores; Contratación estatal; Propiedad intelectual; Régimen de insolvencia; Protección de datos personales"),
    "emp": ("Emprendimiento", "ADM", 2, "Identificación de oportunidades; Modelo de negocio; Validación de mercado; Plan financiero; Fuentes de financiación; Constitución de empresas; Innovación; Presentación a inversionistas"),
    # ---- Estadística
    "estdesc": ("Estadística Descriptiva", "EST", 3, "Tipos de variables; Tablas de frecuencia; Medidas de tendencia central; Medidas de dispersión; Gráficos estadísticos; Correlación; Números índices; Introducción al lenguaje R"),
    "muestreo": ("Teoría del Muestreo", "EST", 3, "Diseño muestral; Muestreo aleatorio simple; Muestreo estratificado; Muestreo por conglomerados; Estimadores; Tamaño de muestra; Errores no muestrales; Diseño de encuestas"),
    "regres": ("Modelos de Regresión", "EST", 3, "Regresión simple; Regresión múltiple; Diagnóstico de supuestos; Selección de variables; Regresión logística; Modelos lineales generalizados; Regularización; Validación de modelos"),
    "series": ("Series de Tiempo", "EST", 3, "Componentes de una serie; Suavizamiento exponencial; Estacionariedad; Modelos ARMA; Modelos ARIMA; Estacionalidad; Pronóstico; Evaluación de pronósticos"),
    "bayes": ("Inferencia Bayesiana", "EST", 3, "Teorema de Bayes; Distribuciones a priori; Función de verosimilitud; Distribuciones a posteriori; Métodos MCMC; Modelos jerárquicos; Comparación de modelos; Aplicaciones en R"),
    "multiv": ("Análisis Multivariado", "EST", 3, "Vectores aleatorios; Distribución normal multivariada; Componentes principales; Análisis factorial; Análisis discriminante; Análisis de conglomerados; Correlación canónica; Escalamiento multidimensional"),
    "expdis": ("Diseño de Experimentos", "EST", 3, "Principios del diseño experimental; Diseño completamente aleatorizado; Diseño en bloques; Cuadros latinos; Diseños factoriales; Comparaciones múltiples; Superficies de respuesta; Análisis con software"),
    "proces": ("Procesos Estocásticos", "EST", 3, "Cadenas de Markov; Proceso de Poisson; Procesos de nacimiento y muerte; Teoría de colas; Martingalas; Movimiento browniano; Simulación de procesos; Aplicaciones"),
    "progest": ("Programación Estadística", "EST", 3, "Entornos de R y Python; Manipulación de datos; Visualización; Simulación de Monte Carlo; Programación funcional; Reportes reproducibles; Control de versiones; Paquetes estadísticos"),
    "noparam": ("Estadística No Paramétrica", "EST", 3, "Pruebas de rangos; Prueba de Wilcoxon; Prueba de Kruskal-Wallis; Pruebas de bondad de ajuste; Métodos de remuestreo; Técnica Bootstrap; Estimación de densidades; Aplicaciones"),
    # ---- Formación humanística
    "ingl1": ("Inglés I", "HUM", 2, "Presente simple y continuo; Vocabulario cotidiano; Comprensión de lectura; Escritura de párrafos; Pronunciación; Conversaciones cortas; Pasado simple; Comprensión auditiva básica"),
    "ingl2": ("Inglés II", "HUM", 2, "Tiempos perfectos; Vocabulario técnico; Lectura de textos académicos; Redacción de correos; Presentaciones orales; Oraciones condicionales; Voz pasiva; Comprensión auditiva"),
    "comun": ("Comunicación Escrita", "HUM", 2, "El párrafo y la oración; Cohesión y coherencia; Argumentación; Resumen y reseña; Citación y normas APA; Informe técnico; Ortografía y puntuación; Escritura académica"),
    "consti": ("Constitución y Democracia", "HUM", 2, "Constitución de 1991; Derechos fundamentales; Mecanismos de participación; Estructura del Estado; Acción de tutela; Ciudadanía; Democracia y paz; Ética pública"),
    "metod": ("Metodología de la Investigación", "HUM", 3, "Problema de investigación; Marco teórico; Hipótesis; Diseño metodológico; Técnicas de recolección; Análisis de datos; Redacción del informe; Ética de la investigación"),
    "ambi": ("Ambiente y Sociedad", "HUM", 2, "Ecosistemas; Problemas ambientales; Desarrollo sostenible; Gestión ambiental; Normativa ambiental; Cambio climático; Huella de carbono; Responsabilidad social"),
    "etica": ("Ética Profesional", "HUM", 2, "Ética y moral; Códigos de ética profesional; Responsabilidad profesional; Dilemas éticos; Propiedad intelectual; Integridad académica; Ética en la tecnología; Estudio de casos"),
}

# Asignaturas que se ofrecen como electivas en los planes de estudio.
ELECTIVES = {"ml", "comp", "ia", "iot", "voz", "cloud", "numer", "sim", "ergo", "inv", "logi", "calid", "proces", "noparam", "polit", "desarr", "publica", "comext", "ambi"}

PREREQUISITES = {
    "calc2": ["calc1"], "calc3": ["calc2"], "edo": ["calc2"], "fis2": ["fis1"], "fis3": ["fis2"],
    "prog2": ["prog1"], "ed": ["prog2"], "algo": ["ed"], "bd": ["ed"], "so": ["ed"], "is2": ["is1"],
    "sd": ["redes"], "redes2": ["redes"], "voz": ["redes2"], "iot": ["redes"], "cloud": ["redes"],
    "circ2": ["circ1"], "elecA": ["circ1"], "ctrl": ["sen"], "dsp": ["sen"], "comm": ["sen"], "micro": ["elecD"],
    "estinf": ["prob"], "regres": ["estinf"], "series": ["estinf"], "econom": ["estinf"], "ml": ["estinf"],
    "conta2": ["conta1"], "niif": ["conta2"], "audit": ["conta2"], "polit": ["macro"], "macro": ["micro_e"],
    "optim": ["alg"], "inv": ["alg"], "proyT": ["is1"], "proyG": ["metod"],
}
