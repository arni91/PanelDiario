"""Tests de la interfaz (ui/): cada página enlaza ficheros que existen."""

import re
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "src" / "panel_diario" / "ui"
PAGINAS = sorted(UI.glob("*/*.html"))


def test_hay_una_pagina_por_ventana() -> None:
    assert [p.relative_to(UI).as_posix() for p in PAGINAS] == [
        "panel/index.html",
        "pill/ficha.html",
        "settings/ajustes.html",
    ]


def test_cada_widget_de_ajustes_tiene_su_js_y_la_ventana_lo_carga() -> None:
    """Los campos widget:<nombre> del esquema (spec 002, RF-24) se pintan con widgets/<nombre>.js."""
    from panel_diario.settings import esquema

    html = (UI / "settings" / "ajustes.html").read_text(encoding="utf-8")
    for c in esquema.todos_los_campos():
        if c.tipo.startswith("widget:"):
            nombre = c.tipo.split(":", 1)[1]
            js = UI / "settings" / "widgets" / f"{nombre}.js"
            assert js.is_file(), nombre
            assert f'src="widgets/{nombre}.js"' in html, nombre
            assert f'Widgets.registrar("{nombre}"' in js.read_text(encoding="utf-8"), nombre


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.parent.name)
def test_los_css_y_js_enlazados_existen(pagina: Path) -> None:
    html = pagina.read_text(encoding="utf-8")
    enlaces = re.findall(r'<(?:link[^>]*href|script[^>]*src)="([^"]+)"', html)
    assert enlaces, "la página no enlaza su CSS ni su JS"
    for enlace in enlaces:
        assert (pagina.parent / enlace).is_file(), enlace
