"""Tests del sistema de diseño: recursos locales, fuentes, contraste de los tokens y apariencia en config.

Las tablas `cmap` de las fuentes se leen del WOFF con la biblioteca estándar (zlib): sin
dependencias nuevas.
"""

from __future__ import annotations

import json
import re
import struct
import zlib
from pathlib import Path

import pytest

from panel_diario import config
from panel_diario.settings import esquema

UI = Path(__file__).resolve().parents[2] / "src" / "panel_diario" / "ui"
TEMA = UI / "common" / "tema.css"
FUENTES = UI / "common" / "fuentes"
HOJAS = sorted(UI.rglob("*.css"))
PAGINAS = sorted(UI.rglob("*.html"))
SCRIPTS = sorted(UI.rglob("*.js"))

# Las licencias de cada fuente, junto a ella
LICENCIAS = {"newsreader": "OFL-Newsreader.txt", "plexmono": "OFL-IBMPlexMono.txt"}
# Símbolos de botones y enlaces que salen con la fuente de símbolos de Windows
SIMBOLOS_DE_WINDOWS = set("⚙⟳✕⚠↗")


# ---------------------------------------------------------------------------
# Sin recursos de fuera
# ---------------------------------------------------------------------------

# Cargar algo de la red desde una página: <link href>, <script src>, <img src>, url(), @import o fetch()
RECURSO_REMOTO = re.compile(
    r"""(?<![\w-])(?:src|href)\s*=\s*["'`]?\s*(?:https?:)?//"""
    r"""|url\(\s*["']?\s*(?:https?:)?//"""
    r"""|@import"""
    r"""|fetch\(\s*["'`]https?:""",
    re.IGNORECASE,
)


@pytest.mark.parametrize("fichero", HOJAS + PAGINAS + SCRIPTS, ids=lambda p: p.relative_to(UI).as_posix())
def test_ninguna_pagina_carga_recursos_de_fuera(fichero: Path) -> None:
    """Los enlaces que se abren en el navegador (data-url, constantes) sí pueden ser https."""
    assert not RECURSO_REMOTO.findall(fichero.read_text(encoding="utf-8"))


def test_las_tres_paginas_enlazan_el_tema_y_la_apariencia() -> None:
    for pagina in ("panel/index.html", "pill/ficha.html", "settings/ajustes.html"):
        html = (UI / pagina).read_text(encoding="utf-8")
        tema = html.index('href="../common/tema.css"')
        propia = re.search(r'<link rel="stylesheet" href="(?!\.\./common/)[^"]+\.css">', html)
        assert propia and tema < propia.start(), f"{pagina}: tema.css antes de la hoja propia"
        assert '<script src="../common/apariencia.js"></script>' in html, pagina


HOJAS_DE_LAS_SUPERFICIES = [h for h in HOJAS if h != TEMA]


def test_las_hojas_de_las_superficies_son_las_tres() -> None:
    assert [h.relative_to(UI).as_posix() for h in HOJAS_DE_LAS_SUPERFICIES] == [
        "panel/panel.css",
        "pill/pill.css",
        "settings/ajustes.css",
    ]


@pytest.mark.parametrize("hoja", HOJAS_DE_LAS_SUPERFICIES, ids=lambda p: p.name)
def test_ningun_color_hexadecimal_fuera_de_tema_css(hoja: Path) -> None:
    """Los colores se escriben una sola vez, en tema.css; las hojas de las superficies solo usan var(--…)."""
    css = re.sub(r"/\*.*?\*/", "", hoja.read_text(encoding="utf-8"), flags=re.S)
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", css) == []
    assert re.findall(r"\b(?:rgba?|hsla?|light-dark)\(", css) == []


def test_las_urls_de_las_hojas_son_ficheros_que_existen() -> None:
    for hoja in HOJAS:
        for url in re.findall(r"""url\(\s*["']?([^"')]+)""", hoja.read_text(encoding="utf-8")):
            assert (hoja.parent / url).is_file(), f"{hoja.name}: {url}"


# ---------------------------------------------------------------------------
# Fuentes: licencia, tamaño y cobertura
# ---------------------------------------------------------------------------


def test_cada_fuente_lleva_su_licencia_ofl_y_suman_como_mucho_1_mb() -> None:
    woffs = sorted(FUENTES.glob("*.woff"))
    assert len(woffs) == 4
    for w in woffs:
        licencia = FUENTES / next(v for k, v in LICENCIAS.items() if w.name.startswith(k))
        assert "SIL OPEN FONT LICENSE Version 1.1" in licencia.read_text(encoding="utf-8"), w.name
    assert sum(w.stat().st_size for w in woffs) <= 1024 * 1024


