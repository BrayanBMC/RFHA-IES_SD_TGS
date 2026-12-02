"use strict";
/* Datos de ejemplo válidos, compartidos por el Modo Exposición y por los botones «Cargar ejemplo válido» de cada módulo.
   Los planes de estudio salen de catalogo_ejemplo.js (que se carga antes): dos programas completos de los datos de prueba,
   con 8 semestres, 5 asignaturas por semestre, créditos, prerrequisitos y syllabus. Todo es sintético. */

const PERIODO_ACTUAL = { anio: 2026, semestre: 2 }; // periodo académico en curso
const digitos = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 10)).join("");
const azar = (lista) => lista[Math.floor(Math.random() * lista.length)];
const entreNumeros = (minimo, maximo) => minimo + Math.floor(Math.random() * (maximo - minimo + 1));
const notaAzar = (minimo, maximo) => Math.round((minimo + Math.random() * (maximo - minimo)) * 10) / 10;

function universidad(rol, run, sufijo) {
  const dominio = `demo-${run}-${sufijo}.example.com`;
  const nombre = CATALOGO_EJEMPLO[rol === "Origen" ? "origen" : "destino"].universidad;
  return { nit: digitos(9), name: `DEMO-${run} ${nombre} (ejemplo)`, domain: dominio, email: `demo@${dominio}`, id: null, key: null };
}

function nuevaEscena() {
  const run = Math.random().toString(36).slice(2, 7).replace(/[^a-z0-9]/g, "x").padEnd(5, "x");
  return {
    run, a: universidad("Origen", run, "a"), b: universidad("Destino", run, "b"),
    student: { id: `9${digitos(10)}`, doc: `8${digitos(9)}`, pwd: `Demo-${run}-2026`, name: `Estudiante Demo ${run.toUpperCase()}` },
  };
}

function catalogos() {
  return { origen: CATALOGO_EJEMPLO.origen.syllabi, destino: CATALOGO_EJEMPLO.destino.syllabi };
}

const reglasDestino = () => CATALOGO_EJEMPLO.destino.reglas;
const programaOrigen = () => CATALOGO_EJEMPLO.origen.programa;

// Plan vigente: la última versión de cada asignatura, ordenada por semestre y código.
function planVigente(catalogo) {
  const porCodigo = new Map();
  catalogo.forEach((s) => { if (!porCodigo.has(s.code) || s.version > porCodigo.get(s.code).version) porCodigo.set(s.code, s); });
  return [...porCodigo.values()].sort((a, b) => a.semester - b.semester || a.code.localeCompare(b.code));
}

// La versión del syllabus que regía el año en que se cursó la asignatura.
function versionDelAnio(catalogo, codigo, anio) {
  const versiones = catalogo.filter((s) => s.code === codigo);
  return versiones.find((s) => s.valid_from <= anio && (s.valid_until === null || anio <= s.valid_until))
    || versiones.reduce((a, b) => (b.version > a.version ? b : a));
}

// Periodo académico (p. ej. «2025-2») del semestre «semestre» de un estudiante que cursa hoy el semestre «nivel».
function periodoDe(semestre, nivel) {
  const indice = PERIODO_ACTUAL.anio * 2 + (PERIODO_ACTUAL.semestre - 1) - (nivel - semestre);
  return { anio: Math.floor(indice / 2), texto: `${Math.floor(indice / 2)}-${(indice % 2) + 1}` };
}

/* Construye el historial de un estudiante que hoy cursa el semestre «nivel» (o está graduado si nivel > semestres del plan).
   «suerte(item, semestre)» decide para cada asignatura vista: "aprobada", "reprobada" (y la repite el semestre siguiente) o
   "cancelada"; «nota(item, intento)» da la nota (intento 0 = la vez que la reprobó, 1 = primera vez, 2 = al repetirla). Las asignaturas de semestres posteriores quedan sin cursar (pendientes). */
