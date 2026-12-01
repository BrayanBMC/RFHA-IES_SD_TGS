"use strict";
/* Datos de ejemplo válidos, compartidos por el Modo Exposición y por los botones «Cargar ejemplo válido» de cada módulo.
   Todo es sintético (datos de prueba): universidades «DEMO-…», estudiantes en distintos semestres y syllabus de un plan de estudios. */

const digitos = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 10)).join("");
const azar = (lista) => lista[Math.floor(Math.random() * lista.length)];
const entreNumeros = (minimo, maximo) => minimo + Math.floor(Math.random() * (maximo - minimo + 1));
const notaAzar = (minimo, maximo) => Math.round((minimo + Math.random() * (maximo - minimo)) * 10) / 10;

function universidad(rol, run, sufijo) {
  const dominio = `demo-${run}-${sufijo}.example.com`;
  return { nit: digitos(9), name: `DEMO-${run} Universidad ${rol}`, domain: dominio, email: `demo@${dominio}`, id: null, key: null };
}

function nuevaEscena() {
  const run = Math.random().toString(36).slice(2, 7).replace(/[^a-z0-9]/g, "x").padEnd(5, "x");
  return {
    run, a: universidad("Origen", run, "a"), b: universidad("Destino", run, "b"),
    student: { id: `9${digitos(10)}`, doc: `8${digitos(9)}`, pwd: `Demo-${run}-2026`, name: `Estudiante Demo ${run.toUpperCase()}` },
  };
}

const TEMAS = {
  calculo: ["Límites y continuidad", "Definición de derivada", "Reglas de derivación", "Regla de la cadena", "Integral definida"],
  programacion: ["Variables y tipos de datos", "Estructuras condicionales", "Ciclos y recursividad", "Funciones y modularidad", "Arreglos y listas"],
  algebra: ["Matrices y determinantes", "Sistemas de ecuaciones lineales", "Espacios vectoriales", "Valores propios", "Transformaciones lineales"],
  fisica: ["Cinemática de la partícula", "Leyes de Newton", "Trabajo y energía", "Cantidad de movimiento", "Movimiento rotacional"],
  integral: ["Técnicas de integración", "Integrales impropias", "Áreas entre curvas", "Volúmenes de revolución", "Series numéricas"],
  estructuras: ["Pilas y colas", "Listas enlazadas", "Árboles binarios", "Tablas hash", "Grafos y recorridos"],
  bd: ["Modelo entidad-relación", "Modelo relacional", "Lenguaje SQL", "Normalización", "Control de concurrencia"],
  redes: ["Modelo de capas", "Protocolo IP", "Enrutamiento", "Protocolos de transporte", "Seguridad en redes"],
  ecuaciones: ["Ecuaciones de primer orden", "Ecuaciones lineales de segundo orden", "Transformada de Laplace", "Sistemas de ecuaciones diferenciales", "Series de potencias"],
  distribuidos: ["Transparencia de ubicación", "Replicación de datos", "Tolerancia a fallos", "Consistencia y teorema CAP", "Comunicación entre nodos"],
  software: ["Requisitos de software", "Diseño arquitectónico", "Pruebas automáticas", "Control de versiones", "Gestión de proyectos"],
  estadistica: ["Variables aleatorias", "Distribución normal", "Estimación de parámetros", "Pruebas de hipótesis", "Regresión lineal"],
};

// Plan de estudios de la universidad de origen: [semestre del plan, código, nombre, tema]. Tres materias por semestre.
const PLAN_ORIGEN = [
  [1, "DEM-101", "Cálculo Diferencial", "calculo"], [1, "DEM-102", "Programación de Computadores", "programacion"], [1, "DEM-103", "Física Mecánica", "fisica"],
  [2, "DEM-201", "Cálculo Integral", "integral"], [2, "DEM-202", "Estructuras de Datos", "estructuras"], [2, "DEM-203", "Álgebra Lineal", "algebra"],
  [3, "DEM-301", "Bases de Datos", "bd"], [3, "DEM-302", "Redes de Computadores", "redes"], [3, "DEM-303", "Ecuaciones Diferenciales", "ecuaciones"],
  [4, "DEM-401", "Sistemas Distribuidos", "distribuidos"], [4, "DEM-402", "Ingeniería de Software", "software"], [4, "DEM-403", "Probabilidad y Estadística", "estadistica"],
];

// Catálogo de la universidad de destino: comparte contenidos con algunas materias del origen (para la homologación).
const PLAN_DESTINO = [
  [1, "MAT-110", "Cálculo Diferencial", "calculo"], [1, "MAT-120", "Álgebra Lineal", "algebra"],
  [2, "MAT-130", "Cálculo Integral", "integral"], [2, "MAT-140", "Probabilidad y Estadística", "estadistica"],
];

