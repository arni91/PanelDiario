"""Tests de los iconos del tiempo (sources/tiempo.py): de noche, ningún icono lleva sol."""

import pytest

from panel_diario.sources import tiempo

SOL = ("☀️", "🌤️", "⛅", "🌦️", "🌥️")
NOCHE_ESPERADA = {0: "🌙", 1: "🌙", 2: "☁️", 51: "🌧️", 53: "🌧️", 61: "🌧️", 80: "🌧️"}


@pytest.mark.parametrize("codigo", sorted(tiempo.WMO))
def test_day_icon_is_the_table_icon(codigo: int) -> None:
    assert tiempo._wmo(codigo, es_dia=True) == tiempo.WMO[codigo]


@pytest.mark.parametrize("codigo", sorted(tiempo.WMO))
def test_night_icon_has_no_sun(codigo: int) -> None:
    icono, texto = tiempo._wmo(codigo, es_dia=False)
    assert icono not in SOL
    assert icono == NOCHE_ESPERADA.get(codigo, tiempo.WMO[codigo][0])
    assert texto == tiempo.WMO[codigo][1]  # de noche cambia el icono, no el texto
