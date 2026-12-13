"""Tests del tiempo (sources/tiempo.py): ids neutros de icono, de día y de noche, y datos neutros."""

import json
import types
from pathlib import Path

import pytest
import requests

from panel_diario import i18n
from panel_diario.sources import comun, tiempo

UI = Path(tiempo.__file__).resolve().parents[1] / "ui"
# Cada código del tiempo con texto en la interfaz es un código que la API puede mandar
CODIGOS = sorted(
    int(k.rsplit(".", 1)[1])
    for k in json.loads((UI / "i18n" / "ca.json").read_text("utf-8"))
    if k.startswith("tiempo.codigo.")
)
CON_SOL = {"sol", "poco_nuboso"}


def test_every_text_code_has_its_own_drawing() -> None:
    assert CODIGOS and set(CODIGOS) == set(tiempo.WMO)


@pytest.mark.parametrize("codigo", CODIGOS)
@pytest.mark.parametrize("es_dia", [True, False])
def test_every_code_ends_in_a_known_id(codigo: int, es_dia: bool) -> None:
    id_ = tiempo.icono(codigo, es_dia)
    assert id_ in tiempo.ICONOS and id_.isascii()  # que tenga dibujo en iconos.js: tests/ui/test_iconos.py
    if codigo != 3:
        assert id_ != tiempo.GENERICO  # solo el nuboso de verdad sale como nube
    if not es_dia:
        assert id_ not in CON_SOL  # de noche, ningún dibujo lleva sol


def test_night_variants() -> None:
    assert (tiempo.icono(0, False), tiempo.icono(1, False), tiempo.icono(2, False)) == (
        "luna",
        "poco_nuboso_noche",
        "poco_nuboso_noche",
    )
    assert tiempo.icono(61, False) == tiempo.icono(61, True) == "lluvia"


@pytest.mark.parametrize("codigo", [None, 4, 12345])
def test_unknown_code_is_generic(codigo: int | None) -> None:
    esperado = "sol" if codigo is None else tiempo.GENERICO  # sin código, como Open-Meteo: 0 (despejado)
    assert tiempo.icono(codigo) == esperado and tiempo.icono(codigo, False) in tiempo.ICONOS


@pytest.mark.parametrize("codigo", CODIGOS)
def test_every_code_has_its_text(codigo: int) -> None:
    assert tiempo.texto(codigo) != "-"


@pytest.mark.parametrize(
    ("hora", "es_dia"),
    [
        ("2026-12-04T08:04", False),  # un minuto antes de salir el sol
        ("2026-12-04T08:05", True),  # a la hora justa de la salida, ya es de día
        ("2026-12-04T08:00", False),  # la hora en punto anterior a la salida, aún de noche
        ("2026-12-04T17:21", True),  # un minuto antes de la puesta
        ("2026-12-04T17:22", False),  # a la hora justa de la puesta, ya es de noche
        ("2026-12-04T17:00", True),
        ("2026-12-04T00:00", False),
    ],
)
def test_es_de_dia_at_sunrise_and_sunset(hora: str, es_dia: bool) -> None:
    assert tiempo.es_de_dia(hora, "2026-12-04T08:05", "2026-12-04T17:22") is es_dia


# --- Datos neutros: códigos, ids y fechas ISO locales, sin textos ---------------------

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
        "time": [f"2026-12-04T{h:02d}:00" for h in range(9, 24)] + [f"2026-12-05T{h:02d}:00" for h in range(12)],
        "temperature_2m": [10.0 + h for h in range(27)],
        "precipitation_probability": [0, 20, 40, None] + [0] * 23,
        "weather_code": [2] * 27,
        "is_day": [1] * 27,  # a propósito: manda la salida y la puesta de cada día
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


def _obtener(monkeypatch: pytest.MonkeyPatch, respuesta: dict) -> dict:
    monkeypatch.setattr(comun, "get", lambda url, **k: types.SimpleNamespace(json=lambda: respuesta))
    return tiempo.obtener_tiempo(CFG)


def test_obtener_devuelve_datos_neutros(monkeypatch: pytest.MonkeyPatch) -> None:
    t = _obtener(monkeypatch, RESPUESTA)
    assert (t["temp"], t["codigo"], t["icono"], t["es_dia"]) == (12, 61, "lluvia", True)
    assert "texto" not in t
    assert (t["salida_sol"], t["puesta_sol"]) == ("2026-12-04T08:05", "2026-12-04T17:22")
    assert [h["hora"] for h in t["horas"][:2]] == ["2026-12-04T10:00", "2026-12-04T11:00"]
    assert len(t["horas"]) == 12
    assert t["dias"][0] == {"fecha": "2026-12-04", "codigo": 61, "icono": "lluvia", "max": 15, "min": 6, "lluvia": 70}
    assert t["dias"][1]["lluvia"] == 0
    assert t["lluvia_12h"] == 40


