"""Ningún texto visible fijo en el código de la interfaz: todos pasan por t() o data-t (spec 002, RF-11).

Un lexer mínimo de JS separa las cadenas ("...", '...') y el texto de las plantillas (`...`, sin
sus ${...}); después:
- en las plantillas y los .html, el texto entre etiquetas y los atributos visibles (title,
  placeholder, alt, aria-label) no pueden llevar palabras;
- las cadenas que parecen frases (dos palabras, o letras con acento) tampoco, salvo las claves de
  t(), los selectores y los mensajes de consola;
- en la bandeja, las etiquetas de su menú.
"""

import re
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "src" / "panel_diario" / "ui"
FICHEROS_JS = sorted([*UI.glob("common/*.js"), *UI.glob("panel/*.js"), *UI.glob("panel/sections/*.js"),
                      *UI.glob("pill/*.js"), *UI.glob("settings/*.js"), *UI.glob("settings/widgets/*.js")])  # fmt: skip
FICHEROS_HTML = sorted([*UI.glob("panel/*.html"), *UI.glob("pill/*.html"), *UI.glob("settings/*.html")])
BANDEJA = UI.parent / "desktop" / "bandeja.py"

# Lo que puede salir tal cual en cualquier idioma: unidades, símbolos y nombres propios
PERMITIDAS = {"km", "vs", "h", "Panel Diario", "Open-Meteo", "Red Eléctrica", "Yahoo Finance"}
LETRAS = re.compile(r"[A-Za-zÀ-ÿ·]{2,}")
HUECO = "\x00"  # donde iba un ${...}
ATRIBUTO = re.compile(r'(?<![\w-])(?:title|placeholder|alt|aria-label)="([^"]*)"')
# Antes de una cadena que no es texto visible: claves de t(), selectores, consola
NO_VISIBLE = re.compile(
    r"(\b(t|t\.existe|console\.\w+|querySelector(All)?|closest|getElementById|matches|classList\.\w+)\("
    r"|className\s*=)\s*$"
)