function construirHistorial(nivel, suerte, nota, catalogo = catalogos().origen) {
  const plan = planVigente(catalogo);
  const maximo = Math.max(...plan.map((s) => s.semester));
  const graduado = nivel > maximo;
  const actual = graduado ? maximo + 1 : nivel; // un graduado terminó en el periodo anterior al actual
  const asignatura = (item, semestre, calificacion, extra = {}) => {
    const periodo = periodoDe(semestre, actual);
    const version = versionDelAnio(catalogo, item.code, periodo.anio);
    return { code: item.code, name: version.name, credits: version.credits, grade: calificacion, semester: periodo.texto, syllabus_version: version.version, ...extra };
  };
  const cursos = [];
  plan.filter((item) => item.semester <= Math.min(nivel, maximo)).forEach((item) => {
    if (!graduado && item.semester === nivel) { cursos.push(asignatura(item, item.semester, null)); return; } // la cursa en este periodo
    const resultado = graduado ? "aprobada" : suerte(item, item.semester);
    if (resultado === "reprobada" && item.semester + 1 <= actual) {
      cursos.push(asignatura(item, item.semester, nota(item, 0)));
      const repite = item.semester + 1;
      cursos.push(asignatura(item, repite, !graduado && repite === nivel ? null : nota(item, 2)));
    } else if (resultado === "cancelada") {
      cursos.push(asignatura(item, item.semester, null, { withdrawn: true }));
    } else {
      cursos.push(asignatura(item, item.semester, nota(item, 1)));
    }
  });
  return { cursos, graduado };
}

// Estudiante fijo del Modo Exposición: cursa el 5.º semestre, con una asignatura reprobada y repetida y otra cancelada.
function estudianteDemo(estudiante) {
  const plan = planVigente(catalogos().origen);
  const reprobada = plan.find((s) => s.semester === 2).code;
  const cancelada = plan.find((s) => s.semester === 3).code;
  const suerte = (item) => (item.code === reprobada ? "reprobada" : item.code === cancelada ? "cancelada" : "aprobada");
  const nota = (item, intento) => (intento === 0 ? 2.4 : intento === 2 ? 3.6 : 3.6 + ((item.code.charCodeAt(item.code.length - 1) + item.semester) % 13) / 10);
  return {
    student_id: estudiante.id, document_number: estudiante.doc, full_name: estudiante.name, program: programaOrigen(),
    academic_status: "ACTIVO", password: estudiante.pwd, courses: construirHistorial(5, suerte, nota).cursos,
  };
}

// Semestre más alto del plan de estudios en el que el estudiante tiene alguna asignatura.
function semestreAlcanzado(registro) {
  const semestreDe = Object.fromEntries(planVigente(catalogos().origen).map((s) => [s.code, s.semester]));
  return Math.max(0, ...registro.courses.map((asignatura) => semestreDe[asignatura.code] || 0));
}

const NOMBRES = ["Camila", "Andrés", "Valentina", "Santiago", "Laura", "Mateo", "Sofía", "Daniel", "Juliana", "Sebastián", "Isabella", "Nicolás", "Paula", "Felipe", "María José", "Juan David", "Luisa Fernanda", "Carlos Andrés"];
const APELLIDOS = ["Gómez", "Rodríguez", "Martínez", "López", "García", "Ramírez", "Torres", "Vargas", "Castro", "Rojas", "Moreno", "Herrera", "Suárez", "Ortiz", "Pinzón", "Cárdenas", "Bermúdez", "Quintero"];

/* Estudiantes nuevos con datos al azar y avance distinto: desde primer semestre hasta graduados. Cada uno trae las
   asignaturas que ya vio (aprobadas, reprobadas y repetidas, canceladas) y las que cursa; las demás quedan pendientes. */
function estudiantesAleatorios(cantidad, catalogo = catalogos().origen) {
  const maximo = Math.max(...catalogo.map((s) => s.semester));
  const usados = new Set();
  const niveles = Array.from({ length: cantidad }, (_, i) => (i % (maximo + 1)) + 1).sort(() => Math.random() - 0.5);
  return niveles.map((nivel) => {
    const perfil = azar([[3.0, 3.8], [3.4, 4.4], [3.9, 4.9]]);
    const suerte = () => { const s = Math.random(); return s < 0.08 ? "reprobada" : s < 0.12 ? "cancelada" : "aprobada"; };
    const nota = (_, intento) => (intento === 0 ? notaAzar(1.5, 2.9) : intento === 2 ? notaAzar(3.0, 4.3) : notaAzar(perfil[0], perfil[1]));
    const { cursos, graduado } = construirHistorial(nivel, suerte, nota, catalogo);
    let documento, codigo;
    do { documento = `8${digitos(9)}`; } while (usados.has(documento));
    do { codigo = `9${digitos(10)}`; } while (usados.has(codigo));
    usados.add(documento);
    usados.add(codigo);
    return {
      student_id: codigo, document_number: documento, full_name: `${azar(NOMBRES)} ${azar(APELLIDOS)} ${azar(APELLIDOS)}`,
      program: catalogo[0].program, academic_status: graduado ? "GRADUADO" : "ACTIVO",
      password: `Demo-${documento.slice(-4)}-${entreNumeros(10, 99)}`, courses: cursos,
    };
  });
}
