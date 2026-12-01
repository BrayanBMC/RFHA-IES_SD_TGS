"use strict";
/* Modo Exposición: guía de demostración paso a paso. Todas las llamadas son reales (fetch a la propia API).
   Los textos de cada paso viven en pasos.json; aquí solo está la lógica. */

const BASE = location.origin + location.pathname.replace(/\/exposicion\/?$/, "");
const TOTAL_SEGUNDOS = 600;
const $ = (id) => document.getElementById(id);

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([key, value]) => (key === "class" ? (node.className = value) : node.setAttribute(key, value)));
  children.forEach((child) => node.append(child));
  return node;
}

let PASOS = [];
let S = null; // datos de la corrida actual (universidades, estudiante, token)
let estado = {}; // id -> pendiente | curso | ok | mal | omitido
let memo = {}; // id -> { r, llamadas }
let tiempos = {};
let actual = 0;
let ejecutando = false;
let inicio = null;
let pasoCalls = [];
let todasLasLlamadas = [];
let logsVistos = new Set();
const RUNNERS = {};

// ---------------------------------------------------------------- datos de la corrida

const digitos = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 10)).join("");

function universidad(rol, run, sufijo) {
  const dominio = `demo-${run}-${sufijo}.example.com`;
  return { nit: digitos(9), name: `DEMO-${run} Universidad ${rol}`, domain: dominio, email: `demo@${dominio}`, id: null, key: null };
}

function nuevaCorrida() {
  const run = Math.random().toString(36).slice(2, 7).replace(/[^a-z0-9]/g, "x").padEnd(5, "x");
  S = {
    run, a: universidad("Origen", run, "a"), b: universidad("Destino", run, "b"),
    student: { id: `9${digitos(10)}`, doc: `8${digitos(9)}`, pwd: `Demo-${run}-2026`, name: `Estudiante Demo ${run.toUpperCase()}` },
    token: null, jti: null, revocado: false, failoverMs: null, logs: [],
  };
  logsVistos = new Set();
}

// ---------------------------------------------------------------- llamadas HTTP reales

function maskHeaders(headers) {
  const out = {};
  Object.entries(headers).forEach(([key, value]) => {
    const lower = key.toLowerCase();
    out[key] = lower === "x-node-api-key" || lower === "x-admin-key" ? `${value.slice(0, 6)}••••••` : lower === "x-student-consent-token" ? `${value.slice(0, 16)}…` : value;
  });
  return out;
}

const SECRET_FIELDS = new Set(["password", "api_key", "student_auth_token"]);
const maskJson = (value) => (value == null || typeof value !== "object" ? value : JSON.parse(JSON.stringify(value, (key, v) => (SECRET_FIELDS.has(key) && typeof v === "string" ? `${v.slice(0, 6)}••••••` : v))));

async function api(method, path, { headers = {}, body } = {}) {
  const t0 = performance.now();
  const control = new AbortController();
  const timer = setTimeout(() => control.abort(), 25000);
  let res, text;
  try {
    res = await fetch(BASE + path, {
      method, signal: control.signal, body: body ? JSON.stringify(body) : undefined,
      headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...headers },
    });
    text = await res.text();
  } catch (error) {
    throw new Error(`Sin respuesta de ${method} ${path} (${error.name === "AbortError" ? "tiempo agotado" : error.message})`);
  } finally {
    clearTimeout(timer);
  }
  let data;
  try { data = JSON.parse(text); } catch { data = text; }
  const call = {
    method, path, status: res.status, ms: Math.round(performance.now() - t0), data,
    headers: maskHeaders(headers), body: maskJson(body), shown: maskJson(data), source: res.headers.get("X-Data-Source"),
  };
  pasoCalls.push(call);
  todasLasLlamadas.push(call);
  return call;
}

const claveNodo = (n) => ({ "X-Node-API-Key": n.key });
const conToken = (n, extra = {}) => ({ ...claveNodo(n), "X-Student-Consent-Token": S.token, ...extra });
const corto = (path) => (path.length > 46 ? `${path.slice(0, 44)}…` : path);
const motivo = (call) => (call.data && call.data.detail ? ` «${typeof call.data.detail === "string" ? call.data.detail : "ver detalle"}»` : "");

function chk(call, status, texto = "") {
  return { texto: `${call.method} ${corto(call.path)} → ${call.status}${texto ? ": " + texto : ""}`, ok: call.status === status, ms: call.ms };
}

