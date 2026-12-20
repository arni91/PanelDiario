"""Tests del diseño del panel: panel.css solo con tokens de tema.css, títulos sin emoji,
gráficos con tokens, variaciones con signo y ▲/▼, la hora de ahora marcada con forma y la densidad compacta
sin textos de menos de 11 px ni botones de menos de 24 px."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from panel_diario import demo
from tests.ui.hojas import TEMA, declaraciones, px, tamanos_de_texto
from tests.ui.hojas import reglas as _reglas
from tests.ui.pintores import UI, pintar, requiere_node, texto

PANEL = UI / "panel"
CSS = (PANEL / "panel.css").read_text(encoding="utf-8")
JS_DEL_PANEL = sorted(PANEL.rglob("*.js")) + [PANEL / "index.html"]

# Emoji y pictogramas (los de los títulos de la 6.1: 📈 🏢 ⚡ ⛽ 🌿 ⚠️…), con el selector de variante
EMOJI = re.compile("[\U0001f000-\U0001faff☀-➿️]")
SECCIONES = ["avisos", "tiempo", "aire", "agenda", "plans", "llum", "carburants", "indices", "acciones", "etf",
             "cripto", "esports", "noticias"]  # fmt: skip


def _declaraciones(propiedad: str) -> list[tuple[str, str]]:
    """(selector, valor) de cada declaración de esa propiedad en panel.css."""
    return declaraciones(CSS, propiedad)


# ---------------------------------------------------------------------------
# Solo tokens
# ---------------------------------------------------------------------------


def test_panel_css_no_fija_colores_familias_ni_radios_propios() -> None:
    sin_comentarios = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", sin_comentarios)
    assert not re.findall(r"\b(?:rgba?|hsla?|light-dark)\(", sin_comentarios)
    assert ":root" not in sin_comentarios  # la paleta vieja (--bg: #0f1419…) ya no se redefine aquí
    assert "prefers-color-scheme" not in sin_comentarios  # el tema lo decide tema.css
    for sel, valor in _declaraciones("font-family"):
        assert valor == "var(--sans)", sel
    assert [v for _, v in _declaraciones("font")] == ["inherit"]  # el atajo font, solo para heredar
    for sel, valor in _declaraciones("border-radius"):
        assert valor in ("var(--radius)", "var(--radio-control)"), sel


@pytest.mark.parametrize("fichero", JS_DEL_PANEL, ids=lambda p: p.relative_to(PANEL).as_posix())
def test_los_pintores_no_fijan_colores(fichero: Path) -> None:
    """Los colores de nivel (aire, luz, caídas) son var(--nivel-*) de tema.css, no hex."""
    codigo = re.sub(r"//[^\n]*", "", fichero.read_text(encoding="utf-8"))
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b(?![\w-])", codigo.replace("&#", "")), fichero.name
    assert not re.findall(r"\b(?:rgba?|hsla?)\(", codigo), fichero.name


def test_los_colores_que_usa_el_panel_existen_en_tema_css() -> None:
    usados = set(re.findall(r"var\((--[\w-]+)\)", CSS))
    for f in JS_DEL_PANEL:
        usados |= set(re.findall(r"var\((--[\w-]+)\)", f.read_text(encoding="utf-8")))
    definidos = set(re.findall(r"(--[\w-]+)\s*:", TEMA))
    assert usados <= definidos


def test_seccion_sin_caja_con_filete_fino() -> None:
    """Sin caja ni fondo: un filete fino debajo de cada sección y el título sin adornos."""
    reglas = dict(_reglas(CSS))
    tarjeta = next(c for s, c in _reglas(CSS) if s == ".card" and "padding" in c)
    assert "border-bottom: var(--filete) solid var(--line)" in tarjeta and "background: none" in tarjeta
    assert "border-radius: var(--radius)" in tarjeta and "border-top" not in tarjeta
    assert ".card h3::before" not in reglas


# ---------------------------------------------------------------------------
# Títulos sin emoji, con todas las secciones pintadas con los datos de la demo
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def datos_demo() -> dict[str, Any]:
    return demo.cargar(datetime.now().astimezone())


def _D(d: dict[str, Any]) -> dict[str, Any]:
    ahora = datetime.fromtimestamp(d["ahora"]).astimezone()
    return {"ahora": d["ahora"], "hoy": ahora.date().isoformat(), "pestanas": d["pestanas"]}


@requiere_node
@pytest.mark.parametrize("id_", SECCIONES)
def test_ningun_titulo_de_seccion_lleva_emoji(id_: str, datos_demo: dict[str, Any]) -> None:
    html = pintar(id_, datos_demo["secciones"][id_], D=_D(datos_demo))["html"]
    titulos = re.findall(r"<h3>(.*?)</h3>", html, re.S)
    assert titulos, id_
    for titulo in titulos:
        assert not EMOJI.search(texto(titulo)), (id_, texto(titulo))


def test_el_html_del_panel_no_lleva_emoji_en_los_titulos() -> None:
    html = (PANEL / "index.html").read_text(encoding="utf-8")
    assert not any(EMOJI.search(h) for h in re.findall(r"<h3>(.*?)</h3>", html, re.S))


# ---------------------------------------------------------------------------
# Variaciones con signo y ▲/▼ dibujados
# ---------------------------------------------------------------------------


def _valor(cambio: float | None) -> dict[str, Any]:
    return {"simbolo": "EXA", "nombre": "Exemple", "propio": True, "tradingview": "", "precio": 10.0,
            "moneda": "EUR", "cambio_pct": cambio, "hora": "2026-12-04T17:35", "serie": [9, 10]}  # fmt: skip


@requiere_node
@pytest.mark.parametrize(
    ("cambio", "clase", "signo"),
    [(1.25, "puja marca-sube", "+1,25 %"), (-0.5, "baixa marca-baja", "-0,50 %")],
)
def test_cada_variacion_lleva_signo_y_marca(cambio: float, clase: str, signo: str) -> None:
    html = pintar("indices", {"valores": [_valor(cambio)], "del_dia": []})["html"]
    m = re.search(r'<span class="canvi ([^"]*)">([^<]*)</span>', html)
    assert m and m.group(1) == clase and m.group(2) == signo


@requiere_node
def test_sin_variacion_no_hay_marca() -> None:
    html = pintar("indices", {"valores": [_valor(0)], "del_dia": []})["html"]
    assert "marca-" not in html


def test_las_marcas_son_triangulos_dibujados() -> None:
    """Ninguna fuente tiene ▲▼: son ::before con clip-path del color del texto (tema.css)."""
    for marca in ("sube", "baja"):
        assert re.search(rf"\.marca-{marca}::before \{{ clip-path: polygon\(", TEMA)
    assert "background: currentColor" in TEMA
    contenidos = "".join(v for _, v in _declaraciones("content"))
    assert not set("▲▼▾▸") & set(contenidos)  # tampoco la flecha de plegar: triángulos con clip-path


# ---------------------------------------------------------------------------
# La hora de ahora: con forma, no solo con color; gráficos con tokens
# ---------------------------------------------------------------------------


@requiere_node
def test_la_hora_de_ahora_de_la_lluvia_lleva_contorno(datos_demo: dict[str, Any]) -> None:
    html = pintar("tiempo", datos_demo["secciones"]["tiempo"], D=_D(datos_demo))["html"]
    assert len(re.findall(r'class="hora ahora"', html)) == 1
    reglas = dict(_reglas(CSS))
    assert "outline: var(--filete) solid var(--text)" in reglas[".hora.ahora"]
    assert "background: var(--accent)" in reglas[".hora.ahora .barra div"]
    assert "opacity" not in html  # las horas sin lluvia, con su clase (filete), no transparentes


@requiere_node
def test_la_hora_de_ahora_de_la_luz_lleva_contorno(datos_demo: dict[str, Any]) -> None:
    html = pintar("llum", datos_demo["secciones"]["llum"], D=_D(datos_demo))["html"]
    assert len(re.findall(r'<div class="ara"', html)) == 1
    assert "outline:" in dict(_reglas(CSS))[".llum-barres div.ara"]
    assert set(re.findall(r"background:(var\(--[\w-]+\))", html)) <= {f"var(--nivel-{n})" for n in (1, 3, 5)}


@requiere_node
@pytest.mark.parametrize("id_", ["aire", "llum"])
def test_los_niveles_salen_de_la_escala_de_tema_css(id_: str, datos_demo: dict[str, Any]) -> None:
    html = pintar(id_, datos_demo["secciones"][id_], D=_D(datos_demo))["html"]
    colores = re.findall(r"(?:color|background):\s*(var\(--[\w-]+\))", html)
    assert colores and all(re.fullmatch(r"var\(--nivel-[1-6]\)", c) for c in colores), colores


@requiere_node
def test_los_niveles_de_las_caidas_salen_de_la_escala_de_tema_css(datos_demo: dict[str, Any]) -> None:
    # Las caídas, dentro de la tarjeta de ETF: solo se miran sus bloques
    seguido = datos_demo["secciones"]["drawdown"]["valores"][0]["ticker"]
    D = _D(datos_demo) | {"secciones": datos_demo["secciones"], "caidas_reparto": {"etf": [seguido]}}
    html = pintar("etf", datos_demo["secciones"]["etf"], D=D)["html"]
    html = html[html.index('class="caidas"') :]
    colores = re.findall(r"(?:color|background):\s*(var\(--[\w-]+\))", html)
    assert colores and all(re.fullmatch(r"var\(--nivel-[1-6]\)", c) for c in colores), colores


def test_minigraficos_de_barras_con_la_ultima_en_acento() -> None:
    reglas = dict(_reglas(CSS))
    assert "color: var(--accent)" in reglas[".mini i:last-child"]
    assert "background: currentColor" in reglas[".mini i"]


# ---------------------------------------------------------------------------
# Densidad compacta medida: textos ≥ 11 px y botones ≥ 24 px
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("densidad", ["comoda", "compacta"])
def test_ningun_texto_del_panel_baja_de_11_px(densidad: str) -> None:
    tokens = tamanos_de_texto(densidad)
    tamanos = _declaraciones("font-size")
    assert len(tamanos) > 30  # el test no pasa en vacío
    for sel, valor in tamanos:
        assert px(valor, tokens) >= 11, (sel, valor)


# Lo que se pulsa en el panel: botones de la cabecera y del pie, botones de sección, pestañas, filas
# de mercado clicables y la cabecera de cada tarjeta (pliega y despliega)
PULSABLES = [".icon-btn", ".mini-btn", ".tab", ".valor", "main > .card > :first-child"]


@pytest.mark.parametrize("selector", PULSABLES)
def test_cada_objetivo_de_clic_mide_al_menos_24_px(selector: str) -> None:
    """Alto fijo o mínimo en px, que la densidad no cambia (los --esp-* solo mueven el aire)."""
    cuerpo = next(c for s, c in _reglas(CSS) if selector in [x.strip() for x in s.split(",")] and "height" in c)
    alto = re.search(r"(?:^|;)\s*(?:min-)?height:\s*([\d.]+)px", cuerpo)
    assert alto and float(alto.group(1)) >= 24, selector


def test_la_cabecera_lleva_un_filete_fino() -> None:
    """La fecha, con un filete fino debajo; nunca doble."""
    assert "double" not in CSS
    assert [v for sel, v in _declaraciones("border-bottom") if sel.strip() == "header"] == [
        "var(--filete) solid var(--line)"
    ]


def test_los_titulares_y_planes_son_enlaces_enfocables_con_foco_visible() -> None:
    # El comportamiento del teclado se prueba en test_cabeceras.py; aquí, que el HTML y el CSS lo permitan
    for seccion in ("noticias", "plans"):
        assert 'tabindex="0" role="link"' in (PANEL / "sections" / f"{seccion}.js").read_text(encoding="utf-8")
    assert ":focus-visible" in CSS
    assert "cabeceras.js" in (PANEL / "index.html").read_text(encoding="utf-8")


def test_el_resumen_de_la_cabecera_solo_se_ve_plegada() -> None:
    reglas = dict(_reglas(CSS))
    assert "display: none" in reglas[".card:not(.plegada) h3 .resumen"]