def _tablas_woff(ruta: Path) -> dict[str, bytes]:
    """Las tablas de un WOFF 1.0, descomprimidas (cada una va en zlib si así ocupa menos)."""
    b = ruta.read_bytes()
    assert b[:4] == b"wOFF", ruta.name
    (n,) = struct.unpack(">H", b[12:14])
    tablas = {}
    for i in range(n):
        tag, off, comprimida, original, _ = struct.unpack(">4sIIII", b[44 + 20 * i : 64 + 20 * i])
        datos = b[off : off + comprimida]
        tablas[tag.decode("latin-1")] = zlib.decompress(datos) if comprimida < original else datos
    return tablas


def _cmap(ruta: Path) -> set[int]:
    """Los puntos de código con glifo: subtablas de formato 4 (BMP) y 12 (completo)."""
    c = _tablas_woff(ruta)["cmap"]
    (n,) = struct.unpack(">H", c[2:4])
    puntos: set[int] = set()
    for i in range(n):
        off = struct.unpack(">I", c[8 + 8 * i : 12 + 8 * i])[0]
        (formato,) = struct.unpack(">H", c[off : off + 2])
        if formato == 4:
            (dos_seg,) = struct.unpack(">H", c[off + 6 : off + 8])
            segs = dos_seg // 2
            fines = struct.unpack(f">{segs}H", c[off + 14 : off + 14 + dos_seg])
            inicios = struct.unpack(f">{segs}H", c[off + 16 + dos_seg : off + 16 + 2 * dos_seg])
            puntos.update(p for a, z in zip(inicios, fines, strict=True) if a != 0xFFFF for p in range(a, z + 1))
        elif formato == 12:
            (grupos,) = struct.unpack(">I", c[off + 12 : off + 16])
            for g in range(grupos):
                a, z, _ = struct.unpack(">III", c[off + 16 + 12 * g : off + 28 + 12 * g])
                puntos.update(range(a, z + 1))
    return puntos


def _rango_unicode(texto: str) -> set[int] | None:
    """unicode-range de un @font-face («U+2190-2193, U+2713»), o None si no lo tiene (todo)."""
    if not (m := re.search(r"unicode-range:\s*([^;]+);", texto)):
        return None
    puntos: set[int] = set()
    for parte in m.group(1).split(","):
        a, _, z = parte.strip().removeprefix("U+").partition("-")
        puntos.update(range(int(a, 16), int(z or a, 16) + 1))
    return puntos


def _cobertura_de_familias() -> dict[tuple[str, str], set[int]]:
    """(familia, estilo) → caracteres que cubren sus @font-face de tema.css, con su unicode-range."""
    cobertura: dict[tuple[str, str], set[int]] = {}
    for cara in re.findall(r"@font-face\s*\{([^}]*)\}", TEMA.read_text(encoding="utf-8")):
        familia = re.search(r'font-family:\s*"([^"]+)"', cara)
        fichero = re.search(r'url\("([^"]+)"\)', cara)
        estilo = re.search(r"font-style:\s*(\w+)", cara)
        assert familia and fichero and estilo, cara
        puntos = _cmap(TEMA.parent / fichero.group(1))
        if (rango := _rango_unicode(cara)) is not None:
            puntos &= rango
        cobertura.setdefault((familia.group(1), estilo.group(1)), set()).update(puntos)
    return cobertura


def _caracteres_de_la_interfaz() -> set[str]:
    chars: set[str] = set()
    for idioma in ("ca", "es", "en"):
        for texto in json.loads((UI / "i18n" / f"{idioma}.json").read_text(encoding="utf-8")).values():
            chars.update(texto)
    return chars - {"\n"}


def test_la_serif_cubre_todos_los_textos_de_la_interfaz() -> None:
    """La redonda y la cursiva, con todo lo de ca, es y en (l·l, ç, ñ, «», −…), salvo los
    símbolos que salen con la fuente de Windows."""
    cobertura = _cobertura_de_familias()
    necesarios = {ord(c) for c in _caracteres_de_la_interfaz() - SIMBOLOS_DE_WINDOWS}
    assert {ord(c) for c in "·çñ«»"} <= necesarios  # los textos sí los usan: el test no pasa en vacío
    for estilo in ("normal", "italic"):
        faltan = sorted(chr(p) for p in necesarios - cobertura[("Newsreader", estilo)])
        assert faltan == [], estilo