const fin = (eventos, obtenido, conclusion) => ({ ok: eventos.every((e) => e.ok), eventos, obtenido, conclusion });

// ---------------------------------------------------------------- datos de la demostración (inicio)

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

function estudiante() {
  return {
    student_id: S.student.id, document_number: S.student.doc, full_name: S.student.name, program: "Ingeniería Demo",
    academic_status: "ACTIVO", password: S.student.pwd,
    courses: [
      { code: "DEM-101", name: "Cálculo Diferencial", credits: 3, grade: 4.2, semester: "2025-1", syllabus_version: 1 },
      { code: "DEM-102", name: "Programación de Computadores", credits: 3, grade: 4.6, semester: "2025-1", syllabus_version: 1 },
      { code: "DEM-103", name: "Física Mecánica", credits: 3, grade: 2.5, semester: "2025-2" },
      { code: "DEM-201", name: "Cálculo Integral", credits: 3, grade: null, semester: "2026-1" },
    ],
  };
}

// ---------------------------------------------------------------- datos de la demostración (fin)

const credenciales = () => ({ document_number: S.student.doc, password: S.student.pwd });
const historial = (n, token = S.token, extra = {}) => api("GET", `/api/v1/federated/academic-history/${S.student.id}`, { headers: { ...claveNodo(n), ...(token ? { "X-Student-Consent-Token": token } : {}), ...extra } });

async function emitirToken(alcances = ["historial", "syllabus", "homologacion"]) {
  return api("POST", "/api/v1/student/auth-token", { body: { ...credenciales(), target_node_id: S.b.id, scopes: alcances } });
}

async function asegurarToken() {
  if (S.token && !S.revocado) return;
  const call = await emitirToken();
  S.token = call.data.student_auth_token;
  S.jti = call.data.jti;
  S.revocado = false;
}

async function eventosDeBitacora(maximo = 10) {
  const call = await api("GET", `/api/v1/audit/logs?limit=${maximo}`, { headers: claveNodo(S.b) });
  const logs = (call.data.logs || []).slice().sort((x, y) => x.timestamp.localeCompare(y.timestamp));
  const nuevos = logs.filter((log) => !logsVistos.has(log.log_id));
  logs.forEach((log) => logsVistos.add(log.log_id));
  S.logs = logs;
  return nuevos.map((log) => ({ texto: `Bitácora real: ${log.outcome} · ${log.reason} · fuente ${log.data_source}`, ok: true, ms: null }));
}

// ---------------------------------------------------------------- pasos (lógica de cada botón)

RUNNERS.presentacion = async () => {
  const salud = await api("GET", "/health");
  const nodos = await api("GET", "/api/v1/nodes/active");
  const cantidad = (nodos.data.nodes || []).length;
  return fin(
    [chk(salud, 200, `estado «${salud.data.status}», versión ${salud.data.commit}`), chk(nodos, 200, `${cantidad} universidades activas en la red`)],
    `Sistema en línea (versión ${salud.data.commit}) con ${cantidad} universidades activas`,
    `El sistema responde desde ${location.host} y su versión desplegada es ${salud.data.commit}. La red ya tiene ${cantidad} universidades activas; ahora sumaremos dos más, de demostración.`,
  );
};

RUNNERS.preparar = async () => {
  if (S.a.id) { // repetir este paso crea universidades nuevas (el NIT no puede repetirse); los demás pasos quedan pendientes
    nuevaCorrida();
    Object.keys(estado).filter((id) => id !== "preparar").forEach((id) => delete estado[id]);
    memo = {};
  }
  const eventos = [];
  for (const [rol, n] of [["origen", S.a], ["destino", S.b]]) {
    const registro = await api("POST", "/api/v1/nodes/register", { body: { nit: n.nit, name: n.name, domain: n.domain, contact_email: n.email } });
    n.id = registro.data.node_id;
    eventos.push(chk(registro, 201, `universidad ${rol} en estado ${registro.data.status} (${n.id})`));
    const aprobacion = await api("POST", `/exposicion/api/approve/${n.id}`);
    n.key = aprobacion.data.api_key;
    eventos.push(chk(aprobacion, 200, `aprobada; API Key entregada una sola vez, en la base solo queda su hash`));
  }
  const carga = await api("POST", "/api/v1/node/sync-records", { headers: claveNodo(S.a), body: { records: [estudiante()] } });
  eventos.push(chk(carga, 200, `historial cargado en el nodo de origen y su réplica (${carga.data.created} creado)`));
  return fin(eventos, `2 universidades activas y ${carga.data.created ?? 0} estudiante cargado`,
    `Se creó ${S.a.name} (${S.a.id}) y ${S.b.name} (${S.b.id}). La universidad de origen cargó a ${S.student.name}, que ya existe en su nodo primario y en la réplica.`);
};

