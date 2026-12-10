"""Tests de la demo (demo.py y Api en modo demo): «ahora» fijo a las 10:30, fechas relativas y sin red."""

from datetime import date, datetime, timedelta
from typing import Any

import pytest

from panel_diario import app, demo
from panel_diario.sources import comun

# Un miércoles, lejos del 9/11 en que se escribió demo.json; la demo lo lleva a las 10:30
AHORA = datetime(2027, 3, 17, 10, 30, tzinfo=comun.TZ)


@pytest.fixture
def datos(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    monkeypatch.setattr(comun, "ahora_local", lambda: AHORA)  # lo usa el formato de los avisos
    return demo.cargar(AHORA)


@pytest.mark.parametrize("hora", [0, 2, 10, 18, 23])
def test_panel_is_the_same_at_any_hour(monkeypatch: pytest.MonkeyPatch, hora: int) -> None:
    ejecutada = AHORA.replace(hour=hora, minute=7)
    monkeypatch.setattr(comun, "ahora_local", lambda: ejecutada)
    assert demo.cargar(ejecutada) == demo.cargar(AHORA)


def test_no_source_is_down_and_clock_is_fixed(datos: dict[str, Any]) -> None:
    assert datos["fuentes_caidas"] == []
    assert datos["errores"] == {}
    assert datos["actualizado"] == "10:30"
    assert datos["ahora"] == AHORA.timestamp()


def test_upcoming_matches_and_races_are_in_the_future(datos: dict[str, Any]) -> None:
    esports = datos["secciones"]["esports"]
    for equipo in esports["equips"]:
        ahora = AHORA.strftime("%Y-%m-%dT%H:%M")
        assert all(m["inicio"] > ahora for m in equipo["proxims"])
        assert equipo["ultim"]["inicio"] < ahora
    for k in ("f1", "motogp"):
        fecha = date.fromisoformat(esports[k]["proxim"]["fecha"])
        assert fecha > AHORA.date()
        assert fecha.weekday() == 6  # Gran Premio en domingo, como en la realidad


def test_news_are_minutes_or_hours_old(datos: dict[str, Any]) -> None:
    ts = [n["ts"] for items in datos["secciones"]["noticias"].values() for n in items if n.get("ts")]
    assert ts
    assert all(AHORA - timedelta(hours=12) < datetime.fromtimestamp(t, comun.TZ) <= AHORA for t in ts)


def test_labels_follow_today(datos: dict[str, Any]) -> None:
    s = datos["secciones"]
    assert [h["hora"] for h in s["tiempo"]["horas"][:2]] == ["2027-03-17T10:00", "2027-03-17T11:00"]
    assert [x["fecha"] for x in s["tiempo"]["dias"][:2]] == ["2027-03-17", "2027-03-18"]
    assert (s["tiempo"]["salida_sol"], s["tiempo"]["puesta_sol"]) == ("2027-03-17T08:12", "2027-03-17T18:41")
    ev = s["agenda"]["eventos"]
    assert ev[0] == ev[0] | {"fecha": "2027-03-17", "inicio": "2027-03-17T10:00+01:00", "fin": "2027-03-17T11:00+01:00"}
    assert (ev[2]["fecha"], ev[2]["inicio"], ev[2]["todo_el_dia"]) == ("2027-03-18", "", True)
    assert s["avisos"][0]["fin"] == "2027-03-17T18:00+01:00" and s["avisos"][0]["futuro"] is False
    assert s["indices"]["valores"][0]["hora"] == "2027-03-16T17:35"  # a las 10:30, el cierre de ayer
    assert s["drawdown"]["valores"][0]["hora"] == "2027-03-16T17:35"
    assert s["cripto"]["valores"][0]["hora"] == "2027-03-17T10:30"  # la cripto cotiza siempre
    assert s["drawdown"]["valores"][1]["hora"] == "2027-03-17T10:30"


def test_weather_icons_go_through_the_source_mapping(datos: dict[str, Any]) -> None:
    t = datos["secciones"]["tiempo"]
    assert (t["icono"], t["codigo"], t["es_dia"]) == ("poco_nuboso", 2, True)
    # Las horas poco nubosas (código 1) son las 18-21 h: con sol antes de la puesta (18:41), con luna después
    assert [h["icono"] for h in t["horas"][8:12]] == ["poco_nuboso"] + ["poco_nuboso_noche"] * 3
    assert [h["es_dia"] for h in t["horas"][8:12]] == [True, False, False, False]
    assert t["dias"][2] == t["dias"][2] | {"icono": "sol", "codigo": 0}


def test_monday_market_time_is_friday_close(monkeypatch: pytest.MonkeyPatch) -> None:
    lunes = datetime(2027, 3, 22, 9, 0, tzinfo=comun.TZ)
    monkeypatch.setattr(comun, "ahora_local", lambda: lunes)
    assert demo.cargar(lunes)["secciones"]["indices"]["valores"][0]["hora"] == "2027-03-19T17:35"


def test_market_lists_get_a_weekly_minigraph(datos: dict[str, Any]) -> None:
    for lista in ("indices", "acciones", "etf", "cripto"):
        for v in datos["secciones"][lista]["valores"]:
            assert len(v["serie"]) >= 2 and "tendencia" not in v


def test_demo_refresh_never_calls_the_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app, "actualizar", lambda *_: pytest.fail("la demo no debe actualizar"))
    api = app.Api(app.Estado.__new__(app.Estado), {}, {}, demo=True)
    repintados: list[bool] = []
    monkeypatch.setattr(api, "_repintar", lambda: repintados.append(True))
    assert api.refrescar() is True
    assert repintados == [True]


def test_every_section_was_updated_a_while_ago(datos: dict[str, Any]) -> None:
    """The demo shows «fa 12 min» on every section header."""
    ahora = datos["ahora"]
    assert set(datos["actualizado_en"]) == set(datos["secciones"])
    for iso in datos["actualizado_en"].values():
        assert ahora - datetime.fromisoformat(iso).timestamp() == 12 * 60


def test_demo_places_drawdowns_from_its_own_lists(datos: dict[str, Any]) -> None:
    # En la demo, cada bloque de caídas sale en su lista sin depender de config.json
    from panel_diario.sections import registry

    cfg = demo.config_mercados(datos["secciones"])
    assert registry.reparto_caidas(cfg) == {"etf": ["EXEMPLE.DE"], "cripto": ["BTC-EUR"]}
