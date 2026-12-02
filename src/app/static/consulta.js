// RFHA-IES · consulta federada del historial académico completo (HU-06, HU-07, HU-08 y HU-14).
import { $, announce, api, el, errorText, formatNumber, setBusy } from "/static/common.js";

const STATE_LABEL = { APROBADA: "Aprobada", EN_CURSO: "En curso", REPROBADA: "Reprobada", RETIRADA: "Cancelada", PENDIENTE: "Pendiente" };
const STUDENT_STATUS = { ACTIVO: "Activo", GRADUADO: "Graduado", RETIRADO: "Retirado del programa" };
const DECISION_LABEL = { SUGERIDA_TOTAL: "Reconocimiento total", SUGERIDA_PARCIAL: "Reconocimiento parcial", NO_SUGERIDA: "No sugerida", SIN_SYLLABUS: "Sin syllabus" };
const grade = (value) => (value === null || value === undefined ? "—" : formatNumber(value, 1));
const courseState = (course) => (course.withdrawn ? "Cancelada" : STATE_LABEL[course.status] || course.status);
const list = (items) => el("ul", {}, ...items.map((item) => el("li", {}, item)));
const cell = (text, props = {}) => el("td", props, text);

function table(caption, headers, rows, className = "") {
  return el("div", { class: "table-wrap" }, el("table", className ? { class: className } : {},
    el("caption", { class: "sr-only" }, caption),
    el("thead", {}, el("tr", {}, ...headers.map(([text, cls]) => el("th", { scope: "col", ...(cls ? { class: cls } : {}) }, text)))),
    el("tbody", {}, ...rows)));
}

function showResult(status, message) {
  const chip = $("#status-chip");
  chip.textContent = status === 0 ? "Sin conexión" : `HTTP ${status}`;
  chip.dataset.kind = status === 200 ? "ok" : "bad";
  $("#result-message").textContent = message;
  $("#record").hidden = status !== 200;
  $("#result").hidden = false;
  $("#r-title").setAttribute("tabindex", "-1");
  $("#r-title").focus();
}

// Promedio ponderado por créditos de las asignaturas con nota (aprobadas y reprobadas; las canceladas no cuentan).
function weightedAverage(courses) {
  const graded = courses.filter((c) => c.grade !== null && c.grade !== undefined);
  const credits = graded.reduce((sum, c) => sum + c.credits, 0);
  return credits ? graded.reduce((sum, c) => sum + c.grade * c.credits, 0) / credits : null;
}

// Historial académico agrupado por periodo (2024-1, 2024-2, …), con el promedio y los créditos de cada periodo.
function showPeriods(courses) {
  const byTerm = new Map();
  [...courses].sort((a, b) => a.semester.localeCompare(b.semester) || a.code.localeCompare(b.code))
    .forEach((c) => { if (!byTerm.has(c.semester)) byTerm.set(c.semester, []); byTerm.get(c.semester).push(c); });
  const blocks = [...byTerm.entries()].map(([term, items]) => {
    const average = weightedAverage(items);
    const approved = items.filter((c) => c.status === "APROBADA").reduce((sum, c) => sum + c.credits, 0);
    const attempted = items.reduce((sum, c) => sum + c.credits, 0);
    const title = `Periodo ${term} · ${items.length} asignaturas · ${approved} de ${attempted} créditos aprobados · promedio del periodo ${average === null ? "— (en curso)" : formatNumber(average, 2)}`;
    const rows = items.map((c) => el("tr", { "data-plan-status": c.withdrawn ? "RETIRADA" : c.status },
      cell(c.code, { class: "nowrap" }), cell(c.name), cell(String(c.credits), { class: "num" }), cell(grade(c.grade), { class: "num" }),
      cell(courseState(c), { class: "plan-state" }), cell(c.syllabus_version ? `v${c.syllabus_version}` : "—")));
    return el("section", { class: "term-block" }, el("h4", {}, title),
      table(`Asignaturas del periodo ${term}`, [["Código"], ["Asignatura"], ["Créditos", "num"], ["Nota", "num"], ["Estado"], ["Syllabus"]], rows, "period-table"));
  });
  $("#periods").replaceChildren(...blocks);
  $("#out-terms").textContent = String(byTerm.size);
}

function showRecord(body) {
  const d = body.data;
  $("#out-name").textContent = d.full_name;
  $("#out-code").textContent = d.student_id;
  $("#out-program").textContent = d.program;
  $("#out-status").textContent = STUDENT_STATUS[d.academic_status] || d.academic_status;
  $("#out-node").textContent = d.node_id;
  $("#out-origin-name").textContent = "";
  $("#out-source").textContent = body.data_source === "Primary"
    ? "Nodo primario de la universidad de origen (Primary)"
    : "Réplica autorizada de respaldo (Replica)";
  $("#out-gpa").textContent = d.gpa === null ? "—" : `${formatNumber(d.gpa, 2)} sobre 5,0`;
  $("#out-credits").textContent = String(d.credits_completed);
  showPeriods(d.courses);
}