RUNNERS.errores_registro = async () => {
  const invalido = await api("POST", "/api/v1/nodes/register", { body: { nit: "abc", name: "x", domain: "no valido", contact_email: "mal" } });
  const repetido = await api("POST", "/api/v1/nodes/register", { body: { nit: S.a.nit, name: `DEMO-${S.run} Repetida`, domain: `demo-${S.run}-dup.example.com`, contact_email: `demo@demo-${S.run}-dup.example.com` } });
  const doble = await api("POST", `/exposicion/api/approve/${S.a.id}`);
  const sinClave = await api("GET", "/api/v1/admin/nodes");
  const sinApiKey = await api("POST", "/api/v1/node/sync-records", { body: { records: [estudiante()] } });
  const apiKeyFalsa = await api("GET", "/api/v1/node/syllabus", { headers: { "X-Node-API-Key": "rfha_clave_falsa_de_demostracion" } });
  const eventos = [
    chk(invalido, 422, "datos con formato inválido"), chk(repetido, 409, "NIT repetido"), chk(doble, 409, "doble aprobación"),
    chk(sinClave, 403, "administración sin clave"), chk(sinApiKey, 403, "carga sin API Key"), chk(apiKeyFalsa, 403, "API Key falsa"),
  ];
  return fin(eventos, `${eventos.filter((e) => e.ok).length} de 6 rechazos correctos (422, 409, 409, 403, 403, 403)`,
    "El sistema rechazó cada caso con el código HTTP que corresponde: datos mal formados, universidad repetida, aprobación doble y accesos sin credencial válida.");
};

RUNNERS.silabos = async () => {
  const { origen: catalogoA, destino: catalogoB } = catalogos();
  const publicaA = await api("POST", "/api/v1/node/syllabus", { headers: claveNodo(S.a), body: { syllabi: catalogoA } });
  const publicaB = await api("POST", "/api/v1/node/syllabus", { headers: claveNodo(S.b), body: { syllabi: catalogoB } });
  const reglas = await api("PUT", "/api/v1/node/homologation-rules", { headers: claveNodo(S.b), body: { min_similarity: 0.6, partial_similarity: 0.35, credit_tolerance: 1, min_grade: 3.0, max_age_years: 10 } });
  const catalogo = await api("GET", "/api/v1/node/syllabus", { headers: claveNodo(S.a) });
  const publico = await api("GET", `/api/v1/syllabus/${S.a.id}/DEM-101`);
  const eventos = [
    chk(publicaA, 200, `origen publicó ${publicaA.data.created} sílabos`), chk(publicaB, 200, `destino publicó ${publicaB.data.created} sílabos`),
    chk(reglas, 200, "destino fijó sus reglas de homologación (60 % total, 35 % parcial)"),
    chk(catalogo, 200, `catálogo propio del origen: ${catalogo.data.count} sílabos`),
    chk(publico, 200, `sílabo público DEM-101, versión ${publico.data.version}`),
  ];
  return fin(eventos, `4 sílabos publicados y sílabo público «${publico.data.name}» versión ${publico.data.version}`,
    "Cada universidad publicó su propio catálogo y la de destino definió sus reglas. El sílabo público se puede leer sin autenticación porque no contiene datos de estudiantes.");
};

RUNNERS.consentimiento = async () => {
  const call = await emitirToken();
  S.token = call.data.student_auth_token;
  S.jti = call.data.jti;
  S.revocado = false;
  return fin([chk(call, 201, `token para ${S.b.id}, vence ${call.data.expires_at}`)],
    `Token JWT emitido para la universidad destino, válido hasta ${call.data.expires_at}`,
    `${S.student.name} se identificó y autorizó solo a ${S.b.name}. El token viaja firmado; si alguien lo modifica, la firma deja de coincidir. Los datos pasan solos al siguiente paso.`);
};

