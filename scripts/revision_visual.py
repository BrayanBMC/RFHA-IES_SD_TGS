"""Revisión visual y de usabilidad automática de RFHA-IES con Playwright (Chromium). Solo para desarrollo.

    python scripts/revision_visual.py http://127.0.0.1:8000
    python scripts/revision_visual.py https://ypybm0azfg.execute-api.us-east-2.amazonaws.com

Abre cada página en 6 tamaños de pantalla y con zoom de 125 % y 150 %, y comprueba: que no haya scroll horizontal,
que los botones y enlaces principales existan, se vean, no queden tapados ni recortados; que el menú sea el mismo en
todas las páginas y siga visible al hacer scroll; contraste (WCAG AA), tamaño mínimo de letra, áreas táctiles en celular,
idioma es-CO, título, viewport, foco visible, errores de consola, recursos y enlaces rotos. Además recorre el Modo
Exposición completo (ruta corta y completa, con ratón y con teclado) y la consulta del historial con «Cargar ejemplo
válido». Guarda capturas en docs/revision_visual/ y el resultado en docs/revision_visual/resultado_<entorno>.md.
Requiere: pip install -r requirements-dev.txt && python -m playwright install chromium
"""
import json
import pathlib
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SALIDA = ROOT / "docs" / "revision_visual"
PAGINAS = ["/", "/registro-nodo", "/admin", "/panel-nodo", "/portal-estudiante", "/consulta", "/homologacion", "/auditoria", "/reportes", "/exposicion"]
MENU_ESPERADO = ["/", "/exposicion", "/registro-nodo", "/admin", "/panel-nodo", "/consulta", "/homologacion", "/portal-estudiante", "/auditoria", "/reportes"]
PANTALLAS = [  # (ancho, alto, zoom del navegador)
    (1920, 1080, 1), (1280, 720, 1), (1366, 768, 1), (1024, 768, 1), (768, 1024, 1), (390, 844, 1), (1280, 720, 1.25), (1280, 720, 1.5),
]
CONTROLES_EXPOSICION = ["#ejecutar", "#anterior", "#siguiente", "#repetir", "#saltar", "#ensayar", "#reiniciar", "#ver-notas"]
SEVERIDAD = {
    "scroll-horizontal": "alta", "boton-invisible": "alta", "boton-tapado": "alta", "boton-recortado": "alta", "menu-distinto": "alta",
    "menu-desaparece": "alta", "idioma": "alta", "titulo": "alta", "viewport": "alta", "consola": "alta", "recurso-roto": "alta",
    "enlace-roto": "alta", "exposicion": "alta", "consulta": "alta", "contraste": "media", "superposicion": "media",
    "texto-desbordado": "media", "letra-pequena": "media", "area-tactil": "media", "foco": "media",
}

