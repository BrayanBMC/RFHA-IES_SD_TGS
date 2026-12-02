// RFHA-IES · sugerencia de homologación por syllabus (HU-14).
import { $, announce, api, el, errorText, formatNumber, setBusy } from "/static/common.js";

const LABEL = {
  SUGERIDA_TOTAL: "Reconocimiento total",
  SUGERIDA_PARCIAL: "Reconocimiento parcial",
  NO_SUGERIDA: "No sugerida",
  SIN_SYLLABUS: "Sin syllabus",
};

function show(status, message) {
  const chip = $("#status-chip");
  chip.textContent = status === 0 ? "Sin conexión" : `HTTP ${status}`;
  chip.dataset.kind = status === 200 ? "ok" : "bad";
  $("#result-message").textContent = message;
  $("#report").hidden = status !== 200;
  $("#result").hidden = false;
  $("#r-title").setAttribute("tabindex", "-1");
  $("#r-title").focus();
}

function render(data) {
  $("#out-name").textContent = data.student_name;
  $("#out-total").textContent = data.summary.SUGERIDA_TOTAL;
  $("#out-partial").textContent = data.summary.SUGERIDA_PARCIAL;
  $("#out-none").textContent = data.summary.NO_SUGERIDA + data.summary.SIN_SYLLABUS;
  $("#out-credits").textContent = data.summary.credits_suggested_total;
  $("#notice").textContent = data.notice;
  const rows = $("#rows");
  rows.replaceChildren();
  data.suggestions.forEach((s) => rows.append(el("tr", {},
    el("td", {}, `${s.name} (${s.code}, ${s.credits} créditos)`),
    el("td", { class: "num" }, s.grade === null ? "—" : formatNumber(s.grade, 1)),
    el("td", {}, s.match ? `${s.match.name} (${s.match.code})` : "—"),
    el("td", { class: "num" }, `${Math.round(s.similarity * 100)} %`),
    el("td", {}, LABEL[s.decision] || s.decision),
    el("td", {}, s.reasons.join(" ")),
  )));
}

$("#hom-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const studentId = $("#student-id").value.trim();
  if (!/^\d{6,15}$/.test(studentId)) {
    show(422, "Escriba el código estudiantil (solo dígitos).");
    return;
  }
  const headers = { "X-Node-API-Key": $("#api-key").value.trim() };
  const token = $("#token").value.trim();
  if (token) headers["X-Student-Consent-Token"] = token;

  const button = $("#btn-hom");
  setBusy(button, true, "Comparando…", "Sugerir homologación");
  const result = await api("GET", `/api/v1/federated/homologation/${studentId}`, { headers });
  setBusy(button, false, "", "Sugerir homologación");
  if (result.status === 200) {
    render(result.data);
    show(200, "Sugerencia generada con la autorización del estudiante.");
    announce("Sugerencia generada.");
  } else {
    show(result.status, errorText(result, "No se pudo generar la sugerencia."));
    announce("La solicitud fue rechazada.");
  }
});