RUNNERS.clave_incorrecta = async () => {
  const mala = await api("POST", "/api/v1/student/auth-token", { body: { document_number: S.student.doc, password: "clave-equivocada", target_node_id: S.b.id } });
  const inexistente = await api("POST", "/api/v1/student/auth-token", { body: { document_number: "10000000001", password: "clave-equivocada", target_node_id: S.b.id } });
  return fin([chk(mala, 401, motivo(mala)), chk(inexistente, 401, motivo(inexistente))],
    "Dos rechazos 401 con mensajes del mismo tipo",
    "El sistema contó el intento antes de revisar la clave y avisó cuántos quedan. Con una cédula inexistente responde igual, para no revelar qué cédulas existen. Al quinto fallo la cédula se bloquea 15 minutos (429).");
};

RUNNERS.consulta = async () => {
  await asegurarToken();
  const call = await historial(S.b);
  const cursos = (call.data.data && call.data.data.courses) || [];
  const eventos = [
    chk(call, 200, `historial de ${call.data.data ? call.data.data.full_name : "—"}: ${cursos.length} materias`),
    { texto: `Encabezado X-Data-Source = ${call.source}`, ok: call.source === "Primary", ms: null },
    ...(await eventosDeBitacora()),
  ];
  return fin(eventos, `HTTP ${call.status}, fuente ${call.source}, promedio ${call.data.data ? call.data.data.gpa : "—"}`,
    `La universidad destino obtuvo el historial sin tocar la base del origen. Respondió el nodo ${call.source === "Primary" ? "primario" : "de réplica"}, con el promedio y los créditos ya calculados y la firma digital verificada.`);
};

RUNNERS.bloqueos = async () => {
  await asegurarToken();
  const sinToken = await historial(S.b, null);
  const falso = await historial(S.b, "eyJhbGciOiJIUzI1NiJ9.token-falso.firma-falsa");
  const otraIes = await historial(S.a, S.token);
  const otroEstudiante = await api("GET", "/api/v1/federated/academic-history/00000000000", { headers: conToken(S.b) });
  const sinApiKey = await api("GET", `/api/v1/federated/academic-history/${S.student.id}`, { headers: { "X-Student-Consent-Token": S.token } });
  const intentos = [[sinToken, "sin token"], [falso, "token falso"], [otraIes, "token de otra universidad"], [otroEstudiante, "token de otro estudiante"], [sinApiKey, "sin API Key"]];
  const eventos = [...intentos.map(([call, nombre]) => chk(call, 403, `${nombre}${motivo(call)}`)), ...(await eventosDeBitacora(15))];
  const bloqueados = intentos.filter(([call]) => call.status === 403).length;
  return fin(eventos, `${bloqueados} de 5 intentos bloqueados con 403`,
    `El middleware bloqueó ${bloqueados} de 5 intentos indebidos antes de leer ningún dato. Los que llegaron con una API Key válida quedaron registrados como DENIED en la bitácora.`);
};

RUNNERS.homologacion = async () => {
  await asegurarToken();
  const silabos = await api("GET", `/api/v1/federated/syllabus/${S.student.id}`, { headers: conToken(S.b) });
  const homologacion = await api("GET", `/api/v1/federated/homologation/${S.student.id}`, { headers: conToken(S.b) });
  const sugerencias = homologacion.data.suggestions || [];
  const calculo = sugerencias.find((s) => s.code === "DEM-101");
  const eventos = [
    chk(silabos, 200, `${(silabos.data.courses || []).length} materias aprobadas con su sílabo y versión`),
    chk(homologacion, 200, `${sugerencias.length} sugerencias frente al catálogo del destino`),
    ...sugerencias.map((s) => ({ texto: `${s.name}: ${s.decision} (${Math.round(s.similarity * 100)} % de coincidencia${s.match ? " con " + s.match.name : ""})`, ok: true, ms: null })),
    { texto: "Cálculo Diferencial debe salir como reconocimiento total", ok: Boolean(calculo) && calculo.decision === "SUGERIDA_TOTAL", ms: null },
    ...(await eventosDeBitacora()),
  ];
  const resumen = homologacion.data.summary || {};
  return fin(eventos, `${resumen.SUGERIDA_TOTAL ?? 0} total, ${resumen.SUGERIDA_PARCIAL ?? 0} parcial, ${resumen.NO_SUGERIDA ?? 0} no sugeridas; ${resumen.credits_suggested_total ?? 0} créditos reconocibles`,
    "La universidad destino comparó los contenidos de cada materia aprobada con su propio catálogo y aplicó sus propias reglas. Es una sugerencia automática; la decisión final la toma una persona.");
};