// Muestra el syllabus completo de una asignatura (es información pública de la universidad de origen).
async function showSyllabus(originNode, row) {
  const box = $("#syllabus-detail");
  const version = row.syllabus_version_taken || row.syllabus_version_current;
  box.replaceChildren(el("p", { class: "hint" }, "Cargando el syllabus…"));
  box.hidden = false;
  const result = await api("GET", `/api/v1/syllabus/${originNode}/${encodeURIComponent(row.code)}${version ? `?version=${version}` : ""}`);
  if (result.status !== 200) {
    box.replaceChildren(el("p", { class: "error" }, errorText(result, "No hay syllabus publicado para esta asignatura.")));
    return;
  }
  const s = result.data;
  box.replaceChildren(
    el("h4", {}, `${s.code} · ${s.name} (versión ${s.version})`),
    el("p", {}, s.description),
    el("p", {}, `${s.credits} créditos · ${s.direct_hours} h de trabajo con acompañamiento docente y ${s.independent_hours} h de trabajo independiente · semestre ${s.semester} del plan · modalidad ${s.modality.toLowerCase()}`),
    el("p", {}, `Prerrequisitos: ${s.prerequisites.length ? s.prerequisites.join(", ") : "ninguno"}.`),
    el("p", {}, el("strong", {}, "Resultados de aprendizaje")), list(s.learning_outcomes),
    el("p", {}, el("strong", {}, "Contenido")), list(s.units.map((u) => `${u.title} (semanas ${u.weeks}): ${u.topics.join("; ")}`)),
    el("p", {}, el("strong", {}, "Evaluación")), list(s.evaluation.map((e) => `${e.activity}: ${e.weight} %`)),
    el("p", {}, el("strong", {}, "Bibliografía")), list(s.bibliography),
    el("p", { class: "hint" }, s.synthetic ? "Datos sintéticos de prueba." : ""),
  );
  box.focus();
}

function planRow(plan, r) {
  const button = el("button", { type: "button", class: "btn" }, "Ver syllabus");
  button.addEventListener("click", () => showSyllabus(plan.origin_node_id, r));
  const state = r.in_plan ? STATE_LABEL[r.status] : `${STATE_LABEL[r.status]} (fuera del plan vigente)`;
  return el("tr", { "data-plan-status": r.status, "data-in-plan": String(r.in_plan) },
    cell(r.code, { class: "nowrap" }), cell(r.name), cell(String(r.credits), { class: "num" }), cell(state, { class: "plan-state" }),
    cell(grade(r.grade), { class: "num" }), cell(r.term || "—", { class: "nowrap" }), cell(r.attempts > 1 ? String(r.attempts) : r.attempts === 1 ? "1" : "—", { class: "num" }),
    cell(r.prerequisites.length ? r.prerequisites.join(", ") : "—"), el("td", { class: "nowrap" }, r.in_plan || r.syllabus_version_taken ? button : "—"));
}

function showPlan(plan) {
  const s = plan.summary;
  const c = s.counts;
  $("#out-faculty").textContent = plan.faculty || "—";
  $("#out-origin-name").textContent = plan.origin_node_name || "";
  $("#out-progress").textContent = `${formatNumber(s.progress_percent, 1)} % (${s.credits_approved} de ${s.credits_total} créditos del plan)`;
  $("#out-level").textContent = plan.academic_status === "GRADUADO"
    ? `Terminó los ${s.plan_semesters} semestres del plan`
    : `${s.current_plan_semester} de ${s.plan_semesters}`;
  $("#out-counts").textContent = `${c.APROBADA} aprobadas, ${c.EN_CURSO} en curso, ${c.REPROBADA} reprobadas, ${c.RETIRADA} canceladas y ${c.PENDIENTE} pendientes (de ${s.plan_courses} del plan)`;
  $("#plan-progress").value = s.progress_percent;
  $("#plan-summary").textContent = `Plan de estudios de ${plan.program}: ${s.plan_courses} asignaturas en ${s.plan_semesters} semestres. Le faltan ${c.PENDIENTE} asignaturas por cursar.`;

  const bySemester = new Map();
  plan.courses.forEach((r) => { const key = r.plan_semester ?? "fuera"; if (!bySemester.has(key)) bySemester.set(key, []); bySemester.get(key).push(r); });
  const headers = [["Código"], ["Asignatura"], ["Créditos", "num"], ["Estado"], ["Nota", "num"], ["Periodo"], ["Intentos", "num"], ["Prerrequisitos"], ["Syllabus"]];
  const blocks = [...bySemester.entries()].map(([semester, rows]) => {
    const credits = rows.reduce((sum, r) => sum + r.credits, 0);
    const pending = rows.filter((r) => r.status === "PENDIENTE").length;
    const title = semester === "fuera"
      ? "Asignaturas cursadas que ya no están en el plan vigente"
      : `Semestre ${semester} · ${rows.length} asignaturas · ${credits} créditos${pending ? ` · ${pending} pendientes` : ""}`;
    return el("section", { class: "term-block" }, el("h4", {}, title),
      table(`Plan de estudios, ${title}`, headers, rows.map((r) => planRow(plan, r)), "plan-table"));
  });
  $("#plan-semesters").replaceChildren(...blocks);
  $("#syllabus-detail").hidden = true;
  $("#plan").hidden = false;
}