def test_la_mono_cubre_las_cifras_y_los_signos_de_los_datos() -> None:
    datos = {ord(c) for c in "0123456789.,:;%°+−-\u2013/()€$£ ·×▲▼"} - {ord("▲"), ord("▼")}  # ▲▼ se dibujan
    datos |= set(range(0x20, 0x7F))
    assert datos - _cobertura_de_familias()[("IBM Plex Mono", "normal")] == set()


def test_las_familias_tienen_reserva_de_sistema() -> None:
    """Si una fuente no carga, la de sistema equivalente; sin texto invisible (swap)."""
    css = TEMA.read_text(encoding="utf-8")
    assert re.search(r'--serif:\s*"Newsreader",[^;]*\bserif;', css)
    assert re.search(r'--mono:\s*"IBM Plex Mono",[^;]*\bmonospace;', css)
    caras = re.findall(r"@font-face\s*\{([^}]*)\}", css)
    assert caras and all("font-display: swap" in c for c in caras)


# ---------------------------------------------------------------------------
# Contraste de los tokens en los dos temas y con los cinco acentos
# ---------------------------------------------------------------------------


def _bloque(selector: str) -> str:
    css = TEMA.read_text(encoding="utf-8")
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, selector
    return m.group(1)


def _tokens(bloque: str) -> dict[str, tuple[str, str]]:
    """--token → (claro, oscuro): light-dark(a, b), o el mismo hex en los dos temas."""
    tokens = {}
    for nombre, valor in re.findall(r"(--[\w-]+):\s*([^;]+);", bloque):
        if m := re.fullmatch(r"light-dark\((#[0-9A-Fa-f]{6}),\s*(#[0-9A-Fa-f]{6})\)", valor.strip()):
            tokens[nombre] = (m.group(1), m.group(2))
        elif re.fullmatch(r"#[0-9A-Fa-f]{6}", valor.strip()):
            tokens[nombre] = (valor.strip(), valor.strip())
    return tokens


