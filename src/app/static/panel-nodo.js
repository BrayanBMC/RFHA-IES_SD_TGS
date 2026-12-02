// RFHA-IES · panel del nodo: carga de historiales (HU-03).
import { $, announce, api, el, errorText, setBusy, setMessage } from "/static/common.js";

// ---- Generador de datos de ejemplo aleatorios (nuevo en cada ejecución) ----
const FIRST_NAMES = ["Brayan","Laura","Sebastián","Valentina","Andrés","Camila","Diego","Mariana","Felipe","Daniela","Julián","Sofía","Miguel","Isabella","Carlos","Natalia","Samuel","Paula","Esteban","Sara"];
const LAST_NAMES = ["Acosta","Ríos","Gómez","Herrera","Martínez","López","Torres","Ramírez","García","Vargas","Moreno","Jiménez","Castro","Rojas","Peña","Suárez","Mendoza","Salazar","Ortiz","Silva"];
const PROGRAMS = ["Ingeniería en Telemática","Ingeniería de Sistemas y Computación","Ingeniería Electrónica","Ingeniería de Software","Ciencias de la Computación","Ingeniería en Redes","Matemáticas Aplicadas","Física Computacional"];
const COURSES = [
  { code:"165-301", name:"Sistemas Distribuidos", credits:3 },
  { code:"165-302", name:"Teoría General de Sistemas", credits:2 },
  { code:"165-330", name:"Seguridad Informática", credits:3 },
  { code:"2015167", name:"Cálculo Integral", credits:4 },
  { code:"2015168", name:"Álgebra Lineal", credits:3 },
  { code:"165-401", name:"Redes de Computadoras", credits:3 },
  { code:"165-402", name:"Bases de Datos Distribuidas", credits:3 },
  { code:"165-403", name:"Computación en la Nube", credits:2 },
  { code:"165-404", name:"Inteligencia Artificial", credits:3 },
  { code:"165-405", name:"Programación Funcional", credits:2 },
];
const STATUSES = ["ACTIVO","ACTIVO","ACTIVO","GRADUADO","RETIRADO"];
const SEMESTERS = ["2024-1","2024-2","2025-1","2025-2","2026-1","2026-2"];

function _rnd(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
function _rndInt(min, max) { return Math.floor(Math.random() * (max - min + 1)) + min; }
function _rndFloat(min, max) { return Math.round((Math.random() * (max - min) + min) * 10) / 10; }
function _rndId(len) { return Array.from({length: len}, () => _rndInt(0,9)).join(""); }

function generateExample() {
  const count = _rndInt(2, 4);
  const usedIds = new Set();
  const records = [];
  for (let i = 0; i < count; i++) {
    let sid;
    do { sid = _rndId(_rndInt(10, 11)); } while (usedIds.has(sid));
    usedIds.add(sid);
    const doc = _rndId(10);
    const firstName = _rnd(FIRST_NAMES);
    const lastName1 = _rnd(LAST_NAMES);
    const lastName2 = _rnd(LAST_NAMES);
    const numCourses = _rndInt(2, 4);
    const shuffled = [...COURSES].sort(() => Math.random() - 0.5).slice(0, numCourses);
    const courses = shuffled.map((c, idx) => ({
      code: c.code,
      name: c.name,
      credits: c.credits,
      grade: idx === numCourses - 1 ? null : _rndFloat(1.5, 5.0),
      semester: _rnd(SEMESTERS),
    }));
    records.push({
      student_id: sid,
      document_number: doc,
      full_name: `${firstName} ${lastName1} ${lastName2}`,
      program: _rnd(PROGRAMS),
      academic_status: _rnd(STATUSES),
      password: `Demo-${doc.slice(-4)}-${_rndInt(10,99)}`,
      courses,
    });
  }
  return { records };
}

$("#btn-example").addEventListener("click", () => {
  $("#records-json").value = JSON.stringify(generateExample(), null, 2);
  setMessage("#sync-error", "");
  announce("Ejemplo de demostración generado.");
});

$("#sync-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage("#sync-error", "");
  $("#sync-result").hidden = true;

  const apiKey = $("#api-key").value.trim();
  if (!apiKey) {
    setMessage("#sync-error", "Escriba la API Key del nodo.");
    $("#api-key").focus();
    return;
  }
  let payload;
  try {
    payload = JSON.parse($("#records-json").value);
  } catch {
    setMessage("#sync-error", "El JSON no es válido. Revise comas y comillas, o pulse «Cargar ejemplo válido».");
    $("#records-json").focus();
    return;
  }

  const button = $("#btn-sync");
  setBusy(button, true, "Sincronizando…", "Sincronizar historiales");
  const result = await api("POST", "/api/v1/node/sync-records", { headers: { "X-Node-API-Key": apiKey }, body: payload });
  setBusy(button, false, "", "Sincronizar historiales");

  if (result.status === 200) {
    $("#out-node").textContent = result.data.node_id;
    $("#out-received").textContent = result.data.received;
    $("#out-created").textContent = result.data.created;
    $("#out-updated").textContent = result.data.updated;
    $("#sync-result").hidden = false;
    $("#sync-result-title").setAttribute("tabindex", "-1");
    $("#sync-result-title").focus();
    announce(`Sincronización terminada: ${result.data.created} nuevos y ${result.data.updated} actualizados.`);
  } else {
    const message = result.status === 403 ? "API Key incorrecta o nodo no activo." : errorText(result, "No se pudo sincronizar.");
    setMessage("#sync-error", message);
    announce("La sincronización falló.");
  }
});

// ---- Estudiantes aleatorios a partir del catálogo de syllabus de la universidad (un clic, siempre nuevos) ----