RUNNERS.alcance = async () => {
  const limitado = await emitirToken(["historial"]);
  const token = limitado.data.student_auth_token;
  const cabecera = { headers: { ...claveNodo(S.b), "X-Student-Consent-Token": token } };
  const silabos = await api("GET", `/api/v1/federated/syllabus/${S.student.id}`, cabecera);
  const homologacion = await api("GET", `/api/v1/federated/homologation/${S.student.id}`, cabecera);
  const eventos = [chk(limitado, 201, "token solo con el alcance «historial»"), chk(silabos, 403, `sílabos${motivo(silabos)}`), chk(homologacion, 403, `homologación${motivo(homologacion)}`)];
  return fin(eventos, "Token con alcance limitado: sílabos y homologación rechazados (403)",
    "El alcance viaja dentro del token firmado. Aunque la universidad tiene API Key y token válido, no puede ver más de lo que el estudiante concedió.");
};

RUNNERS.failover = async () => {
  await asegurarToken();
  const call = await historial(S.b, S.token, { "X-Simulate-Down": "true" });
  S.failoverMs = call.ms;
  const eventos = [
    chk(call, 200, `consulta con el nodo de origen simulado caído, en ${call.ms} ms`),
    { texto: `Encabezado X-Data-Source = ${call.source}`, ok: call.source === "Replica", ms: null },
    ...(await eventosDeBitacora()),
  ];
  return fin(eventos, `HTTP ${call.status}, fuente ${call.source}, ${call.ms} ms`,
    `Con el nodo de origen caído la consulta no falló: respondió la réplica en ${call.ms} ms, con los mismos datos y la misma firma digital. La caída solo se simuló para esa petición.`);
};

RUNNERS.revocacion = async () => {
  await asegurarToken();
  const lista = await api("POST", "/api/v1/student/tokens/list", { body: credenciales() });
  const propio = (lista.data.tokens || []).find((t) => t.jti === S.jti);
  const revoca = await api("POST", `/api/v1/student/tokens/${S.jti}/revoke`, { body: credenciales() });
  S.revocado = true;
  const despues = await historial(S.b);
  const eventos = [
    chk(lista, 200, `el token aparece como ${propio ? propio.status : "—"}`), chk(revoca, 200, "token revocado por el estudiante"),
    chk(despues, 403, `mismo token, nueva consulta${motivo(despues)}`), ...(await eventosDeBitacora()),
  ];
  return fin(eventos, `Antes ${propio ? propio.status : "—"}; tras revocar, la consulta devuelve ${despues.status}`,
    "El permiso se anuló al instante en toda la red: el token seguía siendo válido por firma y fecha, pero su identificador quedó en la lista de revocados y el middleware la revisa en cada consulta.");
};

RUNNERS.auditoria = async () => {
  const call = await api("GET", "/api/v1/audit/logs?limit=50", { headers: claveNodo(S.b) });
  const logs = call.data.logs || [];
  const exitosos = logs.filter((l) => l.outcome === "SUCCESS").length;
  const denegados = logs.filter((l) => l.outcome === "DENIED").length;
  const cobertura = await api("GET", "/exposicion/api/cobertura");
  S.resumenDatos = { logs: logs.length, exitosos, denegados, cobertura: cobertura.data };
  const recientes = logs.slice(0, 6).map((l) => ({ texto: `${l.outcome} · ${l.reason} · fuente ${l.data_source}`, ok: true, ms: null }));
  return fin([chk(call, 200, `${logs.length} eventos visibles para la universidad destino (${exitosos} SUCCESS, ${denegados} DENIED)`), ...recientes],
    `${logs.length} eventos en la bitácora: ${exitosos} exitosos y ${denegados} denegados`,
    "Cada consulta quedó registrada con quién, a quién, cuándo y con qué resultado. Abajo, el resumen automático de esta corrida.");
};

// ---------------------------------------------------------------- interfaz

