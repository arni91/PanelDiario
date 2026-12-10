"""Tests de los iconos del tiempo: ui/common/iconos.js dibuja cada id de
sources/tiempo.py, un id desconocido sale como nuboso y ni el panel ni la píldora llevan emoji del tiempo."""

from __future__ import annotations

import re

import pytest

from panel_diario.sources import tiempo
from tests.ui.pintores import UI, evaluar, pintar, requiere_node

ICONOS_JS = UI / "common" / "iconos.js"
# Los emoji que pintaban el tiempo hasta la 6.1 (y la gota, el sol de la salida y el termómetro)
EMOJI_TIEMPO = re.compile("[☀☁⛅⛈❄\U0001f324-\U0001f32b\U0001f319\U0001f321\U0001f4a7]")
GENERICO_JS = "Iconos.svg(Iconos.GENERICO)"


def _svg(id_: str) -> str:
    return evaluar([ICONOS_JS], f"Iconos.svg({id_!r})")


@requiere_node
def test_cada_id_del_tiempo_tiene_su_dibujo() -> None:
    ids = set(evaluar([ICONOS_JS], "Iconos.IDS"))
    assert tiempo.ICONOS | {"viento", "gota", "salida_sol"} <= ids
    assert evaluar([ICONOS_JS], "Iconos.GENERICO") == tiempo.GENERICO


@requiere_node
@pytest.mark.parametrize("codigo", sorted(tiempo.WMO))
@pytest.mark.parametrize("es_dia", [True, False])
def test_cada_codigo_de_la_api_acaba_en_un_dibujo_propio(codigo: int, es_dia: bool) -> None:
    id_ = tiempo.icono(codigo, es_dia)
    dibujo = _svg(id_)
    assert dibujo.startswith('<svg class="icono" viewBox="0 0 24 24"') and "<path" in dibujo
    assert codigo == 3 or dibujo != evaluar([ICONOS_JS], GENERICO_JS)  # solo el nuboso de verdad es la nube


@requiere_node
@pytest.mark.parametrize("id_", ["inventado", "", "⛅", "toString", "__proto__"])
def test_un_id_desconocido_sale_como_nuboso(id_: str) -> None:
    # "⛅": un dato de la 6.1 en cache.json, hasta la siguiente actualización del tiempo
    assert _svg(id_) == evaluar([ICONOS_JS], GENERICO_JS)
    assert evaluar([ICONOS_JS], "[Iconos.svg(null), Iconos.svg(undefined)]") == [_svg("nuboso")] * 2


@requiere_node
def test_los_dibujos_son_solo_trazo_del_color_del_texto() -> None:
    for id_ in evaluar([ICONOS_JS], "Iconos.IDS"):
        dibujo = _svg(id_)
        assert not re.search(r"fill=|stroke=|style=|#[0-9a-f]{3}|https?:|<image|<use", dibujo, re.I), id_
    tema = (UI / "common" / "tema.css").read_text(encoding="utf-8")
    regla = re.search(r"\.icono \{([^}]*)\}", tema)
    assert regla and "fill: none" in regla[1] and "stroke: currentColor" in regla[1]
    assert "stroke-width: var(--trazo)" in regla[1]


def test_panel_y_pildora_cargan_los_iconos_antes_de_usarlos() -> None:
    for pagina, despues in (("panel/index.html", "panel.js"), ("pill/ficha.html", "pill.js")):
        html = (UI / pagina).read_text(encoding="utf-8")
        assert 0 < html.index('<script src="../common/iconos.js"></script>') < html.index(f'src="{despues}"'), pagina


@pytest.mark.parametrize(
    "fichero", ["panel/sections/tiempo.js", "pill/pill.js", "pill/ficha.html", "pill/pill.css", "panel/index.html"]
)
def test_no_quedan_emoji_del_tiempo_en_panel_ni_pildora(fichero: str) -> None:
    assert not EMOJI_TIEMPO.findall((UI / fichero).read_text(encoding="utf-8"))


DATOS = {
    "lugar": "Lloc Inventat",
    "temp": 18,
    "sensacion": 17,
    "viento": 12,
    "codigo": 0,
    "icono": "luna",
    "es_dia": False,
    "salida_sol": "2027-03-17T07:12",
    "puesta_sol": "2027-03-17T19:41",
    "horas": [
        {"hora": "2027-03-17T21:00", "temp": 15, "lluvia": 30, "codigo": 61, "icono": "lluvia", "es_dia": False},
        {"hora": "2027-03-17T22:00", "temp": 14, "lluvia": 0, "codigo": 2, "icono": "⛅", "es_dia": False},
    ],
    "dias": [{"fecha": "2027-03-17", "codigo": 95, "icono": "tormenta", "max": 19, "min": 9, "lluvia": 70}],
}


@requiere_node
def test_el_pintor_del_tiempo_dibuja_svg_sin_emoji() -> None:
    html = pintar("tiempo", DATOS)["html"]
    assert not EMOJI_TIEMPO.findall(html)
    # ahora, salida del sol, dos horas, un día y la gota de su lluvia
    assert html.count('<svg class="icono"') == 6
    for id_ in ("luna", "lluvia", "tormenta", "gota", "salida_sol", "nuboso"):  # "⛅" de la 6.1: nuboso
        assert _svg(id_) in html, id_
