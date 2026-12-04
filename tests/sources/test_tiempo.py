"""Tests de los iconos del tiempo (sources/tiempo.py): de noche, ningún icono lleva sol."""

import types

import pytest

from panel_diario import i18n
from panel_diario.sources import comun, tiempo

SOL = ("☀️", "🌤️", "⛅", "🌦️", "🌥️")
NOCHE_ESPERADA = {0: "🌙", 1: "🌙", 2: "☁️", 51: "🌧️", 53: "🌧️", 61: "🌧️", 80: "🌧️"}


@pytest.mark.parametrize("codigo", sorted(tiempo.WMO))
def test_day_icon_is_the_table_icon(codigo: int) -> None:
    assert tiempo.icono(codigo, es_dia=True) == tiempo.WMO[codigo]


@pytest.mark.parametrize("codigo", sorted(tiempo.WMO))
def test_night_icon_has_no_sun(codigo: int) -> None:
    icono = tiempo.icono(codigo, es_dia=False)
    assert icono not in SOL
    assert icono == NOCHE_ESPERADA.get(codigo, tiempo.WMO[codigo])


@pytest.mark.parametrize("codigo", sorted(tiempo.WMO))
def test_every_code_has_its_text(codigo: int) -> None:
    assert tiempo.texto(codigo) != "—"


# --- Datos neutros (spec 002): códigos y fechas ISO locales, sin textos -------------------------

RESPUESTA = {
    "current": {
        "time": "2026-12-04T10:15",
        "temperature_2m": 12.4,
        "apparent_temperature": 10.6,
        "weather_code": 61,
        "wind_speed_10m": 8.2,
        "relative_humidity_2m": 80,
        "is_day": 1,
    },
    "hourly": {
        "time": [f"2026-12-04T{h:02d}:00" for h in range(9, 24)],
        "temperature_2m": [10.0 + h for h in range(15)],
        "precipitation_probability": [0, 20, 40, None] + [0] * 11,
        "weather_code": [2] * 15,
        "is_day": [1] * 8 + [0] * 7,
    },
    "daily": {
        "time": ["2026-12-04", "2026-12-05"],
        "weather_code": [61, 0],
        "temperature_2m_max": [14.6, 16.0],
        "temperature_2m_min": [6.4, 5.0],
        "precipitation_probability_max": [70, None],
        "sunrise": ["2026-12-04T08:05", "2026-12-05T08:06"],
        "sunset": ["2026-12-04T17:22", "2026-12-05T17:22"],
    },
}
CFG = {"ubicacion": {"nombre": "Lloc Inventat", "lat": 41.0, "lon": 2.0}}


def test_obtener_devuelve_datos_neutros(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "get", lambda url, **k: types.SimpleNamespace(json=lambda: RESPUESTA))
    t = tiempo.obtener_tiempo(CFG)
    assert (t["temp"], t["codigo"], t["icono"], t["es_dia"]) == (12, 61, "🌦️", True)
    assert "texto" not in t
    assert (t["salida_sol"], t["puesta_sol"]) == ("2026-12-04T08:05", "2026-12-04T17:22")
    assert [h["hora"] for h in t["horas"][:2]] == ["2026-12-04T10:00", "2026-12-04T11:00"]
    assert len(t["horas"]) == 12 and t["horas"][7]["icono"] == "☁️"  # de noche, sin sol
    assert t["dias"][0] == {"fecha": "2026-12-04", "codigo": 61, "icono": "🌦️", "max": 15, "min": 6, "lluvia": 70}
    assert t["dias"][1]["lluvia"] == 0
    assert t["lluvia_12h"] == 40


def test_texto_e_icono_por_codigo() -> None:
    assert tiempo.texto(61) == "Pluja feble" and tiempo.texto(None) == "Serè" and tiempo.texto(12345) == "—"
    assert i18n.t("tiempo.codigo.61", idioma="en") == "Light rain"
    assert tiempo.icono(0, es_dia=False) == "🌙"
