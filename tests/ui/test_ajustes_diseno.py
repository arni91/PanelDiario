"""Tests del diseño de Ajustes y del asistente: ajustes.css solo con tokens de tema.css, chips,
botón principal, progreso y menú en acento, marcas dibujadas donde las fuentes no tienen el glifo, y textos ≥ 11 px
y objetivos de clic ≥ 24 px en las dos densidades."""

from __future__ import annotations

import re
import unicodedata

import pytest

from tests.ui.hojas import (
    COLOR_SUELTO,
    HEX,
    declaraciones,
    px,
    regla,
    reglas,
    sin_comentarios,
    tamanos_de_texto,
    tokens_definidos,
    tokens_usados,
)
from tests.ui.pintores import UI
from tests.ui.test_diseno import _cobertura_de_familias

AJUSTES = UI / "settings"
CSS = (AJUSTES / "ajustes.css").read_text(encoding="utf-8")
CODIGO = sorted(AJUSTES.rglob("*.js")) + [AJUSTES / "ajustes.html"]


def test_ajustes_css_no_fija_colores_familias_ni_radios_propios() -> None:
    css = sin_comentarios(CSS)
    assert not HEX.findall(css) and not COLOR_SUELTO.findall(css)
    assert ":root" not in css and "prefers-color-scheme" not in css  # la paleta vieja (#0f1419…) ya no está
    assert "#fff" not in css.lower()  # el texto sobre acento es var(--sobre-acento)
    familias = declaraciones(CSS, "font-family")
    assert familias and all(v in ("var(--serif)", "var(--mono)") for _, v in familias)
    assert [v for _, v in declaraciones(CSS, "font")] == ["inherit"]  # el atajo font, solo para heredar
    radios = declaraciones(CSS, "border-radius")
    assert radios and all(v in ("var(--radius)", "var(--radio-control)") for _, v in radios)


def test_los_tokens_que_usa_ajustes_existen_en_tema_css() -> None:
    assert tokens_usados(CSS) <= tokens_definidos()


@pytest.mark.parametrize(
    ("selector", "declaracion"),
    [
        (".btn.principal", "background: var(--accent)"),
        (".btn.principal", "color: var(--sobre-acento)"),
        (".chip.on", "background: var(--accent)"),
        (".chip.on", "color: var(--sobre-acento)"),
        (".progreso span.hecho", "background: var(--accent)"),
        ("nav button.on", "border-left-color: var(--accent)"),
        ("h3.seccion::before", "background: var(--accent)"),
        ("input:focus", "border-bottom-color: var(--accent)"),
        (".chip-acento", "border-radius: var(--radio-control)"),
        ('.chip-acento[aria-checked="true"]', "border-color: var(--text)"),
        (".dialogo", "background: var(--velo)"),
        (".dialogo .caja", "border-radius: var(--radius)"),
    ],
)
def test_ajustes_aplica_el_sistema(selector: str, declaracion: str) -> None:
    """Menú, campos, chips, botones, progreso del asistente y diálogo, con los tokens del sistema."""
    assert declaracion in regla(CSS, selector)


def test_los_campos_llevan_filete_inferior_y_no_caja() -> None:
    campos = regla(CSS, "input[type=text]")
    assert "border: 0" in campos and "border-bottom: var(--filete) solid var(--muted)" in campos


def test_las_muestras_de_acento_salen_de_tema_css() -> None:
    """Las muestras de color de los chips de acento las define tema.css, no ajustes.css."""
    assert "muestra-acento" in CSS
    assert not any("data-acento" in s for s, _ in reglas(CSS))


@pytest.mark.parametrize("densidad", ["comoda", "compacta"])
def test_ningun_texto_de_ajustes_baja_de_11_px(densidad: str) -> None:
    tokens = tamanos_de_texto(densidad)
    tamanos = declaraciones(CSS, "font-size")
    assert len(tamanos) > 10
    for sel, valor in tamanos:
        assert px(valor, tokens) >= 11, (sel, valor)


# Lo que se pulsa: botones (también los mini de las listas), chips, menú, opciones, el catálogo y los campos
PULSABLES = [".btn", ".btn.mini", ".chip", ".chip-acento", "nav button", ".opcion", "details.catalogo summary",
             "input[type=text]"]  # fmt: skip


@pytest.mark.parametrize("selector", PULSABLES)
def test_cada_objetivo_de_clic_mide_al_menos_24_px(selector: str) -> None:
    """Alto mínimo en px, que la densidad no cambia (los --esp-* solo mueven el aire)."""
    alto = re.search(r"(?:^|;)\s*min-height:\s*([\d.]+)px", regla(CSS, selector))
    assert alto and float(alto.group(1)) >= 24, selector


def test_los_signos_de_ajustes_estan_en_la_serif() -> None:
    """←→↑↓✓ salen de Plex Mono dentro de la familia de la serif; ✎ y ⠿, que no tiene ninguna, van dibujados."""
    texto = "".join(sin_comentarios(f.read_text(encoding="utf-8")) for f in CODIGO)
    signos = {ord(c) for c in texto if ord(c) > 0x7F and not unicodedata.category(c).startswith("M")}
    assert {ord("↑"), ord("↓")} <= signos  # el test no pasa en vacío
    assert signos - _cobertura_de_familias()[("Newsreader", "normal")] == set()
    assert ".marca-editar" in CSS and "clip-path: polygon(" in regla(CSS, ".marca-editar")
    assert "radial-gradient(circle, currentColor" in regla(CSS, ".orden .asa")


def test_el_titulo_no_lleva_filete_doble() -> None:
    """Revisión 6.2.1: bajo el título de Ajustes, un filete fino; ningún filete doble."""
    assert "double" not in CSS
    assert "border-bottom: var(--filete) solid var(--line)" in regla(CSS, "header")