# Comprobaciones dentro de la página. Devuelve una lista de [tipo, elemento, detalle].
REVISAR_JS = r"""
({ ancho, esMenu }) => {
  const hallazgos = [];
  const add = (tipo, el, detalle) => hallazgos.push([tipo, el ? describir(el) : "página", detalle]);
  function describir(el) {
    const id = el.id ? "#" + el.id : "";
    const clase = !id && el.classList.length ? "." + [...el.classList].slice(0, 2).join(".") : "";
    const texto = (el.innerText || el.value || el.getAttribute("aria-label") || "").trim().replace(/\s+/g, " ").slice(0, 40);
    return `${el.tagName.toLowerCase()}${id}${clase}${texto ? ` «${texto}»` : ""}`;
  }
  const visible = (el) => {
    if (el.closest("[hidden], .sr-only, details:not([open]) > :not(summary)")) return false;
    const s = getComputedStyle(el);
    return el.getClientRects().length > 0 && s.visibility !== "hidden" && s.display !== "none";
  };
  const doc = document.documentElement;
  if (doc.scrollWidth > innerWidth + 1) add("scroll-horizontal", null, `ancho del contenido ${doc.scrollWidth}px > ventana ${innerWidth}px`);
  if (doc.lang !== "es-CO") add("idioma", null, `lang="${doc.lang}" (se espera es-CO)`);
  if (!document.title.trim()) add("titulo", null, "la página no tiene <title>");
  if (!document.querySelector('meta[name="viewport"]')) add("viewport", null, "falta <meta name=viewport>");

  const interactivos = [...document.querySelectorAll("button, a[href], input:not([type=hidden]), select, textarea, summary")].filter(visible);
  for (const el of interactivos) {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    if (r.width < 1 || r.height < 1 || Number(s.opacity) === 0) { add("boton-invisible", el, `tamaño ${Math.round(r.width)}×${Math.round(r.height)}, opacidad ${s.opacity}`); continue; }
    // El enlace «Saltar al contenido» está fuera de la pantalla a propósito hasta recibir el foco (lo revisa revisar_foco).
    if (el.matches(".skip-link") && document.activeElement !== el) continue;
    const fijo = el.closest(".controles, .barra, .site-header");
    if (!fijo) el.scrollIntoView({ block: "center", inline: "nearest" });
    // Dentro de una fila que se desliza de lado (menú del celular), el control cuenta si se alcanza deslizando esa fila.
    let deslizable = null;
    for (let n = el.parentElement; n && n !== document.body; n = n.parentElement) {
      if (/(auto|scroll)/.test(getComputedStyle(n).overflowX) && n.scrollWidth > n.clientWidth) { deslizable = n; break; }
    }
    const izquierda = deslizable ? deslizable.scrollLeft : 0;
    if (deslizable) deslizable.scrollLeft = el.offsetLeft - deslizable.offsetLeft - (deslizable.clientWidth - el.offsetWidth) / 2;
    const q = el.getBoundingClientRect();
    if (q.left < -1 || q.right > innerWidth + 1) add("boton-recortado", el, `sale del ancho de la ventana (${Math.round(q.left)}…${Math.round(q.right)})${deslizable ? " aun deslizando el menú" : ""}`);
    const cx = Math.min(innerWidth - 1, Math.max(0, q.left + q.width / 2)), cy = Math.min(innerHeight - 1, Math.max(0, q.top + q.height / 2));
    const arriba = document.elementFromPoint(cx, cy);
    if (arriba && arriba !== el && !el.contains(arriba) && !arriba.contains(el) && !(el.labels && [...el.labels].some((l) => l.contains(arriba)))) {
      add("boton-tapado", el, `lo tapa ${describir(arriba)}`);
    }
    if (ancho <= 430 && !el.closest("p, li, dd, footer") && (q.height < 43.5 || q.width < 43.5) && el.type !== "checkbox") {
      add("area-tactil", el, `${Math.round(q.width)}×${Math.round(q.height)} px (mínimo 44×44 en celular)`);
    }
    if (deslizable) deslizable.scrollLeft = izquierda;
  }
  window.scrollTo(0, 0);

  // superposición entre controles (sin contar los que contienen a otros)
  const cajas = interactivos.map((el) => [el, el.getBoundingClientRect()]).filter(([el]) => !el.closest(".controles, .barra"));
  for (let i = 0; i < cajas.length; i++) for (let j = i + 1; j < cajas.length; j++) {
    const [a, ra] = cajas[i], [b, rb] = cajas[j];
    if (a.contains(b) || b.contains(a)) continue;
    const x = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left), y = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
    if (x > 2 && y > 2) add("superposicion", a, `se superpone con ${describir(b)}`);
  }

  // texto desbordado, letra pequeña y contraste
  const luminancia = (rgb) => {
    const [r, g, b] = rgb.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const color = (texto) => { const m = texto.match(/[\d.]+/g); return m ? m.slice(0, 4).map(Number) : null; };
  const fondo = (el) => {
    for (let n = el; n; n = n.parentElement) {
      const c = color(getComputedStyle(n).backgroundColor);
      if (c && (c.length < 4 || c[3] > 0.5)) return c.slice(0, 3);
    }
    return matchMedia("(prefers-color-scheme: dark)").matches ? [0, 0, 0] : [255, 255, 255];
  };
  const vistos = new Set();
  for (const el of document.querySelectorAll("body *")) {
    if (!visible(el) || ["SCRIPT", "STYLE", "svg", "path"].includes(el.tagName)) continue;
    const propio = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!propio) continue;
    const s = getComputedStyle(el);
    const px = parseFloat(s.fontSize);
    if (px < 12 && !vistos.has("letra" + describir(el))) { vistos.add("letra" + describir(el)); add("letra-pequena", el, `${px.toFixed(1)} px`); }
    if (!(el instanceof SVGElement) && s.overflowX === "visible" && el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0 && !["TD", "TH", "CODE", "PRE", "A", "SPAN", "STRONG", "TEXT"].includes(el.tagName)) {
      add("texto-desbordado", el, `${el.scrollWidth}px de texto en ${el.clientWidth}px`);
    }
    const fg = color(s.color);
    if (!fg) continue;
    const l1 = luminancia(fg.slice(0, 3)), l2 = luminancia(fondo(el));
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const grande = px >= 24 || (px >= 18.66 && Number(s.fontWeight) >= 700);
    const clave = `contraste ${s.color} ${fondo(el)}`;
    if (ratio < (grande ? 3 : 4.5) && !vistos.has(clave)) { vistos.add(clave); add("contraste", el, `${ratio.toFixed(2)}:1 (mínimo ${grande ? 3 : 4.5}:1), texto ${s.color}`); }
  }

  // diagramas SVG: cada texto cabe dentro de su caja
  for (const g of document.querySelectorAll("svg g")) {
    const caja = g.querySelector("rect");
    if (!caja || !visible(g)) continue;
    const anchoCaja = caja.getBBox().width;
    for (const t of g.querySelectorAll("text")) {
      const w = t.getBBox().width;
      if (w > anchoCaja - 4) add("texto-desbordado", t, `texto del diagrama de ${Math.round(w)} de ancho en una caja de ${Math.round(anchoCaja)}`);
    }
  }

  // menú: el mismo en todas las páginas y visible al hacer scroll
  if (esMenu) {
    const nav = document.querySelector(".main-nav");
    if (!nav || !visible(nav)) add("menu-desaparece", null, "no hay menú visible");
    else {
      const enlaces = [...nav.querySelectorAll("a")].map((a) => new URL(a.href).pathname);
      window.__menu = enlaces;
      window.scrollTo(0, doc.scrollHeight);
      const r = nav.getBoundingClientRect();
      if (doc.scrollHeight > innerHeight + 50 && (r.bottom <= 0 || r.top >= innerHeight)) add("menu-desaparece", nav, "el menú sale de la pantalla al hacer scroll");
      window.scrollTo(0, 0);
    }
  }
  return { hallazgos, menu: window.__menu || null, enlaces: [...document.querySelectorAll("a[href]")].map((a) => a.href) };
}
"""