def _luminancia(hex_: str) -> float:
    def canal(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex_[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


RAIZ = _tokens(_bloque(":root"))
ACENTOS = {"azul": RAIZ["--accent"]} | {
    a: _tokens(_bloque(f':root[data-acento="{a}"]'))["--accent"] for a in config.APARIENCIA["acento"][1:]
}
TEMAS = {"claro": 0, "oscuro": 1}


def test_la_paleta_es_la_de_6_1_0() -> None:
    """Los valores de tema.css son la paleta de 6.1.0 (revisión 6.2.1)."""
    assert RAIZ["--bg"] == ("#F3F5F8", "#0F1419") and RAIZ["--panel"] == ("#FFFFFF", "#171E26")
    assert RAIZ["--text"] == ("#15202B", "#E8EDF2") and RAIZ["--accent"] == ("#1F6FAE", "#5FB3E8")
    assert RAIZ["--up"] == ("#0F7C4D", "#3CCF8E") and RAIZ["--down"] == ("#D22C2C", "#FF6B6B")


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("fondo", ["--panel", "--bg", "--panel-2"])
@pytest.mark.parametrize("token", ["--text", "--muted", "--up", "--down"])
def test_texto_y_sube_baja_cumplen_aa(tema: str, fondo: str, token: str) -> None:
    """Texto ≥ 4,5:1. Sube y baja también son texto (las variaciones), no solo trazo."""
    i = TEMAS[tema]
    assert contraste(RAIZ[token][i], RAIZ[fondo][i]) >= 4.5


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("acento", config.APARIENCIA["acento"])
def test_cada_acento_cumple_aa_sobre_tarjeta_y_fondo(tema: str, acento: str) -> None:
    """≥ 4,5:1 sobre la tarjeta y el fondo; y el texto del botón principal sobre el acento."""
    i = TEMAS[tema]
    color = ACENTOS[acento][i]
    assert contraste(color, RAIZ["--panel"][i]) >= 4.5
    assert contraste(color, RAIZ["--bg"][i]) >= 4.5
    assert contraste(RAIZ["--sobre-acento"][i], color) >= 4.5


def test_cada_acento_tiene_su_muestra_en_ajustes() -> None:
    for acento, valor in ACENTOS.items():
        assert _tokens(_bloque(f'.muestra-acento[data-acento="{acento}"]'))["--accent"] == valor


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("nivel", range(1, 7))
def test_los_niveles_de_los_graficos_se_ven_sobre_la_tarjeta(tema: str, nivel: int) -> None:
    """Trazos y barras de gráficos ≥ 3:1."""
    i = TEMAS[tema]
    assert contraste(RAIZ[f"--nivel-{nivel}"][i], RAIZ["--panel"][i]) >= 3


@pytest.mark.parametrize(
    ("fondo", "texto"),
    [("--amarillo", "--sobre-aviso"), ("--naranja", "--sobre-aviso"), ("--rojo", "--sobre-aviso-rojo")],
)
def test_el_texto_de_los_avisos_se_lee_sobre_su_nivel(fondo: str, texto: str) -> None:
    assert contraste(RAIZ[texto][0], RAIZ[fondo][0]) >= 4.5


def test_la_densidad_compacta_no_baja_de_11_px() -> None:
    """Ningún tamaño de texto por debajo de 11 px, tampoco en compacto."""
    for bloque in (_bloque(":root"), _bloque(':root[data-densidad="compacta"]')):
        tamanos = [float(v) for v in re.findall(r"--t-\w+:\s*([\d.]+)px", bloque)]
        assert tamanos and min(tamanos) >= 11


# ---------------------------------------------------------------------------
# Tema, acento y densidad en config.json y en Ajustes
# ---------------------------------------------------------------------------


def test_los_ids_son_los_mismos_en_python_js_y_css() -> None:
    js = (UI / "common" / "apariencia.js").read_text(encoding="utf-8")
    for clave, valores in config.APARIENCIA.items():
        m = re.search(rf"{clave}: \[([^\]]*)\]", js)
        assert m and re.findall(r'"(\w+)"', m.group(1)) == list(valores), clave
        assert re.search(rf'{clave}: "{valores[0]}"', js), f"defecto de {clave}"
    css = TEMA.read_text(encoding="utf-8")
    assert all(f'[data-tema="{t}"]' in css for t in config.APARIENCIA["tema"][1:])
    assert f'[data-densidad="{config.APARIENCIA["densidad"][1]}"]' in css


def test_los_valores_por_defecto() -> None:
    defectos = config.defaults()
    assert (defectos["tema"], defectos["acento"], defectos["densidad"]) == ("auto", "azul", "comoda")
    assert config.apariencia({}) == {"tema": "auto", "acento": "azul", "densidad": "comoda"}


def test_un_config_de_6_1_carga_con_la_apariencia_por_defecto_sin_reescribirse(tmp_path: Path) -> None:
    """Sin migración ni cambio de versión de formato."""
    ruta = tmp_path / "config.json"
    ruta.write_text(
        json.dumps({"config_version": config.migraciones.VERSION_FORMATO, "idioma": "ca", "actualizar_minutos": 30}),
        encoding="utf-8",
    )
    antes = ruta.read_bytes()
    cfg = config.cargar_config(ruta)
    assert ruta.read_bytes() == antes and not list(tmp_path.glob("*.bak"))
    assert "tema" not in cfg
    assert [config.valor(cfg, k) for k in ("tema", "acento", "densidad")] == ["auto", "azul", "comoda"]


@pytest.mark.parametrize(
    ("clave", "valor"),
    [("tema", "rosa"), ("acento", "fucsia"), ("densidad", "apretada"), ("tema", None), ("acento", 3)],
)
def test_un_valor_que_no_existe_cae_al_de_por_defecto_y_ajustes_lo_marca(clave: str, valor: object) -> None:
    elegido = {"tema": "oscuro", "acento": "ocre", "densidad": "compacta"}
    ap = config.apariencia({**elegido, clave: valor})
    assert ap == {**elegido, clave: config.APARIENCIA[clave][0]}
    cfg = {**config.cargar_config(config.EJEMPLO, escribir_migracion=False), "idioma": "ca", clave: valor}
    assert esquema.preparar(cfg)[1][clave]["clave"] == "ajustes.error.opcion"


def test_ajustes_ofrece_los_tres_en_general_y_el_acento_con_muestras() -> None:
    general = {c["ruta"]: c for c in next(g for g in esquema.esquema()["grupos"] if g["id"] == "general")["campos"]}
    for clave, valores in config.APARIENCIA.items():
        assert general[clave]["tipo"] == "opcion"
        assert [o["valor"] for o in general[clave]["opciones"]] == list(valores)
    assert all(o["muestra"] == o["valor"] for o in general["acento"]["opciones"])
    assert not any("muestra" in o for o in general["tema"]["opciones"] + general["densidad"]["opciones"])