const visibles = () => PASOS.filter((p) => $("ruta").value === "completa" || p.ruta === "corta");
const pasoActual = () => visibles()[actual];
const mmss = (s) => `${s < 0 ? "-" : ""}${String(Math.floor(Math.abs(s) / 60)).padStart(2, "0")}:${String(Math.abs(s) % 60).padStart(2, "0")}`;
const ICONOS = { pendiente: "○", curso: "…", ok: "✔", mal: "✖", omitido: "⏭" };
const ETIQUETAS = { pendiente: "Pendiente", curso: "En curso", ok: "Correcto", mal: "Con error", omitido: "Omitido" };
const CLASES = { pendiente: "", curso: "curso", ok: "ok", mal: "mal", omitido: "omitido" };

function pintarLista() {
  const lista = $("pasos");
  lista.replaceChildren();
  visibles().forEach((p, i) => {
    const boton = el("button", { type: "button" }, el("span", { class: "estado" }, ICONOS[estado[p.id] || "pendiente"]),
      el("span", {}, `${i + 1}. ${p.titulo}${tiempos[p.id] ? ` · ${(tiempos[p.id] / 1000).toFixed(1)} s` : ""}`));
    if (i === actual) boton.setAttribute("aria-current", "step");
    boton.addEventListener("click", () => irA(i));
    lista.append(el("li", {}, boton));
  });
  const hechos = visibles().filter((p) => estado[p.id] === "ok").length;
  $("progreso").value = visibles().length ? Math.round((hechos / visibles().length) * 100) : 0;
  $("progreso-texto").textContent = `${hechos} de ${visibles().length} pasos correctos`;
}

function pintarPaso() {
  const p = pasoActual();
  if (!p) return;
  $("numero").textContent = `Paso ${actual + 1} de ${visibles().length} · ${p.ruta === "corta" ? "ruta corta" : "solo ruta completa"} · ${p.tiempo} s`;
  $("titulo").textContent = p.titulo;
  ["hacer", "problema", "esperado", "demuestra", "notas", "recorte"].forEach((campo) => ($(campo).textContent = p[campo]));
  $("dentro-fijo").textContent = p.dentro;
  const glosario = $("glosario");
  glosario.replaceChildren(...p.glosario.map((g) => el("div", { class: "glos" }, el("dt", {}, g.termino), el("dd", {}, g.definicion))));
  document.querySelectorAll(".nodo").forEach((nodo) => nodo.classList.toggle("activo", p.componentes.includes(nodo.dataset.nodo)));
  const insignia = $("insignia");
  const e = estado[p.id] || "pendiente";
  insignia.textContent = ETIQUETAS[e];
  insignia.className = `insignia ${CLASES[e]}`;
  $("ejecutar").textContent = e === "pendiente" ? "▶ Ejecutar paso" : "↻ Ejecutar de nuevo";
  pintarResultado(memo[p.id]);
  pintarLista();
}

function pintarResultado(guardado) {
  document.querySelectorAll(".resumen-extra").forEach((n) => n.remove());
  const caja = $("resultado");
  caja.hidden = !guardado;
  const linea = $("linea");
  linea.replaceChildren();
  $("llamadas").replaceChildren();
  if (!guardado) {
    linea.append(el("li", { class: "vacio" }, "Pulsa «Ejecutar paso» para ver los eventos reales."));
    $("llamadas").append(el("p", { class: "vacio" }, "Aquí aparecerán las llamadas HTTP reales de cada paso."));
    return;
  }
  const { r, llamadas } = guardado;
  caja.className = `bloque resultado ${r.ok ? "ok" : "mal"}`;
  $("res-esperado").textContent = pasoActual().esperado;
  $("res-obtenido").textContent = `${r.ok ? "✔" : "✖"} ${r.obtenido}`;
  $("res-conclusion").textContent = r.conclusion;
  if (pasoActual().id === "auditoria") caja.append(tablaResumen());
  r.eventos.forEach((evento) => linea.append(el("li", {}, el("span", { class: evento.ok ? "ok" : "mal" }, evento.ok ? "✔" : "✖"), el("span", {}, evento.texto), el("span", { class: "ms" }, evento.ms != null ? `${evento.ms} ms` : ""))));
  llamadas.forEach((call) => {
    const clase = `s${String(call.status)[0]}`;
    const detalle = el("details", {}, el("summary", { class: clase }, `${call.method} ${call.path} → ${call.status} · ${call.ms} ms${call.source ? " · " + call.source : ""}`),
      el("pre", {}, JSON.stringify({ headers: call.headers, body: call.body, respuesta: call.shown }, null, 2)));
    $("llamadas").append(detalle);
  });
}

