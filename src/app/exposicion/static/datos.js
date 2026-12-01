"use strict";
/* Datos de ejemplo válidos, compartidos por el Modo Exposición y por los botones «Cargar ejemplo válido» de cada módulo.
   Todo es sintético (datos de prueba): universidades «DEMO-…», un estudiante y sílabos de dos materias. */

const digitos = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 10)).join("");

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
};

function silabo(code, name, program, semester, temas) {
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
  return {
    origen: [silabo("DEM-101", "Cálculo Diferencial", "Ingeniería Demo", 1, TEMAS.calculo), silabo("DEM-102", "Programación de Computadores", "Ingeniería Demo", 1, TEMAS.programacion)],
    destino: [silabo("MAT-110", "Cálculo Diferencial", "Ingeniería Matemática Demo", 1, TEMAS.calculo), silabo("MAT-120", "Álgebra Lineal", "Ingeniería Matemática Demo", 2, TEMAS.algebra)],
  };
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