function syllabus(code, name, program, semester, temas) {
  return {
    code, name, faculty: "Facultad de Ingeniería", program, semester, kind: "OBLIGATORIA", credits: 3,
    direct_hours: 48, independent_hours: 96, prerequisites: [], corequisites: [],
    description: `Curso de ${name} de la demostración (datos sintéticos de prueba).`,
    learning_outcomes: [`Aplicar los conceptos de ${name.toLowerCase()}`],
    units: [{ title: "Unidad 1", weeks: "1-8", topics: temas.slice(0, 3) }, { title: "Unidad 2", weeks: "9-16", topics: temas.slice(3) }],
    methodology: "Clases magistrales y talleres.",
    evaluation: [{ activity: "Parcial 1", weight: 30 }, { activity: "Parcial 2", weight: 30 }, { activity: "Examen final", weight: 40 }],
    bibliography: ["Bibliografía de la demostración."], language: "es", modality: "PRESENCIAL",
    version: 1, valid_from: 2020, valid_until: null, synthetic: true,
  };
}

function catalogos() {
  const armar = (plan, programa) => plan.map(([semestre, codigo, nombre, tema]) => syllabus(codigo, nombre, programa, semestre, TEMAS[tema]));
  return { origen: armar(PLAN_ORIGEN, "Ingeniería Demo"), destino: armar(PLAN_DESTINO, "Ingeniería Matemática Demo") };
}

function estudianteDemo(estudiante) {
  return {
    student_id: estudiante.id, document_number: estudiante.doc, full_name: estudiante.name, program: "Ingeniería Demo",
    academic_status: "ACTIVO", password: estudiante.pwd,
    courses: [
      { code: "DEM-101", name: "Cálculo Diferencial", credits: 3, grade: 4.2, semester: "2025-1", syllabus_version: 1 },
      { code: "DEM-102", name: "Programación de Computadores", credits: 3, grade: 4.6, semester: "2025-1", syllabus_version: 1 },
      { code: "DEM-103", name: "Física Mecánica", credits: 3, grade: 2.5, semester: "2025-2" },
      { code: "DEM-201", name: "Cálculo Integral", credits: 3, grade: null, semester: "2026-1" },
    ],
  };
}

// Semestre más alto del plan de estudios en el que el estudiante tiene alguna materia.
function semestreAlcanzado(registro) {
  const semestreDe = Object.fromEntries(PLAN_ORIGEN.map(([semestre, codigo]) => [codigo, semestre]));
  return Math.max(0, ...registro.courses.map((materia) => semestreDe[materia.code] || 0));
}

const NOMBRES = ["Camila", "Andrés", "Valentina", "Santiago", "Laura", "Mateo", "Sofía", "Daniel", "Juliana", "Sebastián", "Isabella", "Nicolás", "Paula", "Felipe"];
const APELLIDOS = ["Gómez", "Rodríguez", "Martínez", "López", "García", "Ramírez", "Torres", "Vargas", "Castro", "Rojas", "Moreno", "Herrera", "Suárez", "Ortiz"];

/* Estudiantes nuevos con datos al azar y avance distinto: unos en primer semestre, otros a mitad de carrera y alguno graduado.
   Cada uno trae las materias que ya vio (aprobadas, reprobadas y repetidas, retiradas), las que cursa y deja sin cursar las demás,
   que aparecen como pendientes en su plan de estudios. */
function estudiantesAleatorios(cantidad, catalogo = catalogos().origen) {
  const maximo = Math.max(...catalogo.map((s) => s.semester));
  const usados = new Set();
  const niveles = Array.from({ length: cantidad }, (_, i) => (i % (maximo + 1)) + 1).sort(() => Math.random() - 0.5);
  return niveles.map((nivel) => {
    const graduado = nivel > maximo;
    const inicio = 2026 - Math.floor((nivel - 1) / 2);
    const periodo = (semestre) => `${inicio + Math.floor((semestre - 1) / 2)}-${((semestre - 1) % 2) + 1}`;
    const materia = (item, semestre, nota, extra = {}) => ({
      code: item.code, name: item.name, credits: item.credits, grade: nota, semester: periodo(semestre), syllabus_version: item.version, ...extra,
    });
    const materias = [];
    for (let semestre = 1; semestre <= Math.min(nivel, maximo); semestre++) {
      catalogo.filter((s) => s.semester === semestre).forEach((item) => {
        if (semestre === nivel) { materias.push(materia(item, semestre, null)); return; } // cursa este semestre
        const suerte = Math.random();
        const puedeRepetir = semestre + 1 < nivel || (semestre + 1 === nivel && !graduado);
        if (suerte < 0.1 && puedeRepetir) {
          materias.push(materia(item, semestre, notaAzar(1.5, 2.9))); // la reprobó y la repite el semestre siguiente
          materias.push(materia(item, semestre + 1, semestre + 1 === nivel ? null : notaAzar(3.0, 4.5)));
        } else if (suerte < 0.16) {
          materias.push(materia(item, semestre, null, { withdrawn: true })); // la retiró
        } else {
          materias.push(materia(item, semestre, notaAzar(3.0, 4.9)));
        }
      });
    }
    let documento, codigo;
    do { documento = `8${digitos(9)}`; } while (usados.has(documento));
    do { codigo = `9${digitos(10)}`; } while (usados.has(codigo));
    usados.add(documento);
    usados.add(codigo);
    return {
      student_id: codigo, document_number: documento, full_name: `${azar(NOMBRES)} ${azar(APELLIDOS)} ${azar(APELLIDOS)}`,
      program: catalogo[0].program, academic_status: graduado ? "GRADUADO" : "ACTIVO",
      password: `Demo-${documento.slice(-4)}-${entreNumeros(10, 99)}`, courses: materias,
    };
  });
}
