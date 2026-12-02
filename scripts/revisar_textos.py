"""Revisión de textos visibles de RFHA-IES: ortografía en español, trato de «usted», términos del glosario y formatos.

    python scripts/revisar_textos.py            # interfaz y mensajes de la API (lo que ve el usuario)
    python scripts/revisar_textos.py --docs     # además README.md y docs/

Extrae las cadenas visibles de HTML (texto, title, placeholder, aria-label, alt), JavaScript (cadenas con palabras),
pasos.json, Python (mensajes HTTPException, descripciones de OpenAPI) y, con --docs, Markdown. Las revisa con un
corrector ortográfico en español (pyspellchecker) más reglas propias: tuteo o voseo (la app trata de «usted»),
términos de España, términos que el glosario reemplaza (docs/GLOSARIO_TERMINOS.md), signos ¿ ¡, formato de hora y
caracteres mal codificados. Las palabras técnicas y nombres propios válidos están en scripts/terminos_permitidos.txt.
Escribe el resultado en docs/revision_visual/textos.md y termina con código 1 si quedan hallazgos en la interfaz.
"""
import ast
import json
import pathlib
import re
import sys
import unicodedata
from html.parser import HTMLParser

from spellchecker import SpellChecker

ROOT = pathlib.Path(__file__).resolve().parent.parent
PERMITIDOS = ROOT / "scripts" / "terminos_permitidos.txt"
SALIDA = ROOT / "docs" / "revision_visual" / "textos.md"

# Tuteo inequívoco en cualquier parte: pronombres de «tú», verbos en segunda persona e imperativos con pronombre pegado.
TUTEO = re.compile(
    r"\b(tu|tus|te|ti|contigo|puedes|tienes|quieres|debes|estás|eres|verás|vas|escribiste|escribas|"
    r"entrégala|entrégalo|déjalo|déjala|asegúrate|guárdala|cópiala|pégala|inténtalo|apruébalas|apruébala|revísalo|dilo)\b", re.IGNORECASE)
# Imperativos de «tú» al inicio de una oración (en la interfaz). En la API se omiten: «Genera el PDF…» describe la función.
TUTEO_INICIO = re.compile(
    r"(?:^|[.:!?¿¡«(]\s*)(Pulsa|Escribe|Revisa|Elige|Ingresa|Abre|Copia|Pega|Selecciona|Intenta|Vuelve|Mira|Recuerda|"
    r"Entra|Espera|Señala|Menciona|Subraya|Termina|Prueba|Cambia|Haz|Sube|Guarda|Solicita)"
    r"(?=\s+(?:el|la|los|las|un|una|unos|unas|tu|tus|su|sus|a|al|aquí|esta|este|estos|que|cada|otra|otro|primero|en|con|«|“|\"))")
VOSEO = re.compile(r"\b(vos|podés|tenés|querés|sabés|hacé|pulsá|escribí|elegí|revisá|ingresá)\b", re.IGNORECASE)
ESPANA = re.compile(r"\b(ordenador(es)?|móvil(es)?|fichero(s)?|pinchar|coger|vale\b(?=[.,!]))", re.IGNORECASE)
GLOSARIO = [  # (patrón, término aceptado)
    (re.compile(r"\bmaterias?\b(?! prima)", re.IGNORECASE), "asignatura(s)"),
    (re.compile(r"\bs[ií]l{1,2}abos?\b", re.IGNORECASE), "syllabus"),
    (re.compile(r"\bconvalidaci[oó]n\b", re.IGNORECASE), "homologación (convalidación es para títulos extranjeros)"),
    (re.compile(r"\bconsentimiento\b", re.IGNORECASE), "autorización (Ley 1581 de 2012)"),
    (re.compile(r"\bcontraseña\b", re.IGNORECASE), "clave"),
    (re.compile(r"\b[Rr]etirada(s)?\b"), "cancelada(s) (para asignaturas; el valor RETIRADA de la API no cambia)"),
]
HORA = re.compile(r"\b\d{1,2}:\d{2}\s?(am|pm|AM|PM|a\.m\.|p\.m\.)(?!\w)")
MOJIBAKE = re.compile("Ã|Â|â€|�")
PALABRA = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")


class Visibles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.textos, self.pila = [], []

    def handle_starttag(self, tag, attrs):
        self.pila.append(tag)
        for nombre, valor in attrs:
            if nombre in ("title", "placeholder", "aria-label", "alt") and valor:
                self.textos.append(valor)
            if tag == "meta" and nombre == "content" and ("name", "description") in attrs:
                self.textos.append(valor)

    def handle_endtag(self, tag):
        while self.pila and self.pila.pop() != tag:
            pass

    def handle_data(self, data):
        if not (set(self.pila) & {"script", "style"}) and data.strip():
            self.textos.append(data.strip())