function tablaResumen() {
  const d = S.resumenDatos || {};
  const por = (cond) => todasLasLlamadas.filter(cond).length;
  const filas = [
    ["Llamadas HTTP reales realizadas", todasLasLlamadas.length],
    ["Respuestas 2xx / 4xx / 5xx", `${por((c) => c.status < 300)} / ${por((c) => c.status >= 400 && c.status < 500)} / ${por((c) => c.status >= 500)}`],
    ["Consultas bloqueadas (403)", por((c) => c.status === 403)],
    ["Universidades de la demostración", `${S.a.id} (origen) y ${S.b.id} (destino)`],
    ["Tiempo de la conmutación a réplica", S.failoverMs != null ? `${S.failoverMs} ms` : "no ejecutada"],
    ["Eventos de bitácora (SUCCESS / DENIED)", d.logs != null ? `${d.exitosos} / ${d.denegados}` : "—"],
    ["Pasos correctos", `${visibles().filter((p) => estado[p.id] === "ok").length} de ${visibles().length}`],
    ["Cobertura de la API", d.cobertura ? `${d.cobertura.total - Object.keys(d.cobertura.excluded).length} de ${d.cobertura.total} funcionalidades demostradas; ${Object.keys(d.cobertura.excluded).length} excluidas con motivo (requieren la clave del administrador)` : "—"],
  ];
  const tabla = el("table", { class: "tabla-resumen" }, el("tbody", {}, ...filas.map(([k, v]) => el("tr", {}, el("th", {}, k), el("td", {}, String(v))))));
  const propiedades = [
    ["Transparencia de ubicación (SD)", "consulta", "Salida (TGS)"],
    ["Tolerancia a fallos y replicación (SD)", "failover", "Redundancia"],
    ["Autonomía de los nodos (SD)", "preparar", "Límites y entorno"],
    ["Seguridad y consentimiento (SD)", "bloqueos", "Control"],
    ["Revocación inmediata (SD)", "revocacion", "Retroalimentación"],
    ["Trazabilidad (SD)", "auditoria", "Información y memoria"],
  ];
  const tabla2 = el("table", { class: "tabla-resumen" }, el("thead", {}, el("tr", {}, el("th", {}, "Propiedad demostrada"), el("th", {}, "¿Visto?"), el("th", {}, "Concepto de TGS"))),
    el("tbody", {}, ...propiedades.map(([nombre, id, tgs]) => el("tr", {}, el("td", {}, nombre), el("td", {}, estado[id] === "ok" ? "✔" : "—"), el("td", {}, tgs)))));
  const contenedor = el("div", { class: "resumen-extra" }, tabla, tabla2);
  return contenedor;
}

function pintarBarra(salud) {
  const aws = location.host.includes("amazonaws.com");
  const chip = $("entorno");
  chip.textContent = `${aws ? "AWS" : "Local"} · ${location.host} · versión ${salud}`;
  chip.className = `chip ${aws ? "ok" : "alerta"}`;
}

function pintarReloj() {
  if (inicio === null) return;
  const transcurrido = Math.floor((Date.now() - inicio) / 1000);
  $("cronometro").textContent = mmss(TOTAL_SEGUNDOS - transcurrido);
  const completados = visibles().filter((p) => estado[p.id] === "ok" || estado[p.id] === "mal");
  const previsto = completados.reduce((suma, p) => suma + p.tiempo, 0);
  const diferencia = transcurrido - previsto;
  const chip = $("ritmo");
  chip.textContent = diferencia > 15 ? `Atrasado ${mmss(diferencia)}` : diferencia < -15 ? `Adelantado ${mmss(-diferencia)}` : "Al ritmo previsto";
  chip.className = `chip ${diferencia > 15 ? "alerta" : "ok"}`;
}

function irA(i) {
  actual = Math.max(0, Math.min(i, visibles().length - 1));
  pintarPaso();
}

// ---------------------------------------------------------------- ejecución