function showHomologation(result) {
  const summary = $("#hom-summary");
  if (result.status !== 200) {
    summary.textContent = result.status === 403
      ? `No disponible: ${errorText(result, "el estudiante no autorizó la sugerencia de homologación.")} Para verla, el estudiante debe marcar «sugerencia de homologación» al autorizar.`
      : errorText(result, "No se pudo calcular la homologación.");
    $("#hom-table").replaceChildren();
    return;
  }
  const h = result.data;
  const s = h.summary;
  const r = h.rules;
  summary.textContent = `Frente al catálogo de su universidad: ${s.SUGERIDA_TOTAL} con reconocimiento total, ${s.SUGERIDA_PARCIAL} parcial, ${s.NO_SUGERIDA} no sugeridas y ${s.SIN_SYLLABUS} sin syllabus. ` +
    `Créditos que se podrían reconocer: ${s.credits_suggested_total}. Reglas de su universidad: coincidencia mínima ${Math.round(r.min_similarity * 100)} %, nota mínima ${formatNumber(r.min_grade, 1)}, ` +
    `diferencia de créditos hasta ${r.credit_tolerance} y antigüedad máxima de ${r.max_age_years} años. ${h.notice}`;
  const rows = h.suggestions.map((x) => el("tr", { "data-decision": x.decision },
    cell(`${x.code} · ${x.name}`), cell(grade(x.grade), { class: "num" }), cell(x.semester, { class: "nowrap" }),
    cell(x.match ? `${x.match.code} · ${x.match.name} (${x.match.credits} créditos)` : "—"),
    cell(`${Math.round(x.similarity * 100)} %`, { class: "num" }), cell(DECISION_LABEL[x.decision] || x.decision, { class: "plan-state" }),
    el("td", {}, list(x.reasons))));
  $("#hom-table").replaceChildren(table("Sugerencia de homologación por asignatura",
    [["Asignatura aprobada"], ["Nota", "num"], ["Periodo"], ["Equivalente en su universidad"], ["Coincidencia", "num"], ["Decisión"], ["Razones"]], rows, "hom-grid"));
}

$("#query-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const studentId = $("#student-id").value.trim();
  if (!/^\d{6,15}$/.test(studentId)) {
    showResult(422, "Escriba el código estudiantil (solo dígitos).");
    return;
  }
  const headers = { "X-Node-API-Key": $("#api-key").value.trim() };
  const token = $("#token").value.trim();
  if (token) headers["X-Student-Consent-Token"] = token;
  if ($("#simulate-down") && $("#simulate-down").checked) {
    headers["X-Simulate-Down"] = "true";
  }

  const button = $("#btn-query");
  setBusy(button, true, "Consultando…", "Consultar historial");
  const result = await api("GET", `/api/v1/federated/academic-history/${studentId}`, { headers });

  if (result.status === 200) {
    showRecord(result.data);
    $("#plan").hidden = true;
    const [plan, homologation] = await Promise.all([
      api("GET", `/api/v1/federated/curriculum/${studentId}`, { headers }),
      api("GET", `/api/v1/federated/homologation/${studentId}`, { headers }),
    ]);
    if (plan.status === 200) showPlan(plan.data);
    showHomologation(homologation);
    setBusy(button, false, "", "Consultar historial");
    showResult(200, plan.status === 200
      ? "Consulta autorizada: el estudiante dio su autorización. Abajo están sus datos, su historial por periodo, el plan de estudios completo y la homologación sugerida."
      : "Consulta autorizada. No se pudo cargar el plan de estudios completo.");
    announce("Consulta autorizada.");
  } else {
    setBusy(button, false, "", "Consultar historial");
    showResult(result.status, errorText(result, "No se pudo consultar."));
    announce("La consulta fue rechazada.");
  }
});