def esperar(page, condicion: str, timeout_ms: int) -> None:
    """Como page.wait_for_function, pero sondeando con page.evaluate: la CSP de la app (script-src 'self') impide eval."""
    limite = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < limite:
        if page.evaluate(f"() => Boolean({condicion})"):
            return
        page.wait_for_timeout(250)
    raise PlaywrightTimeout(f"no se cumplió en {timeout_ms} ms: {condicion}")


class Revision:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.host = urlparse(self.base).netloc
        self.entorno = "aws" if "amazonaws.com" in self.host else "local"
        self.hallazgos = {}  # (tipo, página, elemento, detalle) -> pantallas
        self.enlaces = set()
        self.menus = {}
        self.notas = []

    def agregar(self, tipo, pagina, elemento, detalle, pantalla):
        self.hallazgos.setdefault((tipo, pagina, elemento, detalle), set()).add(pantalla)

    def vigilar(self, page, pagina, pantalla):
        def consola(msg):
            if msg.type == "error" and "Failed to load resource" not in msg.text:
                self.agregar("consola", pagina, "consola", msg.text[:160], pantalla)

        def respuesta(resp):
            mismo = urlparse(resp.url).netloc == self.host
            if mismo and resp.status >= 400 and resp.request.resource_type in ("document", "stylesheet", "script", "image", "font"):
                self.agregar("recurso-roto", pagina, resp.url.replace(self.base, ""), f"HTTP {resp.status}", pantalla)

        page.on("console", consola)
        page.on("pageerror", lambda e: self.agregar("consola", pagina, "JavaScript", str(e)[:160], pantalla))
        page.on("response", respuesta)

    def revisar_paginas(self, navegador):
        for ancho, alto, zoom in PANTALLAS:
            pantalla = f"{ancho}×{alto}" + (f" zoom {int(zoom * 100)} %" if zoom != 1 else "")
            contexto = navegador.new_context(viewport={"width": round(ancho / zoom), "height": round(alto / zoom)}, device_scale_factor=zoom, locale="es-CO", timezone_id="America/Bogota")
            for pagina in PAGINAS:
                page = contexto.new_page()
                self.vigilar(page, pagina, pantalla)
                page.goto(self.base + pagina, wait_until="networkidle")
                resultado = page.evaluate(REVISAR_JS, {"ancho": ancho / zoom, "esMenu": pagina != "/exposicion"})
                for tipo, elemento, detalle in resultado["hallazgos"]:
                    self.agregar(tipo, pagina, elemento, detalle, pantalla)
                self.enlaces.update(e for e in resultado["enlaces"] if urlparse(e).netloc == self.host)
                if resultado["menu"] is not None:
                    self.menus[pagina] = resultado["menu"]
                if pagina == "/exposicion" and (ancho, alto, zoom) == (1280, 720, 1):
                    caja = page.locator("#ejecutar").bounding_box()
                    if not caja or caja["y"] + caja["height"] > alto or caja["y"] < 0:
                        self.agregar("exposicion", pagina, "button#ejecutar", "a 1280×720 el botón «Ejecutar paso» no se ve sin hacer scroll", pantalla)
                if (ancho, alto, zoom) == (1280, 720, 1) and pagina in ("/", "/consulta"):
                    page.screenshot(path=str(SALIDA / f"{self.entorno}_{pagina.strip('/') or 'inicio'}_1280x720.jpg"), type="jpeg", quality=60)
                if (ancho, alto, zoom) == (390, 844, 1) and pagina == "/":
                    page.screenshot(path=str(SALIDA / f"{self.entorno}_inicio_celular.jpg"), type="jpeg", quality=60, full_page=True)
                page.close()
            contexto.close()
        referencia = self.menus.get("/")
        for pagina, menu in self.menus.items():
            if menu != MENU_ESPERADO:
                self.agregar("menu-distinto", pagina, "nav.main-nav", f"enlaces {menu} (se espera el mismo menú completo en todas las páginas)", "todas")
        if referencia is None:
            self.agregar("menu-distinto", "/", "nav.main-nav", "el menú de inicio no se encontró", "todas")

    def revisar_foco(self, navegador):
        contexto = navegador.new_context(viewport={"width": 1280, "height": 720}, locale="es-CO")
        for pagina in PAGINAS:
            page = contexto.new_page()
            page.goto(self.base + pagina, wait_until="networkidle")
            if page.locator(".skip-link").count():
                page.keyboard.press("Tab")  # el primer Tab muestra «Saltar al contenido», por encima de la cabecera fija
                salto = page.evaluate("""() => { const el = document.activeElement; if (!el.matches('.skip-link')) return 'no recibe el primer Tab';
                    const r = el.getBoundingClientRect(); const arriba = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                    return r.top >= 0 && (arriba === el || el.contains(arriba)) ? '' : 'con el foco no se ve o lo tapa la cabecera'; }""")
                if salto:
                    self.agregar("foco", pagina, "a.skip-link «Saltar al contenido»", salto, "1280×720")
                page.reload(wait_until="networkidle")
            for _ in range(4):
                page.keyboard.press("Tab")
                info = page.evaluate("""() => { const el = document.activeElement; if (!el || el === document.body) return null;
                    const s = getComputedStyle(el); return { tag: el.tagName, txt: (el.innerText || '').trim().slice(0, 30),
                    ok: (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none' }; }""")
                if info and not info["ok"]:
                    self.agregar("foco", pagina, f"{info['tag'].lower()} «{info['txt']}»", "el foco del teclado no se ve", "1280×720")
            page.close()
        contexto.close()

    def revisar_exposicion(self, navegador):
        contexto = navegador.new_context(viewport={"width": 1280, "height": 720}, locale="es-CO")
        page = contexto.new_page()
        self.vigilar(page, "/exposicion", "1280×720")
        page.goto(self.base + "/exposicion", wait_until="networkidle")
        page.screenshot(path=str(SALIDA / f"{self.entorno}_exposicion_inicio.jpg"), type="jpeg", quality=60)
        page.keyboard.press("Space")  # teclado: Espacio ejecuta el paso 1
        esperar(page, "document.querySelector('#insignia').textContent !== 'En curso' && document.querySelector('#insignia').textContent !== 'Pendiente'", 60000)
        if page.locator("#insignia").inner_text() != "Correcto":
            self.agregar("exposicion", "/exposicion", "teclado", "Espacio no ejecutó bien el paso 1", "1280×720")
        page.keyboard.press("Space")  # ya ejecutado: Espacio avanza
        if "Paso 2" not in page.locator("#numero").inner_text():
            self.agregar("exposicion", "/exposicion", "teclado", "Espacio no avanzó al paso 2", "1280×720")
        for ruta in ("corta", "completa"):
            page.locator("#reiniciar").click()
            page.select_option("#ruta", ruta)
            page.locator("#ensayar").click()
            try:
                esperar(page, "document.querySelector('#ritmo').textContent.startsWith('Ensayo:')", 240000)
            except PlaywrightTimeout:
                self.agregar("exposicion", "/exposicion", f"ruta {ruta}", "«Ensayar todo» no terminó en 4 minutos", "1280×720")
                continue
            resumen = page.locator("#ritmo").inner_text()
            fallos = page.locator("#pasos li", has_text="✖").count()
            self.notas.append(f"Modo Exposición, ruta {ruta}: {resumen} ({fallos} pasos con ✖)")
            if fallos:
                self.agregar("exposicion", "/exposicion", f"ruta {ruta}", f"{fallos} pasos terminaron con error", "1280×720")
            for selector in CONTROLES_EXPOSICION:
                control = page.locator(selector)
                if not control.is_visible() or not control.bounding_box() or control.bounding_box()["y"] + control.bounding_box()["height"] > 720:
                    self.agregar("exposicion", "/exposicion", selector, f"no está visible después de la ruta {ruta}", "1280×720")
            page.screenshot(path=str(SALIDA / f"{self.entorno}_exposicion_ruta_{ruta}.jpg"), type="jpeg", quality=60)
        contexto.close()

    def revisar_consulta(self, navegador):
        """Consulta del historial con «Cargar ejemplo válido»: debe mostrar el historial académico completo."""
        contexto = navegador.new_context(viewport={"width": 1280, "height": 720}, locale="es-CO", timezone_id="America/Bogota")
        page = contexto.new_page()
        self.vigilar(page, "/consulta", "1280×720")
        page.goto(self.base + "/consulta", wait_until="networkidle")
        page.locator("#btn-ejemplo-valido").click()
        esperar(page, "document.querySelector('#ejemplo-estado').textContent && !document.querySelector('#ejemplo-estado').textContent.startsWith('Preparando')", 120000)
        page.locator("#btn-query").click()
        try:
            page.wait_for_selector("#plan:not([hidden])", timeout=60000)
            esperar(page, "document.querySelector('#hom-summary').textContent.length > 0", 60000)
        except PlaywrightTimeout:
            self.agregar("consulta", "/consulta", "resultado", "la consulta con el ejemplo no mostró el plan de estudios ni la homologación", "1280×720")
        datos = page.evaluate("""() => ({
            programa: document.querySelector('#out-program').textContent, facultad: document.querySelector('#out-faculty').textContent,
            origen: document.querySelector('#out-origin-name').textContent, periodos: document.querySelectorAll('#periods .term-block').length,
            semestres: document.querySelectorAll('#plan-semesters .term-block').length, plan: document.querySelectorAll('#plan-semesters tbody tr').length,
            pendientes: document.querySelectorAll('#plan-semesters tr[data-plan-status=PENDIENTE]').length,
            homologacion: document.querySelectorAll('#hom-table tbody tr').length, avance: document.querySelector('#out-progress').textContent })""")
        self.notas.append("Consulta con ejemplo: " + json.dumps(datos, ensure_ascii=False))
        for clave in ("programa", "facultad", "origen"):
            if not datos[clave].strip() or datos[clave].strip() == "—":
                self.agregar("consulta", "/consulta", f"#out-{clave}", "dato del estudiante vacío", "1280×720")
        if datos["plan"] < 40 or datos["semestres"] < 8 or datos["periodos"] < 1:
            self.agregar("consulta", "/consulta", "#plan-semesters", f"plan incompleto: {datos['plan']} asignaturas en {datos['semestres']} semestres", "1280×720")
        page.locator("#plan-semesters button").first.click()
        page.wait_for_selector("#syllabus-detail h4", timeout=30000)
        page.screenshot(path=str(SALIDA / f"{self.entorno}_consulta_historial_completo.jpg"), type="jpeg", quality=55, full_page=True)
        result = page.evaluate(REVISAR_JS, {"ancho": 1280, "esMenu": True})
        for tipo, elemento, detalle in result["hallazgos"]:
            self.agregar(tipo, "/consulta (con resultado)", elemento, detalle, "1280×720")
        # estado de error: sin token
        page.fill("#token", "")
        page.locator("#btn-query").click()
        esperar(page, "document.querySelector('#status-chip').textContent.includes('403')", 30000)
        contexto.close()

    def revisar_enlaces(self, navegador):
        contexto = navegador.new_context()
        for enlace in sorted(self.enlaces):
            respuesta = contexto.request.get(enlace)
            if respuesta.status >= 400:
                self.agregar("enlace-roto", urlparse(enlace).path, enlace, f"HTTP {respuesta.status}", "-")
        contexto.close()

    def informe(self):
        filas = sorted(self.hallazgos.items(), key=lambda kv: (["alta", "media", "baja"].index(SEVERIDAD.get(kv[0][0], "baja")), kv[0][1], kv[0][0]))
        conteo = {s: sum(1 for (t, *_), _p in filas if SEVERIDAD.get(t, "baja") == s) for s in ("alta", "media", "baja")}
        lineas = [
            f"# Resultado de la revisión visual ({self.entorno}: {self.base})", "",
            f"Hallazgos: **{len(filas)}** (alta {conteo['alta']}, media {conteo['media']}, baja {conteo['baja']}). "
            f"Páginas: {len(PAGINAS)}. Pantallas: {', '.join(f'{a}×{b}' + (f' zoom {int(z * 100)} %' if z != 1 else '') for a, b, z in PANTALLAS)}. Enlaces internos revisados: {len(self.enlaces)}.", "",
            *[f"- {n}" for n in self.notas], "",
            "| Severidad | Tipo | Página | Elemento | Detalle | Pantallas |", "|---|---|---|---|---|---|",
        ]
        for (tipo, pagina, elemento, detalle), pantallas in filas:
            celda = lambda t: str(t).replace("|", "\\|")
            lineas.append(f"| {SEVERIDAD.get(tipo, 'baja')} | {tipo} | {celda(pagina)} | {celda(elemento)} | {celda(detalle)} | {', '.join(sorted(pantallas))} |")
        (SALIDA / f"resultado_{self.entorno}.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"{self.entorno}: {len(filas)} hallazgos (alta {conteo['alta']}, media {conteo['media']}, baja {conteo['baja']}) → docs/revision_visual/resultado_{self.entorno}.md")
        for nota in self.notas:
            print(" ", nota)
        return conteo["alta"]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    SALIDA.mkdir(parents=True, exist_ok=True)
    revision = Revision(sys.argv[1])
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        revision.revisar_paginas(navegador)
        revision.revisar_foco(navegador)
        revision.revisar_consulta(navegador)
        revision.revisar_exposicion(navegador)
        revision.revisar_enlaces(navegador)
        navegador.close()
    return 1 if revision.informe() else 0


if __name__ == "__main__":
    sys.exit(main())
