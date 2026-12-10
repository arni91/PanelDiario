"""Tests del diseño de la píldora: pill.css solo con tokens de tema.css, filete de 1 px de
tinta, sin esquinas redondeadas, temperatura en la monoespaciada, lluvia probable en acento y el punto de aviso
con su token de nivel; textos ≥ 11 px en las dos densidades."""

from __future__ import annotations

import re

import pytest

from panel_diario import app
from panel_diario.desktop import win32
from tests.ui.hojas import (
    COLOR_SUELTO,
    HEX,
    declaraciones,
    px,
    regla,
    sin_comentarios,
    tamanos_de_texto,
    tokens_definidos,
    tokens_usados,
)
from tests.ui.pintores import UI
from tests.ui.test_diseno import _cobertura_de_familias

PILL = UI / "pill"
CSS = (PILL / "pill.css").read_text(encoding="utf-8")
JS = (PILL / "pill.js").read_text(encoding="utf-8")


def test_pill_css_no_fija_colores_familias_ni_radios_propios() -> None:
    css = sin_comentarios(CSS)
    assert not HEX.findall(css) and not COLOR_SUELTO.findall(css)
    assert ":root" not in css and "prefers-color-scheme" not in css  # el tema lo decide tema.css
    assert "filter" not in css  # el resalte de la 6.1 (brightness) no sigue el tema: ahora con --panel-2
    familias = declaraciones(CSS, "font-family")
    assert familias and all(v in ("var(--serif)", "var(--mono)") for _, v in familias)
    for sel, valor in declaraciones(CSS, "border-radius"):
        assert valor == "var(--radius)", sel  # sin esquinas redondeadas: el punto de aviso, cuadrado


def test_los_tokens_que_usa_la_pildora_existen_en_tema_css() -> None:
    usados = tokens_usados(CSS)
    assert {"--panel", "--text", "--accent", "--filete", "--mono"} <= usados
    assert usados <= tokens_definidos()


def test_papel_o_tinta_con_filete_de_1_px() -> None:
    assert "background: var(--panel)" in regla(CSS, "body")
    ficha = regla(CSS, ".ficha")
    assert "border: var(--filete) solid var(--text)" in ficha
    assert "background: var(--panel)" in ficha
    assert re.search(r"--filete:\s*1px", (UI / "common" / "tema.css").read_text(encoding="utf-8"))
    assert "var(--panel-2)" in regla(CSS, ".ficha:hover")


def test_la_temperatura_y_las_cifras_van_en_la_mono() -> None:
    for selector in (".temp", ".rango", ".lluvia"):
        assert "font-family: var(--mono)" in regla(CSS, selector), selector


def test_los_signos_de_la_pildora_estan_en_la_mono() -> None:
    """↑ y ↓ del rango salen de IBM Plex Mono (Newsreader no los tiene): ninguno, de la fuente de sistema."""
    plantillas = "".join(re.findall(r"`([^`]*)`", JS))
    signos = {ord(c) for c in plantillas if ord(c) > 0x7F}
    assert {ord("↑"), ord("↓")} <= signos
    assert signos <= _cobertura_de_familias()[("IBM Plex Mono", "normal")]


def test_la_lluvia_probable_va_en_acento() -> None:
    assert "color: var(--accent)" in regla(CSS, ".lluvia.alta")
    assert "color: var(--muted)" in regla(CSS, ".lluvia")
    assert '" alta"' in JS and "m.lluvia >= 40" in JS


@pytest.mark.parametrize("nivel", ["amarillo", "naranja", "rojo"])
def test_el_punto_de_aviso_lleva_su_token_de_nivel(nivel: str) -> None:
    assert f"background: var(--{nivel})" in regla(CSS, f".aviso.{nivel}")


@pytest.mark.parametrize("densidad", ["comoda", "compacta"])
def test_ningun_texto_de_la_pildora_baja_de_11_px(densidad: str) -> None:
    tokens = tamanos_de_texto(densidad)
    tamanos = declaraciones(CSS, "font-size")
    assert len(tamanos) >= 4
    for sel, valor in tamanos:
        assert px(valor, tokens) >= 11, (sel, valor)


def test_el_ajuste_de_ancho_cuenta_el_filete_y_espera_a_las_fuentes() -> None:
    """Sin el filete, la ventana se quedaría 2 px corta y cortaría el «%»; con la fuente de reserva, también."""
    assert '"borderLeftWidth", "borderRightWidth"' in JS
    assert JS.index("await document.fonts.ready") < JS.index("ajustarAncho(a);")


def test_la_ventana_de_la_pildora_es_rectangular() -> None:
    """Sin esquinas redondeadas; el recorte de Windows de la 6.1 dejaba escalones en el filete."""
    assert not hasattr(win32, "redondear_esquinas")
    assert not hasattr(app, "RADIO_FICHA")