def lexer(codigo: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(cadenas y plantillas, con HUECO en cada ${...}; cada una con lo que lleva delante)."""
    cadenas: list[tuple[str, str]] = []
    plantillas: list[tuple[str, str]] = []
    i, n = 0, len(codigo)
    pila: list[list[str]] = []  # plantillas abiertas: sus trozos de texto
    contextos: list[str] = []  # lo que lleva delante cada plantilla abierta
    llaves: list[int] = []  # profundidad de { dentro de cada ${ abierto
    ultimo = ""  # último carácter significativo fuera de cadenas (para distinguir / de división)

    def plantilla(j: int) -> int:
        """Lee texto de plantilla desde j hasta ` o ${; devuelve dónde sigue."""
        trozo = []
        while j < n:
            c = codigo[j]
            if c == "\\":
                trozo.append(codigo[j : j + 2])
                j += 2
            elif c == "`":
                pila[-1].append("".join(trozo))
                plantillas.append((HUECO.join(pila.pop()), contextos.pop()))
                return j + 1
            elif codigo.startswith("${", j):
                pila[-1].append("".join(trozo))
                llaves.append(0)
                return j + 2
            else:
                trozo.append(c)
                j += 1
        return j

    while i < n:
        c = codigo[i]
        if codigo.startswith("//", i):
            i = codigo.find("\n", i) if "\n" in codigo[i:] else n
        elif codigo.startswith("/*", i):
            i = codigo.index("*/", i) + 2
        elif c in "\"'":
            j = i + 1
            while codigo[j] != c:
                j += 2 if codigo[j] == "\\" else 1
            cadenas.append((codigo[i + 1 : j], codigo[max(0, i - 30) : i]))
            i, ultimo = j + 1, "a"
        elif c == "`":
            pila.append([])
            contextos.append(codigo[max(0, i - 30) : i])
            i = plantilla(i + 1)
        elif c == "/" and (ultimo in "(,=:[!&|?{};+" or ultimo == ""):
            j = i + 1  # literal de regex: hasta la / que lo cierra (fuera de [...])
            clase = False
            while codigo[j] != "/" or clase:
                clase = (clase or codigo[j] == "[") and codigo[j] != "]"
                j += 2 if codigo[j] == "\\" else 1
            i, ultimo = j + 1, "a"
        elif c == "{" and llaves:
            llaves[-1] += 1
            i, ultimo = i + 1, c
        elif c == "}" and llaves:
            if llaves[-1] == 0:
                llaves.pop()
                i = plantilla(i + 1)  # vuelve al texto de la plantilla
            else:
                llaves[-1] -= 1
                i, ultimo = i + 1, c
        else:
            if not c.isspace():
                ultimo = c
            i += 1
    return cadenas, plantillas


def _palabras(texto: str) -> list[str]:
    """Trozos de texto visible con palabras que no están permitidas."""
    texto = re.sub(r"&\w+;|&#\d+;", " ", texto)
    trozos = [p.strip() for p in texto.split(HUECO)]
    # Rutas y extensiones ("sections/", ".js") no son texto
    return [p for p in trozos if LETRAS.search(p) and p not in PERMITIDAS and not re.search(r"/|^\.\w+$", p)]


def _de_html(html: str) -> list[str]:
    """Atributos visibles y texto entre etiquetas con palabras."""
    malos = [a for a in ATRIBUTO.findall(html) if _palabras(a)]
    sin_etiquetas = re.sub(r"<[^<>]*>", HUECO, html)
    return malos + [p for trozo in sin_etiquetas.split(HUECO) for p in _palabras(trozo)]


def _parece_frase(s: str) -> bool:
    if not LETRAS.search(s) or s.strip() in PERMITIDAS:
        return False
    if re.search(r"[\[\]#=:/(){}<>$]|^[\w.-]+$|var\(", s):
        return False  # selectores, CSS, URLs, claves de texto, ids
    return len(LETRAS.findall(s)) >= 2 or bool(re.search(r"[À-ÿ·]", s))


def sueltas_js(codigo: str) -> list[str]:
    cadenas, plantillas = lexer(codigo)
    malas = [s for s, antes in cadenas if not NO_VISIBLE.search(antes) and _parece_frase(s)]
    return malas + [m for p, antes in plantillas if not NO_VISIBLE.search(antes) for m in _de_html(p)]


@pytest.mark.parametrize("fichero", FICHEROS_JS, ids=lambda p: str(p.relative_to(UI)))
def test_js_sin_textos_fijos(fichero: Path) -> None:
    assert sueltas_js(fichero.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("fichero", FICHEROS_HTML, ids=lambda p: str(p.relative_to(UI)))
def test_html_sin_textos_fijos(fichero: Path) -> None:
    html = re.sub(r"<!--.*?-->|<title>.*?</title>", "", fichero.read_text(encoding="utf-8"), flags=re.S)
    assert _de_html(html) == []


def test_menu_de_la_bandeja_traducido() -> None:
    assert re.findall(r'MenuItem\(\s*"[^"]*"', BANDEJA.read_text(encoding="utf-8")) == []


def test_el_test_encuentra_textos_fijos() -> None:
    """El propio test: un pintor con textos fijos tiene que fallar, y uno con t() no."""
    malo = (
        'el.innerHTML = `<h3>Preu ${x > 0 ? `<b>${t("a.b", { n: 1 })}</b>` : ""} de la llum</h3>`;\n'
        'const s = error ? "Dada desactualitzada" : t("pie.ok");\n'
        "const r = /[&<>\"']/g; // «comentari» que no compta\n"
        'const k = `<div title="Tanca">${y}</div>`;\n'
    )
    assert sueltas_js(malo) == ["Dada desactualitzada", "Preu", "de la llum", "Tanca"]
    bueno = 'el.innerHTML = `<h3>📈 ${esc(t("borsa.titulo"))}</h3><span class="nom ${c}">${x} km</span>`;'
    assert sueltas_js(bueno) == []