async function correr(p) {
  const t0 = performance.now();
  pasoCalls = [];
  estado[p.id] = "curso";
  let r;
  try {
    r = await RUNNERS[p.id]();
  } catch (error) {
    r = { ok: false, obtenido: error.message, conclusion: "La llamada no obtuvo respuesta. Pulsa «Repetir» o revisa la conexión.", eventos: [{ texto: error.message, ok: false, ms: null }] };
  }
  estado[p.id] = r.ok ? "ok" : "mal";
  tiempos[p.id] = Math.round(performance.now() - t0);
  memo[p.id] = { r, llamadas: pasoCalls };
}

async function asegurarDependencias(p) {
  for (const id of p.requiere) {
    if (estado[id] === "ok") continue;
    const dependencia = PASOS.find((x) => x.id === id);
    await asegurarDependencias(dependencia);
    await correr(dependencia);
  }
}

async function ejecutar(i = actual) {
  if (ejecutando) return;
  const p = visibles()[i];
  ejecutando = true;
  $("ejecutar").disabled = true;
  if (inicio === null) inicio = Date.now();
  try {
    await asegurarDependencias(p);
    irA(i);
    $("insignia").textContent = ETIQUETAS.curso;
    await correr(p);
  } finally {
    ejecutando = false;
    $("ejecutar").disabled = false;
    irA(i);
    pintarReloj();
  }
}

async function ensayarTodo() {
  if (ejecutando) return;
  const t0 = performance.now();
  for (let i = 0; i < visibles().length; i++) await ejecutar(i);
  const ok = visibles().filter((p) => estado[p.id] === "ok").length;
  $("ritmo").textContent = `Ensayo: ${ok} de ${visibles().length} correctos en ${((performance.now() - t0) / 1000).toFixed(1)} s`;
  $("ritmo").className = `chip ${ok === visibles().length ? "ok" : "mal"}`;
}

function reiniciar() {
  nuevaCorrida();
  estado = {}; memo = {}; tiempos = {}; todasLasLlamadas = [];
  inicio = null;
  $("cronometro").textContent = mmss(TOTAL_SEGUNDOS);
  $("ritmo").textContent = "Sin iniciar";
  $("ritmo").className = "chip";
  irA(0);
}

function saltar() {
  const p = pasoActual();
  if (!estado[p.id] || estado[p.id] === "pendiente") estado[p.id] = "omitido";
  irA(actual + 1);
}

function alternarMas() {
  $("mas").open = !$("mas").open;
}

function alternarNotas() {
  $("notas-caja").hidden = !$("notas-caja").hidden;
}

function teclado(evento) {
  if (evento.target.tagName === "SELECT" || evento.ctrlKey || evento.metaKey || evento.altKey) return;
  const tecla = evento.key.toLowerCase();
  if (evento.target.tagName === "BUTTON" && (tecla === " " || tecla === "enter")) evento.target.blur(); // evita que el botón enfocado también reciba el clic
  const hecho = ["ok", "mal", "omitido"].includes(estado[pasoActual().id]);
  if (tecla === " " || tecla === "arrowright") {
    evento.preventDefault();
    if (hecho) irA(actual + 1); else ejecutar();
  } else if (tecla === "arrowleft") irA(actual - 1);
  else if (tecla === "r") ejecutar();
  else if (tecla === "s") saltar();
  else if (tecla === "n") alternarNotas();
  else if (tecla === "d") alternarMas();
}

async function iniciar() {
  const respuesta = await fetch("/exposicion/static/pasos.json");
  PASOS = await respuesta.json();
  nuevaCorrida();
  $("cronometro").textContent = mmss(TOTAL_SEGUNDOS);
  $("ejecutar").addEventListener("click", () => ejecutar());
  $("anterior").addEventListener("click", () => irA(actual - 1));
  $("siguiente").addEventListener("click", () => irA(actual + 1));
  $("repetir").addEventListener("click", () => ejecutar());
  $("saltar").addEventListener("click", saltar);
  $("ensayar").addEventListener("click", ensayarTodo);
  $("reiniciar").addEventListener("click", reiniciar);
  $("ver-notas").addEventListener("click", alternarNotas);
  $("ruta").addEventListener("change", () => irA(0));
  document.addEventListener("keydown", teclado);
  setInterval(pintarReloj, 1000);
  irA(0);
  try { // calentamiento: evita el arranque lento de Lambda en el primer paso
    const salud = await fetch(`${BASE}/health`);
    pintarBarra((await salud.json()).commit);
  } catch {
    $("entorno").textContent = "Sin conexión con la API";
    $("entorno").className = "chip mal";
  }
}

iniciar();
