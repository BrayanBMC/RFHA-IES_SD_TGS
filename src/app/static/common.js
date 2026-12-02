// RFHA-IES · utilidades compartidas por las pantallas. JavaScript nativo, sin dependencias.
// Seguridad: el contenido dinámico siempre entra como texto (textContent) y las claves y tokens
// viven solo en la memoria de la página: no se guardan en el almacenamiento del navegador.

export const $ = (selector) => document.querySelector(selector);

// En el celular el menú se desliza de lado: la página actual queda a la vista (solo mueve el menú, no la página).
export function showCurrentNavLink() {
  const nav = document.querySelector(".main-nav");
  const current = nav && nav.querySelector('a[aria-current="page"]');
  if (current && nav.scrollWidth > nav.clientWidth) nav.scrollLeft = current.offsetLeft - nav.offsetLeft - (nav.clientWidth - current.offsetWidth) / 2;
}
showCurrentNavLink();

export function announce(text) {
  $("#sr-status").textContent = text;
}

export function setMessage(selector, message) {
  const box = $(selector);
  box.hidden = !message;
  box.textContent = message || "";
}

// Crea un elemento con texto seguro. props: {class, type, ...atributos}; children: textos o nodos.
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.entries(props).forEach(([key, value]) => {
    if (key === "class") node.className = value;
    else if (key === "onclick") node.addEventListener("click", value);
    else node.setAttribute(key, value);
  });
  children.forEach((child) => node.append(child));
  return node;
}

// Llama a la API y devuelve {status, data}. Si no hay red devuelve status 0.
export async function api(method, url, { headers = {}, body } = {}) {
  try {
    const response = await fetch(url, {
      method,
      headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...headers },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await response.json().catch(() => ({}));
    return { status: response.status, data };
  } catch {
    return { status: 0, data: {} };
  }
}

// Texto legible de un error de la API (detail puede ser texto o la lista de FastAPI).
export function errorText(result, fallback) {
  if (result.status === 0) return "No se pudo conectar con el servidor. Revise su conexión; lo que escribió se conserva.";
  const detail = result.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail
      .slice(0, 5)
      .map((item) => `${(item.loc || []).slice(1).join(" › ") || "dato"}: ${item.msg}`)
      .join(" · ");
  }
  return fallback;
}

export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    announce("Copiado al portapapeles.");
  } catch {
    announce("No se pudo copiar. Seleccione el texto manualmente.");
  }
}

// Fechas en hora de Bogotá (UTC−5): dd/mm/aaaa y hora de 12 horas con «a. m.» y «p. m.».
export function formatDate(iso) {
  const date = new Date(iso);
  const day = date.toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit", year: "numeric", timeZone: "America/Bogota" });
  const time = date.toLocaleTimeString("es-CO", { hour: "numeric", minute: "2-digit", hour12: true, timeZone: "America/Bogota" });
  return `${day}, ${time}`;
}

// Números con coma decimal (es-CO): 4,5. Solo cambia lo que se muestra, no cómo se guardan los datos.
export function formatNumber(value, decimals = 1) {
  return Number(value).toLocaleString("es-CO", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

export function setBusy(button, busy, busyText, idleText) {
  button.disabled = busy;
  button.textContent = busy ? busyText : idleText;
}
