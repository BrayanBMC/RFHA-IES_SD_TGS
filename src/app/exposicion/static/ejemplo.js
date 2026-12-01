"use strict";
/* Botón «Cargar ejemplo válido» de cada módulo. Cada clic deja el módulo listo con datos que sí funcionan.
   Usa llamadas reales a la API: crea (una sola vez por pestaña) dos universidades «DEMO-…» aprobadas, un estudiante
   y dos catálogos de sílabos, y rellena los campos de la pantalla. Requiere datos.js cargado antes. */
(function () {
  const BASE = location.origin;
  const CLAVE_ESCENA = "rfha_escena_ejemplo";
  const $ = (selector) => document.querySelector(selector);
  const pausa = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const cabecera = (nodo) => ({ "X-Node-API-Key": nodo.key });

  async function http(method, path, { headers = {}, body } = {}) {
    const res = await fetch(BASE + path, {
      method, body: body ? JSON.stringify(body) : undefined,
      headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...headers },
    });
    let data = null;
    try { data = await res.json(); } catch { data = null; }
    return { status: res.status, data };
  }

  function exigir(respuesta, esperado, que) {
    if (respuesta.status !== esperado) {
      const detalle = respuesta.data && typeof respuesta.data.detail === "string" ? ` · ${respuesta.data.detail}` : "";
      throw new Error(`${que}: HTTP ${respuesta.status}${detalle}`);
    }
    return respuesta.data;
  }

  async function emitirToken(escena, alcances = ["historial", "syllabus", "homologacion"]) {
    const cuerpo = { document_number: escena.student.doc, password: escena.student.pwd, target_node_id: escena.b.id, scopes: alcances };
    return exigir(await http("POST", "/api/v1/student/auth-token", { body: cuerpo }), 201, "Emitir el token del estudiante").student_auth_token;
  }

  async function crearEscena() {
    const escena = nuevaEscena();
    for (const nodo of [escena.a, escena.b]) {
      const registro = { nit: nodo.nit, name: nodo.name, domain: nodo.domain, contact_email: nodo.email };
      nodo.id = exigir(await http("POST", "/api/v1/nodes/register", { body: registro }), 201, "Registrar la universidad").node_id;
      nodo.key = exigir(await http("POST", `/exposicion/api/approve/${nodo.id}`), 200, "Aprobar la universidad").api_key;
    }
    const sincronizar = { records: [estudianteDemo(escena.student)] };
    exigir(await http("POST", "/api/v1/node/sync-records", { headers: cabecera(escena.a), body: sincronizar }), 200, "Cargar el historial");
    const catalogo = catalogos();
    exigir(await http("POST", "/api/v1/node/syllabus", { headers: cabecera(escena.a), body: { syllabi: catalogo.origen } }), 200, "Publicar los sílabos del origen");
    exigir(await http("POST", "/api/v1/node/syllabus", { headers: cabecera(escena.b), body: { syllabi: catalogo.destino } }), 200, "Publicar los sílabos del destino");
    // Deja una consulta aceptada y una bloqueada para que la bitácora tenga eventos que mostrar.
    const token = await emitirToken(escena);
    const historial = `/api/v1/federated/academic-history/${escena.student.id}`;
    await http("GET", historial, { headers: { ...cabecera(escena.b), "X-Student-Consent-Token": token } });
    await http("GET", historial, { headers: cabecera(escena.b) });
    return escena;
  }

  async function escena() {
    const guardada = JSON.parse(sessionStorage.getItem(CLAVE_ESCENA) || "null");
    if (guardada) {
      const vigente = await http("GET", "/api/v1/audit/logs?limit=1", { headers: cabecera(guardada.b) });
      if (vigente.status === 200) return guardada;
    }
    const nueva = await crearEscena();
    sessionStorage.setItem(CLAVE_ESCENA, JSON.stringify(nueva));
    return nueva;
  }

  async function claveAdmin() {
    const respuesta = await http("GET", "/exposicion/api/ejemplo/clave-admin");
    return respuesta.status === 200 ? respuesta.data.admin_key : null;
  }

  function poner(selector, valor) {
    const campo = $(selector);
    if (!campo) return;
    campo.value = valor;
    campo.dispatchEvent(new Event("input", { bubbles: true }));
    campo.dispatchEvent(new Event("change", { bubbles: true }));
  }

  const SIN_CLAVE = "Escribe la clave de administrador (el servidor no la entregó) y continúa.";

  // Qué hace el botón en cada módulo. «ancla» es el botón principal junto al cual se coloca.
  const MODULOS = {
    "/registro-nodo": {
      ancla: "#btn-submit",
      aplicar: async () => {
        const codigo = Math.random().toString(36).slice(2, 7).replace(/[^a-z0-9]/g, "x");
        poner("#nit", `${digitos(9)}-${digitos(1)}`);
        poner("#name", `DEMO-${codigo} Universidad de Ejemplo`);
        poner("#domain", `demo-${codigo}.example.com`);
        poner("#contact_email", `contacto@demo-${codigo}.example.com`);
        return "Ejemplo válido cargado. Pulsa «Solicitar registro» para enviarlo.";
      },
    },
    "/admin": {
      ancla: "#btn-load",
      aplicar: async () => {
        const nodo = nuevaEscena().a;
        const registro = { nit: nodo.nit, name: nodo.name, domain: nodo.domain, contact_email: nodo.email };
        exigir(await http("POST", "/api/v1/nodes/register", { body: registro }), 201, "Registrar una universidad de ejemplo");
        const clave = await claveAdmin();
        poner("#status-filter", "PENDIENTE_APROBACION");
        if (!clave) return `Se registró «${nodo.name}» como pendiente. ${SIN_CLAVE}`;
        poner("#admin-key", clave);
        $("#btn-load").click();
        return `Se registró «${nodo.name}» como pendiente y se cargó la lista. Pulsa «Aprobar» en su fila para emitir su API Key.`;
      },
    },
    "/panel-nodo": {
      boton: "#btn-example",
      aplicar: async () => {
        const datos = await escena();
        poner("#api-key", datos.a.key);
        poner("#records-json", JSON.stringify([estudianteDemo(nuevaEscena().student)], null, 2));
        return `Cargados la API Key de «${datos.a.name}» y un estudiante nuevo. Pulsa «Sincronizar historiales» (o genera estudiantes aleatorios).`;
      },
    },
    "/portal-estudiante": {
      ancla: "#btn-login",
      aplicar: async () => {
        const datos = await escena();
        poner("#document_number", datos.student.doc);
        poner("#password", datos.student.pwd);
        $("#login-form").requestSubmit();
        const destino = $("#target");
        for (let intento = 0; intento < 40 && ![...destino.options].some((o) => o.value === datos.b.id); intento++) await pausa(250);
        if (![...destino.options].some((o) => o.value === datos.b.id)) return "Se cargó el estudiante de ejemplo; elige la universidad destino y genera la autorización.";
        destino.value = datos.b.id;
        ["#scope-syllabus", "#scope-homologacion"].forEach((selector) => { $(selector).checked = true; });
        return `Sesión iniciada con ${datos.student.name}. La universidad destino ya está elegida: pulsa «Generar autorización».`;
      },
    },
    "/consulta": {
      ancla: "#btn-query",
      aplicar: async () => {
        const datos = await escena();
        poner("#api-key", datos.b.key);
        poner("#student-id", datos.student.id);
        poner("#token", await emitirToken(datos));
        return "Ejemplo válido cargado (universidad destino, estudiante y token). Pulsa «Consultar historial».";
      },
    },
    "/homologacion": {
      ancla: "#btn-hom",
      aplicar: async () => {
        const datos = await escena();
        poner("#api-key", datos.b.key);
        poner("#student-id", datos.student.id);
        poner("#token", await emitirToken(datos));
        return "Ejemplo válido cargado. Pulsa «Sugerir homologación»: Cálculo Diferencial debe salir como reconocimiento total.";
      },
    },
    "/auditoria": {
      ancla: "#btn-load",
      aplicar: async () => {
        const datos = await escena();
        poner("#cred-type", "node");
        poner("#cred-value", datos.b.key);
        $("#btn-load").click();
        return "Bitácora de la universidad destino de ejemplo cargada (tiene consultas aceptadas y bloqueadas).";
      },
    },
    "/reportes": {
      ancla: "#btn-download",
      aplicar: async () => {
        const clave = await claveAdmin();
        if (!clave) return SIN_CLAVE;
        poner("#admin-key", clave);
        poner("#report-type", "general");
        return "Ejemplo válido cargado. Pulsa «Generar y Descargar Reporte PDF».";
      },
    },
  };

  function instalar() {
    const modulo = MODULOS[location.pathname.replace(/\/$/, "")];
    if (!modulo) return;
    let boton = modulo.boton ? $(modulo.boton) : null;
    if (!boton) {
      const ancla = $(modulo.ancla);
      if (!ancla) return;
      boton = document.createElement("button");
      boton.type = "button";
      boton.className = "btn";
      ancla.parentElement.insertBefore(boton, ancla);
    }
    if (!modulo.boton) boton.id = "btn-ejemplo-valido"; // el botón que ya existía conserva su id (lo usa el JS del módulo)
    boton.textContent = "Cargar ejemplo válido";
    const estado = document.createElement("p");
    estado.id = "ejemplo-estado";
    estado.className = "hint";
    estado.setAttribute("role", "status");
    (boton.closest("form") || boton.parentElement).after(estado);

    boton.addEventListener("click", async () => {
      boton.disabled = true;
      estado.className = "hint";
      estado.textContent = "Preparando el ejemplo (la primera vez crea universidades, un estudiante y sílabos de demostración; tarda unos segundos)…";
      try {
        estado.textContent = await modulo.aplicar();
      } catch (error) {
        estado.className = "error";
        estado.textContent = `No se pudo cargar el ejemplo. ${error.message}`;
      } finally {
        boton.disabled = false;
      }
    });
  }

  instalar();
})();
