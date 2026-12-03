"""Tests de la demo (demo.py y Api en modo demo): fechas relativas al arranque y sin red."""

from datetime import datetime, timedelta
from typing import Any

import pytest

from panel_diario import app, demo
from panel_diario.sources import comun

# Un miércoles por la tarde, lejos del 9/11 en que se escribió demo.json
AHORA = datetime(2027, 3, 17, 18, 30, tzinfo=comun.TZ)


@pytest.fixture
def datos(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    monkeypatch.setattr(comun, "ahora_local", lambda: AHORA)  # lo usa el formato de los avisos
    return demo.cargar(AHORA)


def test_no_source_is_down_and_update_time_is_now(datos: dict[str, Any]) -> None:
    assert datos["fuentes_caidas"] == []
    assert datos["errores"] == {}
    assert datos["actualizado"] == "18:30"


def test_upcoming_matches_and_races_are_in_the_future(datos: dict[str, Any]) -> None:
    esports = datos["secciones"]["esports"]
    for equipo in esports["equips"]:
        assert all(m["ts"] > AHORA.timestamp() for m in equipo["proxims"])
        assert equipo["ultim"]["ts"] < AHORA.timestamp()
    # dia_curt sin año: el día y el mes bastan para comprobar que caen después de hoy
    for k in ("f1", "motogp"):
        dia, fecha = esports[k]["proxim"]["data"].split()
        d, m = (int(x) for x in fecha.split("/"))
        assert (m, d) > (AHORA.month, AHORA.day)
        assert dia == "dg"  # Gran Premio en domingo, como en la realidad


def test_news_are_minutes_or_hours_old(datos: dict[str, Any]) -> None:
    ts = [n["ts"] for items in datos["secciones"]["noticias"].values() for n in items if n.get("ts")]
    assert ts
    assert all(AHORA - timedelta(hours=12) < datetime.fromtimestamp(t, comun.TZ) <= AHORA for t in ts)


def test_labels_follow_today(datos: dict[str, Any]) -> None:
    s = datos["secciones"]
    assert s["tiempo"]["horas"][0]["hora"] == "18h"
    assert s["tiempo"]["horas"][9]["hora"] == "03h"
    assert [x["dia"] for x in s["tiempo"]["dias"][:3]] == ["Avui", "dj", "dv"]
    assert s["agenda"]["eventos"][0] == s["agenda"]["eventos"][0] | {"dia": "Avui", "es_hoy": True}
    assert s["agenda"]["eventos"][2]["dia"] == "Demà"
    assert s["avisos"][0]["cuando"] == "fins demà 02:00"
    assert s["borsa"]["indexs"][0]["hora"] == "17/03 17:35"


@pytest.mark.parametrize(
    ("ahora", "cierre"),
    [
        (AHORA.replace(hour=2), "16/03 17:35"),  # de madrugada: el cierre de ayer
        (datetime(2027, 3, 22, 9, 0, tzinfo=comun.TZ), "19/03 17:35"),  # lunes por la mañana: el viernes
    ],
)
def test_market_time_is_the_last_close(monkeypatch: pytest.MonkeyPatch, ahora: datetime, cierre: str) -> None:
    monkeypatch.setattr(comun, "ahora_local", lambda: ahora)
    datos = demo.cargar(ahora)["secciones"]
    assert datos["borsa"]["indexs"][0]["hora"] == cierre
    assert datos["drawdown"]["hora"] == cierre


def test_clear_hours_show_the_moon_only_at_night(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "ahora_local", lambda: AHORA)
    for ahora, icono in ((AHORA.replace(hour=2), "🌤️"), (AHORA.replace(hour=12), "🌙")):
        horas = demo.cargar(ahora)["secciones"]["tiempo"]["horas"]
        # las horas despejadas (código 1) caen 8-10 h después de `ahora`: de día a las 10, de noche a las 20
        claras = {h["icono"] for h in horas[8:11]}
        assert claras == {icono}, (ahora, claras)


def test_demo_refresh_never_calls_the_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app, "actualizar", lambda *_: pytest.fail("la demo no debe actualizar"))
    api = app.Api(app.Estado.__new__(app.Estado), {}, {}, demo=True)
    repintados: list[bool] = []
    monkeypatch.setattr(api, "_repintar", lambda: repintados.append(True))
    assert api.refrescar() is True
    assert repintados == [True]