def test_hours_day_or_night_by_their_own_sunrise_and_sunset(monkeypatch: pytest.MonkeyPatch) -> None:
    respuesta = json.loads(json.dumps(RESPUESTA))
    respuesta["current"]["time"] = "2026-12-04T16:40"
    t = _obtener(monkeypatch, respuesta)
    horas = {h["hora"][5:]: (h["es_dia"], h["icono"]) for h in t["horas"]}
    assert horas["12-04T17:00"] == (True, "poco_nuboso")  # la puesta es a las 17:22
    assert horas["12-04T18:00"] == (False, "poco_nuboso_noche")
    assert horas["12-05T03:00"] == (False, "poco_nuboso_noche")  # madrugada: la salida de mañana


def test_hour_without_its_day_uses_open_meteo(monkeypatch: pytest.MonkeyPatch) -> None:
    respuesta = json.loads(json.dumps(RESPUESTA))
    respuesta["daily"] = {k: v[:1] for k, v in respuesta["daily"].items()}  # solo hoy
    respuesta["current"]["time"] = "2026-12-04T22:10"
    respuesta["hourly"]["is_day"] = [1] * 15 + [0] * 12
    t = _obtener(monkeypatch, respuesta)
    assert [h["es_dia"] for h in t["horas"][:3]] == [False, False, False]  # 22 y 23 h: de hoy; 0 h: Open-Meteo


def test_texto_e_icono_por_codigo() -> None:
    assert tiempo.texto(61) == "Pluja feble" and tiempo.texto(None) == "Serè" and tiempo.texto(12345) == "-"
    assert i18n.t("tiempo.codigo.61", idioma="en") == "Light rain"
    assert tiempo.icono(0, es_dia=False) == "luna"


def _copia() -> dict:
    return json.loads(json.dumps(RESPUESTA))


@pytest.mark.parametrize("clave", ["current", "hourly", "daily"])
def test_una_respuesta_sin_un_bloque_lanza_para_conservar_el_ultimo_dato(
    monkeypatch: pytest.MonkeyPatch, clave: str
) -> None:
    respuesta = _copia()
    del respuesta[clave]
    with pytest.raises(KeyError):
        _obtener(monkeypatch, respuesta)


def test_si_open_meteo_cae_la_excepcion_llega_a_quien_llama(monkeypatch: pytest.MonkeyPatch) -> None:
    def caido(url: str, **k: object) -> None:
        raise requests.ConnectionError("sin conexión")

    monkeypatch.setattr(comun, "get", caido)
    with pytest.raises(requests.ConnectionError):
        tiempo.obtener_tiempo(CFG)


def test_codigo_nulo_es_despejado_y_sin_is_day_se_da_por_dia(monkeypatch: pytest.MonkeyPatch) -> None:
    respuesta = _copia()
    respuesta["current"]["weather_code"] = None
    del respuesta["current"]["is_day"]
    del respuesta["current"]["relative_humidity_2m"]
    t = _obtener(monkeypatch, respuesta)
    assert (t["codigo"], t["es_dia"], t["icono"]) == (0, True, tiempo.icono(0, True))
    assert t["humedad"] is None


def test_lluvia_y_codigos_nulos_por_hora_y_dia_valen_cero(monkeypatch: pytest.MonkeyPatch) -> None:
    respuesta = _copia()
    respuesta["hourly"]["weather_code"][1] = None
    respuesta["daily"]["weather_code"][1] = None
    t = _obtener(monkeypatch, respuesta)
    assert t["horas"][0]["codigo"] == 0 and t["horas"][0]["lluvia"] == 20
    assert t["horas"][2]["lluvia"] == 0  # probabilidad None a las 12:00
    assert t["dias"][1]["codigo"] == 0


def test_con_menos_de_12_horas_por_delante_devuelve_las_que_hay(monkeypatch: pytest.MonkeyPatch) -> None:
    respuesta = _copia()
    respuesta["current"]["time"] = "2026-12-05T09:30"  # quedan 09:00 (pasada), 10:00 y 11:00
    t = _obtener(monkeypatch, respuesta)
    assert [h["hora"] for h in t["horas"]] == ["2026-12-05T09:00", "2026-12-05T10:00", "2026-12-05T11:00"]
    assert t["lluvia_12h"] == 0
