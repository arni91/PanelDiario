"""Sección de deportes: validación de los equipos y resumen de sus datos."""

import pytest

from panel_diario.sections import esports


def test_sin_deportes_en_la_config_es_valida() -> None:
    assert esports.SECCION.validar({}) == []
    assert esports.SECCION.validar({"esports": None}) == []


def test_equipos_completos_son_validos() -> None:
    cfg = {"esports": {"equips": [{"lliga": "soccer/esp.1", "id": "83", "nom": "Equip"}]}}
    assert esports.SECCION.validar(cfg) == []


@pytest.mark.parametrize(
    "equipo",
    [{"id": "83"}, {"lliga": "soccer/esp.1"}, {"lliga": "", "id": "83"}, {"lliga": "soccer/esp.1", "id": ""}, {}],
)
def test_un_equipo_sin_liga_o_sin_id_es_un_error(equipo: dict) -> None:
    ok = {"lliga": "soccer/esp.1", "id": "83"}
    assert esports.SECCION.validar({"esports": {"equips": [ok, equipo]}}) == ["esports.equipo_incompleto"]


def test_resumen_cuenta_equipos_y_dice_si_hay_motores() -> None:
    datos: dict = {"equips": [{}, {}], "f1": {"proxim": None}, "motogp": None}
    assert esports.SECCION.resumen(datos) == "2 equipos · F1: sí · MotoGP: no"


def test_resumen_sin_configurar() -> None:
    assert esports.SECCION.resumen({"sin_configurar": True}) == "sin esports en config.json"
