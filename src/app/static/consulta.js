// RFHA-IES · consulta federada del historial (HU-06 y HU-07).
import { $, announce, api, el, errorText, setBusy } from "/static/common.js";

const grade = (value) => (value === null ? "En curso" : value.toLocaleString("es-CO", { minimumFractionDigits: 1 }));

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

function showRecord(body) {
  const d = body.data;
  $("#out-name").textContent = d.full_name;
  $("#out-program").textContent = d.program;
  $("#out-node").textContent = d.node_id;
  $("#out-source").textContent = body.data_source === "Primary"
    ? "Nodo primario de origen (Primary)"
    : "Réplica autorizada de respaldo (Replica)";
  $("#out-gpa").textContent = d.gpa === null ? "—" : d.gpa.toLocaleString("es-CO", { minimumFractionDigits: 2 });
  $("#out-credits").textContent = d.credits_completed;
  const rows = $("#courses-body");
  rows.replaceChildren();
  d.courses.forEach((c) => rows.append(el("tr", {},
    el("td", {}, c.code), el("td", {}, c.name), el("td", {}, c.semester),
    el("td", { class: "num" }, String(c.credits)), el("td", { class: "num" }, grade(c.grade)), el("td", {}, c.status),
  )));
}

const STATE_LABEL = { APROBADA: "Aprobada", EN_CURSO: "En curso", REPROBADA: "Reprobada", RETIRADA: "Retirada", PENDIENTE: "Pendiente" };
const list = (items) => el("ul", {}, ...items.map((item) => el("li", {}, item)));

// Muestra el syllabus completo de una materia (es información pública de la universidad de origen).
async function showSyllabus(originNode, row) {
  const box = $("#syllabus-detail");
  const version = row.syllabus_version_taken || row.syllabus_version_current;
  box.replaceChildren(el("p", { class: "hint" }, "Cargando el syllabus…"));
  box.hidden = false;
  const result = await api("GET", `/api/v1/syllabus/${originNode}/${encodeURIComponent(row.code)}${version ? `?version=${version}` : ""}`);
  if (result.status !== 200) {
    box.replaceChildren(el("p", { class: "error" }, errorText(result, "No hay syllabus publicado para esta materia.")));
    return;
  }
  const s = result.data;
  box.replaceChildren(
    el("h4", {}, `${s.code} · ${s.name} (versión ${s.version})`),
    el("p", {}, s.description),
    el("p", {}, `${s.credits} créditos · ${s.direct_hours} h con acompañamiento y ${s.independent_hours} h de trabajo independiente · semestre ${s.semester} del plan · ${s.kind.toLowerCase()}`),
    el("p", {}, el("strong", {}, "Resultados de aprendizaje")), list(s.learning_outcomes),
    el("p", {}, el("strong", {}, "Contenido")), list(s.units.map((u) => `${u.title} (semanas ${u.weeks}): ${u.topics.join("; ")}`)),
    el("p", {}, el("strong", {}, "Evaluación")), list(s.evaluation.map((e) => `${e.activity}: ${e.weight} %`)),
    el("p", {}, el("strong", {}, "Bibliografía")), list(s.bibliography),
    el("p", { class: "hint" }, s.synthetic ? "Datos sintéticos de prueba." : ""),
  );
  box.focus();
}

function showPlan(plan) {
  const s = plan.summary;
  const c = s.counts;
  $("#plan-summary").textContent = `Plan de ${plan.program}: ${s.plan_courses} materias, ${c.APROBADA} aprobadas, ${c.EN_CURSO} en curso, ${c.REPROBADA} reprobadas y ${c.PENDIENTE} pendientes. ` +
    `Créditos aprobados: ${s.credits_approved} de ${s.credits_total} (${s.progress_percent} %). Semestre actual del plan: ${s.current_plan_semester}.`;
  $("#plan-progress").value = s.progress_percent;
  const rows = $("#plan-body");
  rows.replaceChildren();
  plan.courses.forEach((r) => {
    const button = el("button", { type: "button", class: "btn" }, "Ver syllabus");
    button.addEventListener("click", () => showSyllabus(plan.origin_node_id, r));
    const stateText = r.in_plan ? STATE_LABEL[r.status] : `${STATE_LABEL[r.status]} (fuera del plan vigente)`;
    const row = el("tr", { "data-plan-status": r.status, "data-in-plan": String(r.in_plan) },
      el("td", { class: "num" }, r.plan_semester === null ? "—" : String(r.plan_semester)), el("td", {}, r.code), el("td", {}, r.name),
      el("td", { class: "num" }, String(r.credits)), el("td", { class: "plan-state" }, stateText),
      el("td", { class: "num" }, r.grade === null ? "—" : grade(r.grade)), el("td", {}, r.term || "—"),
      el("td", {}, r.in_plan || r.syllabus_version_taken ? button : "—"));
    rows.append(row);
  });
  $("#syllabus-detail").hidden = true;
  $("#plan").hidden = false;
}

$("#query-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const studentId = $("#student-id").value.trim();
  if (!/^\d{6,15}$/.test(studentId)) {
    showResult(422, "Escribe el código del estudiante (solo dígitos).");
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
  setBusy(button, false, "", "Consultar historial");

  if (result.status === 200) {
    showRecord(result.data);
    $("#plan").hidden = true;
    const plan = await api("GET", `/api/v1/federated/curriculum/${studentId}`, { headers });
    if (plan.status === 200) showPlan(plan.data);
    showResult(200, plan.status === 200
      ? "Consulta autorizada: el estudiante dio su permiso. Abajo están sus materias vistas y las que le faltan."
      : "Consulta autorizada. No se pudo cargar el plan de estudios completo.");
    announce("Consulta autorizada.");
  } else {
    showResult(result.status, errorText(result, "No se pudo consultar."));
    announce("La consulta fue rechazada.");
  }
});