// Agrupa el catálogo por programa y, dentro de cada uno, por código de asignatura (con todas sus versiones).
function groupByProgram(syllabi) {
  const programs = new Map();
  syllabi.forEach((item) => {
    if (!programs.has(item.program)) programs.set(item.program, new Map());
    const byCode = programs.get(item.program);
    if (!byCode.has(item.code)) byCode.set(item.code, []);
    byCode.get(item.code).push(item);
  });
  return programs;
}

// La versión del syllabus que regía el año en que se cursó la asignatura.
function versionForYear(versions, year) {
  const inForce = versions.find((v) => v.valid_from <= year && (v.valid_until === null || year <= v.valid_until));
  return inForce || versions.reduce((a, b) => (b.version > a.version ? b : a));
}

function randomStudent(programName, byCode, usedCodes) {
  const entries = [...byCode.values()].map((versions) => versions.reduce((a, b) => (b.version > a.version ? b : a)));
  const maxSemester = Math.max(...entries.map((e) => e.semester));
  const done = _rndInt(1, maxSemester);
  const status = done === maxSemester && Math.random() < 0.7 ? "GRADUADO" : Math.random() < 0.1 ? "RETIRADO" : "ACTIVO";
  const lastSemester = status === "ACTIVO" && done < maxSemester ? done + 1 : done; // el siguiente semestre queda en curso
  const startYear = _rndInt(2019, 2026 - Math.floor((lastSemester - 1) / 2)); // ningún periodo posterior a 2026

  const courses = [];
  entries.filter((e) => e.semester <= lastSemester).forEach((entry) => {
    const index = entry.semester - 1;
    const year = startYear + Math.floor(index / 2);
    const syllabus = versionForYear(byCode.get(entry.code), year);
    const course = {
      code: entry.code, name: syllabus.name, credits: syllabus.credits, grade: null,
      semester: `${year}-${1 + (index % 2)}`, syllabus_version: syllabus.version,
    };
    if (entry.semester <= done) {
      const roll = Math.random();
      if (roll < 0.08) course.grade = _rndFloat(2.0, 2.9); // reprobada
      else if (roll < 0.12) course.withdrawn = true; // retirada
      else course.grade = _rndFloat(3.0, 4.9);
    }
    courses.push(course);
  });

  let studentId;
  do { studentId = `${startYear}${_rndId(7)}`; } while (usedCodes.has(studentId));
  usedCodes.add(studentId);
  const document = `10${_rndId(8)}`;
  return {
    student_id: studentId, document_number: document,
    full_name: `${_rnd(FIRST_NAMES)} ${_rnd(LAST_NAMES)} ${_rnd(LAST_NAMES)}`,
    program: programName, academic_status: status,
    password: `Demo-${document.slice(-4)}-${_rndInt(10, 99)}`, courses,
    _done: Math.min(done, maxSemester),
  };
}

function showRandomResult(students, syncData) {
  const rows = $("#random-rows");
  rows.replaceChildren();
  students.forEach((s) => rows.append(el("tr", {},
    el("td", {}, s.full_name), el("td", {}, s.program), el("td", {}, `${s._done} (${s.academic_status})`),
    el("td", { class: "num" }, String(s.courses.length)), el("td", {}, el("code", {}, s.document_number)),
    el("td", {}, el("code", {}, s.password)), el("td", {}, el("code", {}, s.student_id)),
  )));
  $("#random-summary").textContent = `Se crearon ${syncData.created} estudiantes nuevos en ${syncData.node_id} con asignaturas y notas al azar.`;
  $("#random-result").hidden = false;
  $("#random-result-title").setAttribute("tabindex", "-1");
  $("#random-result-title").focus();
}

$("#btn-random").addEventListener("click", async () => {
  setMessage("#sync-error", "");
  $("#random-result").hidden = true;
  const apiKey = $("#api-key").value.trim();
  if (!apiKey) {
    setMessage("#sync-error", "Escriba la API Key del nodo.");
    $("#api-key").focus();
    return;
  }
  const count = Math.min(10, Math.max(1, Number.parseInt($("#random-count").value, 10) || 1));
  const button = $("#btn-random");
  const label = "Generar y sincronizar estudiantes aleatorios";
  setBusy(button, true, "Generando…", label);

  const catalog = await api("GET", "/api/v1/node/syllabus", { headers: { "X-Node-API-Key": apiKey } });
  if (catalog.status !== 200 || !catalog.data.syllabi?.length) {
    setBusy(button, false, "", label);
    setMessage("#sync-error", catalog.status === 403 ? "API Key incorrecta o nodo no activo."
      : catalog.status === 200 ? "Su universidad aún no tiene syllabus publicados: cárguelos primero (scripts/seed_syllabus.py)."
      : errorText(catalog, "No se pudo leer el catálogo de syllabus."));
    return;
  }

  const programs = [...groupByProgram(catalog.data.syllabi)];
  const used = new Set();
  const students = Array.from({ length: count }, () => {
    const [name, byCode] = _rnd(programs);
    return randomStudent(name, byCode, used);
  });
  const records = students.map(({ _done, ...record }) => record);
  $("#records-json").value = JSON.stringify({ records }, null, 2);

  const result = await api("POST", "/api/v1/node/sync-records", { headers: { "X-Node-API-Key": apiKey }, body: { records } });
  setBusy(button, false, "", label);
  if (result.status === 200) {
    showRandomResult(students, result.data);
    announce(`${result.data.created} estudiantes aleatorios creados.`);
  } else {
    setMessage("#sync-error", errorText(result, "No se pudieron crear los estudiantes."));
    announce("La creación falló.");
  }
});
