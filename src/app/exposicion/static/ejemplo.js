"use strict";
/* Botón «Cargar ejemplo válido» de cada módulo. Cada clic deja el módulo listo con datos que sí funcionan y elegidos al azar.
   Usa llamadas reales a la API: crea (una sola vez por pestaña) dos universidades «DEMO-…» aprobadas, un plan de estudios
   (syllabus de 12 asignaturas en 4 semestres) y varios estudiantes en distintos semestres; después cada clic elige uno al azar.
   Requiere datos.js cargado antes. */
(function () {
  const BASE = location.origin;
  const CLAVE_ESCENA = "rfha_escena_ejemplo_v2";
  const ALUMNOS_POR_ESCENA = 7;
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

  async function emitirToken(escena, alumno, alcances = ["historial", "syllabus", "homologacion"]) {
    const cuerpo = { document_number: alumno.doc, password: alumno.pwd, target_node_id: escena.b.id, scopes: alcances };
    return exigir(await http("POST", "/api/v1/student/auth-token", { body: cuerpo }), 201, "Emitir el token del estudiante").student_auth_token;
  }

  const historialDe = (alumno) => `/api/v1/federated/academic-history/${alumno.id}`;

  async function crearEscena() {
    const escena = nuevaEscena();
    for (const nodo of [escena.a, escena.b]) {
      const registro = { nit: nodo.nit, name: nodo.name, domain: nodo.domain, contact_email: nodo.email };
      nodo.id = exigir(await http("POST", "/api/v1/nodes/register", { body: registro }), 201, "Registrar la universidad").node_id;
      nodo.key = exigir(await http("POST", `/exposicion/api/approve/${nodo.id}`), 200, "Aprobar la universidad").api_key;
    }
    const catalogo = catalogos();
    exigir(await http("POST", "/api/v1/node/syllabus", { headers: cabecera(escena.a), body: { syllabi: catalogo.origen } }), 200, "Publicar el syllabus del origen");
    exigir(await http("POST", "/api/v1/node/syllabus", { headers: cabecera(escena.b), body: { syllabi: catalogo.destino } }), 200, "Publicar el syllabus del destino");
    exigir(await http("PUT", "/api/v1/node/homologation-rules", { headers: cabecera(escena.b), body: reglasDestino() }), 200, "Fijar las reglas de homologación del destino");
    const registros = [estudianteDemo(escena.student), ...estudiantesAleatorios(ALUMNOS_POR_ESCENA, catalogo.origen)];
    exigir(await http("POST", "/api/v1/node/sync-records", { headers: cabecera(escena.a), body: { records: registros } }), 200, "Cargar los historiales");
    escena.alumnos = registros.map((r) => ({
      id: r.student_id, doc: r.document_number, pwd: r.password, name: r.full_name, semestre: semestreAlcanzado(r),
      aprobadas: r.courses.filter((c) => c.grade !== null && c.grade >= 3).length,
    }));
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

  const alumnoAlAzar = (datos, condicion = () => true) => azar(datos.alumnos.filter(condicion));
  const describir = (alumno) => `${alumno.name}, de ${programaOrigen()} (semestre ${alumno.semestre} de 8, ${alumno.aprobadas} asignaturas aprobadas)`;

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

  const SIN_CLAVE = "Escriba la clave de administrador (el servidor no la entregó) y continúe.";
  const TIPOS = ["Andina", "del Pacífico", "Central", "del Caribe", "Politécnica", "Tecnológica", "del Oriente", "Nacional"];

  function universidadAlAzar() {
    const codigo = Math.random().toString(36).slice(2, 7).replace(/[^a-z0-9]/g, "x").padEnd(5, "x");
    return { codigo, nombre: `DEMO-${codigo} Universidad ${azar(TIPOS)} de Ejemplo`, dominio: `demo-${codigo}.example.com`, nit: `${digitos(9)}-${digitos(1)}` };
  }

  // Qué hace el botón en cada módulo. «ancla» es el botón principal junto al cual se coloca.
  const MODULOS = {
    "/registro-nodo": {
      ancla: "#btn-submit",
      aplicar: async () => {
        const u = universidadAlAzar();
        poner("#nit", u.nit);
        poner("#name", u.nombre);
        poner("#domain", u.dominio);
        poner("#contact_email", `contacto@${u.dominio}`);
        return `Ejemplo válido cargado: «${u.nombre}». Pulse «Solicitar registro» para enviarlo.`;
      },
    },
    "/admin": {
      ancla: "#btn-load",
      aplicar: async () => {
        const pendientes = [];
        for (let i = 0; i < 3; i++) {
          const u = universidadAlAzar();
          const registro = { nit: u.nit, name: u.nombre, domain: u.dominio, contact_email: `contacto@${u.dominio}` };
          exigir(await http("POST", "/api/v1/nodes/register", { body: registro }), 201, "Registrar una universidad de ejemplo");
          pendientes.push(u.nombre);
        }
        const clave = await claveAdmin();
        poner("#status-filter", "PENDIENTE_APROBACION");
        if (!clave) return `Se registraron ${pendientes.length} universidades pendientes. ${SIN_CLAVE}`;
        poner("#admin-key", clave);
        $("#btn-load").click();
        return `Se registraron ${pendientes.length} universidades pendientes y se cargó la lista. Pulse «Aprobar» en cualquiera para emitir su API Key.`;
      },
    },
    "/panel-nodo": {
      boton: "#btn-example",
      aplicar: async () => {
        const datos = await escena();
        const estudiantes = estudiantesAleatorios(5, catalogos().origen);
        poner("#api-key", datos.a.key);
        poner("#records-json", JSON.stringify(estudiantes, null, 2));
        const semestres = estudiantes.map(semestreAlcanzado).sort().join(", ");
        return `Cargados la API Key de «${datos.a.name}» y 5 estudiantes nuevos al azar (semestres ${semestres}). Pulse «Sincronizar historiales».`;
      },
    },
    "/portal-estudiante": {
      ancla: "#btn-login",
      aplicar: async () => {
        const datos = await escena();
        const alumno = alumnoAlAzar(datos);
        poner("#document_number", alumno.doc);
        poner("#password", alumno.pwd);
        $("#login-form").requestSubmit();
        const destino = $("#target");
        for (let intento = 0; intento < 40 && ![...destino.options].some((o) => o.value === datos.b.id); intento++) await pausa(250);
        if (![...destino.options].some((o) => o.value === datos.b.id)) return `Se cargó ${describir(alumno)}; elija la universidad destino y genere la autorización.`;
        destino.value = datos.b.id;
        ["#scope-syllabus", "#scope-homologacion"].forEach((selector) => { $(selector).checked = true; });
        return `Sesión iniciada con ${describir(alumno)}. La universidad destino ya está elegida: pulse «Generar autorización».`;
      },
    },
    "/consulta": {
      ancla: "#btn-query",
      aplicar: async () => {
        const datos = await escena();
        const alumno = alumnoAlAzar(datos);
        poner("#api-key", datos.b.key);
        poner("#student-id", alumno.id);
        poner("#token", await emitirToken(datos, alumno));
        return `Ejemplo válido cargado: ${describir(alumno)}. Pulse «Consultar historial»: verá sus datos, su historial por periodo, el plan de estudios completo con lo que le falta y la homologación sugerida.`;
      },
    },
    "/homologacion": {
      ancla: "#btn-hom",
      aplicar: async () => {
        const datos = await escena();
        const alumno = alumnoAlAzar(datos, (a) => a.aprobadas > 0);
        poner("#api-key", datos.b.key);
        poner("#student-id", alumno.id);
        poner("#token", await emitirToken(datos, alumno));
        return `Ejemplo válido cargado: ${describir(alumno)}. Pulse «Sugerir homologación».`;
      },
    },
    "/auditoria": {
      ancla: "#btn-load",
      aplicar: async () => {
        const datos = await escena();
        for (const alumno of [alumnoAlAzar(datos), alumnoAlAzar(datos), alumnoAlAzar(datos)]) {
          const token = await emitirToken(datos, alumno);
          await http("GET", historialDe(alumno), { headers: { ...cabecera(datos.b), "X-Student-Consent-Token": token } });
          await http("GET", `/api/v1/federated/curriculum/${alumno.id}`, { headers: { ...cabecera(datos.b), "X-Student-Consent-Token": token } });
        }
        await http("GET", historialDe(alumnoAlAzar(datos)), { headers: cabecera(datos.b) }); // sin token: queda bloqueada
        poner("#cred-type", "node");
        poner("#cred-value", datos.b.key);
        $("#btn-load").click();
        return "Se hicieron consultas de varios estudiantes al azar (y un intento bloqueado) y se cargó la bitácora de la universidad destino de ejemplo.";
      },
    },
    "/reportes": {
      ancla: "#btn-download",
      aplicar: async () => {
        const clave = await claveAdmin();
        if (!clave) return SIN_CLAVE;
        poner("#admin-key", clave);
        poner("#report-type", azar(["general", "auditoria", "resiliencia", "nodos"]));
        return "Ejemplo válido cargado (tipo de reporte al azar). Pulse «Generar y descargar reporte PDF».";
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
      estado.textContent = "Preparando el ejemplo (la primera vez crea universidades, un plan de estudios y varios estudiantes de demostración; tarda unos segundos)…";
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
