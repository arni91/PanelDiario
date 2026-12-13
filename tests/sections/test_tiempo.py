"""Sección del tiempo: su validación y el resumen de sus datos."""

import pytest

from panel_diario.sections import tiempo
from panel_diario.sources import tiempo as fuente


@pytest.mark.parametrize(
    "cfg",
    [
        {},
        {"ubicacion": None},
        {"ubicacion": "Ciudad"},
        {"ubicacion": {"lat": 41.0}},
        {"ubicacion": {"lat": "41.0", "lon": 2.1}},
        {"ubicacion": {"lat": None, "lon": None}},
    ],
)
def test_sin_ubicacion_valida_la_seccion_queda_por_configurar(cfg: dict) -> None:
    assert tiempo.SECCION.validar(cfg) == ["tiempo.sin_ubicacion"]


def test_coordenadas_enteras_o_decimales_son_validas() -> None:
    assert tiempo.SECCION.validar({"ubicacion": {"lat": 41, "lon": 2.15}}) == []


def test_el_resumen_lleva_temperatura_y_texto() -> None:
    assert tiempo.SECCION.resumen({"temp": 18, "codigo": 61}) == f"18° {fuente.texto(61)}"