def cadenas_html(texto):
    parser = Visibles()
    parser.feed(texto)
    return parser.textos


def cadenas_js(texto):
    texto = re.sub(r"^\s*//.*$|/\*.*?\*/", "", texto, flags=re.MULTILINE | re.DOTALL)  # sin comentarios
    resultado = []
    for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`', texto):
        valor = next(g for g in m.groups() if g is not None)
        valor = re.sub(r"\$\{[^}]*\}", "◆", valor)  # lo que se calcula en tiempo de ejecución
        if " " in valor.strip() and len(PALABRA.findall(valor)) >= 2 and not re.match(r"^\s*[#.\[/]|^(GET|POST|PUT|PATCH)\b|[{};]|=>", valor):
            resultado.append(valor)
    return resultado


def cadenas_json(valor):
    if isinstance(valor, str):
        return [valor] if " " in valor else []
    if isinstance(valor, list):
        return [c for v in valor for c in cadenas_json(v)]
    if isinstance(valor, dict):
        return [c for v in valor.values() for c in cadenas_json(v)]
    return []


def cadenas_python(texto):
    arbol = ast.parse(texto)
    resultado = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(nodo):
            resultado.append(ast.get_docstring(nodo))  # se publica en OpenAPI/Swagger
        if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", None) == "HTTPException":
            for k in nodo.keywords:
                if k.arg == "detail":
                    resultado += [c.value for c in ast.walk(k.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
        if isinstance(nodo, ast.keyword) and nodo.arg in ("description", "message", "reason", "notice", "title") and isinstance(nodo.value, ast.Constant) and isinstance(nodo.value.value, str):
            resultado.append(nodo.value.value)
        if isinstance(nodo, ast.Dict):
            for k, v in zip(nodo.keys, nodo.values):
                if isinstance(k, ast.Constant) and k.value in ("message", "notice", "reason", "detail") and isinstance(v, ast.Constant) and isinstance(v.value, str):
                    resultado.append(v.value)
    return resultado


def cadenas_markdown(texto):
    texto = re.sub(r"```.*?```", " ", texto, flags=re.DOTALL)
    texto = re.sub(r"`[^`]*`|https?://\S+|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or " ", texto)
    return [linea for linea in texto.splitlines() if linea.strip()]


def fuentes(con_docs):
    static = ROOT / "src" / "app" / "static"
    expo = ROOT / "src" / "app" / "exposicion" / "static"
    for ruta in sorted(static.glob("*.html")) + [expo / "exposicion.html"]:
        yield "interfaz", ruta, cadenas_html(ruta.read_text(encoding="utf-8"))
    for ruta in sorted(static.glob("*.js")) + [expo / "exposicion.js", expo / "ejemplo.js", expo / "datos.js"]:
        yield "interfaz", ruta, cadenas_js(ruta.read_text(encoding="utf-8"))
    yield "interfaz", expo / "pasos.json", cadenas_json(json.loads((expo / "pasos.json").read_text(encoding="utf-8")))
    for ruta in sorted((ROOT / "src" / "app").rglob("*.py")):
        yield "api", ruta, cadenas_python(ruta.read_text(encoding="utf-8"))
    if con_docs:
        for ruta in [ROOT / "README.md"] + sorted((ROOT / "docs").rglob("*.md")):
            if "revision_visual" not in ruta.parts and ruta.name not in ("GLOSARIO_TERMINOS.md", "REVISION_UI.md"):
                yield "docs", ruta, cadenas_markdown(ruta.read_text(encoding="utf-8"))


def sin_tildes(palabra):
    return unicodedata.normalize("NFKD", palabra).encode("ascii", "ignore").decode()


TILDES_FRECUENTES = {
    "también", "después", "número", "números", "código", "códigos", "página", "páginas", "análisis", "aquí", "allí", "así",
    "además", "válido", "válida", "inválido", "inválida", "último", "última", "único", "única", "crédito", "créditos",
    "académico", "académica", "académicos", "académicas", "electrónico", "técnico", "técnica", "catálogo", "bitácora",
    "réplica", "cédula", "auditoría", "homologación", "módulo", "módulos", "días", "información", "según", "través",
}


class Ortografia:
    """El diccionario en español de pyspellchecker no trae muchas formas conjugadas ni plurales (marca «puede» o «datos»
    como desconocidas), así que solo se marca el error más común y de bajo ruido: la tilde que falta en palabras que
    casi siempre la llevan («informacion» → «información», «codigo» → «código»). El resto se revisa leyendo los textos
    (ver docs/REVISION_UI.md)."""

    def __init__(self, corrector, corpus, permitidos):
        self.corrector, self.permitidos = corrector, permitidos
        conocidas = set(corrector.word_frequency.dictionary) | {p.lower() for p in corpus}
        self.con_tilde = {}
        for palabra in conocidas:
            base = sin_tildes(palabra)
            if base != palabra:
                self.con_tilde.setdefault(base, palabra)
        self.frecuencia = {}
        for palabra in corpus:
            self.frecuencia[palabra.lower()] = self.frecuencia.get(palabra.lower(), 0) + 1

    def revisar(self, texto):
        dudosas = []
        texto = re.sub(r"\S*[_./@=`]\S*", " ", texto)  # identificadores (también `entre comillas invertidas`), rutas, archivos y correos no son palabras
        for palabra in sorted(set(PALABRA.findall(texto))):
            p = palabra.lower()
            if len(p) < 4 or palabra.isupper() or re.search(r"[a-z][A-Z]", palabra) or p in self.permitidos or p in self.corrector:
                continue
            acentuada = self.con_tilde.get(p) if sin_tildes(p) == p else None
            if acentuada and (acentuada.endswith(("ción", "sión", "ciones", "siones")) or acentuada in TILDES_FRECUENTES):
                dudosas.append(f"{palabra} → {acentuada}")
        return dudosas


def revisar(texto, ortografia, area):
    hallazgos = []
    dudosas = ortografia.revisar(texto)
    if dudosas:
        hallazgos.append(("ortografía", ", ".join(dudosas)))
    reglas = [("tuteo", TUTEO), ("voseo", VOSEO), ("término de España", ESPANA), ("hora", HORA), ("codificación", MOJIBAKE)]
    if area == "interfaz":
        reglas.append(("tuteo", TUTEO_INICIO))
    for regla, patron in reglas:
        encontrados = sorted({m.group(0) for m in patron.finditer(texto)})
        if encontrados:
            hallazgos.append((regla, ", ".join(encontrados)))
    for patron, aceptado in GLOSARIO:
        encontrados = sorted({m.group(0) for m in patron.finditer(texto)})
        if encontrados:
            hallazgos.append(("glosario", f"{', '.join(encontrados)} → {aceptado}"))
    for oracion in re.split(r"(?<=[.?!])\s+", texto):
        if "?" in oracion and "¿" not in oracion:
            hallazgos.append(("signos", f"falta «¿»: {oracion[:60]}"))
        if "!" in oracion and "¡" not in oracion and not re.search(r"!=|!\w", oracion):
            hallazgos.append(("signos", f"falta «¡»: {oracion[:60]}"))
    if re.search(r"\S  +\S", texto):
        hallazgos.append(("espacios", "espacio doble"))
    return hallazgos


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    con_docs = "--docs" in sys.argv
    corrector = SpellChecker(language="es")
    permitidos = {
        linea.strip().lower() for linea in PERMITIDOS.read_text(encoding="utf-8").splitlines() if linea.strip() and not linea.startswith("#")
    }
    textos = list(fuentes(con_docs))
    ortografia = Ortografia(corrector, [p for _, _, cadenas in textos for c in cadenas for p in PALABRA.findall(c)], permitidos)
    filas, por_area = [], {"interfaz": 0, "api": 0, "docs": 0}
    for area, ruta, cadenas in textos:
        for cadena in cadenas:
            for regla, detalle in revisar(cadena, ortografia, area):
                filas.append((area, ruta.relative_to(ROOT).as_posix(), regla, detalle, cadena.strip().replace("\n", " ")[:90]))
                por_area[area] += 1
    unicas = sorted(set(filas))
    lineas = [
        "# Revisión automática de textos", "",
        f"Hallazgos: interfaz {por_area['interfaz']}, API {por_area['api']}" + (f", documentación {por_area['docs']}" if con_docs else "") + ".", "",
        "| Área | Archivo | Regla | Detalle | Texto |", "|---|---|---|---|---|",
        *[f"| {a} | {r} | {g} | {d.replace('|', '/')} | {t.replace('|', '/')} |" for a, r, g, d, t in unicas],
    ]
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"interfaz {por_area['interfaz']}, api {por_area['api']}" + (f", docs {por_area['docs']}" if con_docs else "") + f" → {SALIDA.relative_to(ROOT)}")
    return 1 if por_area["interfaz"] or por_area["api"] else 0


if __name__ == "__main__":
    sys.exit(main())
