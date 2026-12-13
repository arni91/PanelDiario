"""Tests del seguimiento de caídas (sources/drawdown.py): cálculo, niveles, caché por valor y fallo
de Yahoo (varios valores, máximo con cierres diarios).

Yahoo se sustituye por respuestas falsas (mock): los tests no usan internet.
"""

import json
import types
from datetime import datetime
from pathlib import Path
from typing import Any, NoReturn

import pytest
import requests

from panel_diario.sources import comun, drawdown

NIVELES = [
    {"caida": -10, "extra_pct": 50},
    {"caida": -20, "extra_pct": 100},
    {"caida": -30, "extra_pct": 200},
    {"caida": -40, "toda_la_reserva": True},
]
CFG: dict[str, Any] = {
    "drawdown": {
        "seguidos": [{"simbolo": "EJEMPLO.DE", "niveles": NIVELES}],
        "actualizar_minutos": 30,
        "recalcular_dias": 7,
    }
}


def respuesta_yahoo(cierres: list[float | None], precio_actual: float) -> dict:
    """Imita lo que devuelve Yahoo: un cierre por día y el precio actual en 'meta'."""
    t0 = int(datetime(2019, 7, 24, 12).timestamp())
    return {
        "meta": {
            "regularMarketPrice": precio_actual,
            "regularMarketTime": t0 + 86400 * len(cierres),
            "currency": "EUR",
        },
        "timestamp": [t0 + 86400 * i for i in range(len(cierres))],
        "indicators": {"quote": [{"close": cierres}]},
    }


# --- Cálculo puro ---


def test_caida_en_maximo_es_cero() -> None:
    assert drawdown.calcular_caida(100, 100) == 0


def test_caida_porcentual() -> None:
    assert drawdown.calcular_caida(75, 100) == pytest.approx(-25)


@pytest.mark.parametrize("caida, nivel", [(-5, 0), (-19.99, 0), (-20, 1), (-29.9, 1), (-30, 2), (-40, 3), (-60, 3)])
def test_nivel_alcanzado(caida: float, nivel: int) -> None:
    assert drawdown.nivel_alcanzado(caida, [-20, -30, -40]) == nivel


def test_maximo_ignora_cierres_vacios() -> None:
    maximo, fecha_max, primero = drawdown.maximo_de_cierres(respuesta_yahoo([80, None, 120, 110], 100))
    assert maximo == 120
    assert fecha_max == "2019-07-26"
    assert primero == "2019-07-24"


# --- Petición: todo el histórico por fechas, con cierres diarios ---


def test_historico_completo_por_fechas_y_cierres_diarios(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[dict] = []

    def get(url: str, **kw: Any) -> types.SimpleNamespace:
        pedidos.append(kw["params"])
        return types.SimpleNamespace(json=lambda: {"chart": {"result": [respuesta_yahoo([1], 1)]}})

    monkeypatch.setattr(comun, "get", get)
    drawdown._yahoo_chart("EJEMPLO.DE", "max")
    drawdown._yahoo_chart("EJEMPLO.DE", "5d")
    assert pedidos[0]["period1"] == 0 and pedidos[0]["interval"] == "1d" and "range" not in pedidos[0]
    assert pedidos[1] == {"range": "5d", "interval": "1d"}


# --- Flujo completo con caché (Yahoo simulado) ---


def _uno(d: dict) -> dict:
    assert len(d["valores"]) == 1
    return d["valores"][0]


def test_primera_vez_descarga_historico_y_calcula_niveles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[str] = []

    def yahoo_falso(ticker: str, rango: str) -> dict:
        pedidos.append(rango)
        return respuesta_yahoo([100, 150, 120], 105)

    monkeypatch.setattr(drawdown, "_yahoo_chart", yahoo_falso)
    d = _uno(drawdown.obtener_drawdown(CFG, tmp_path / "dd.json"))
    assert pedidos == ["max"]  # sin caché: histórico completo
    assert d["ticker"] == "EJEMPLO.DE" and d["nombre"] == "EJEMPLO.DE"  # sin nombre propio ni de catálogo
    assert d["maximo"] == 150 and d["caida"] == -30.0 and d["nivel"] == 3
    assert [n["extra_pct"] for n in d["niveles"]] == [50, 100, 200, None]
    assert [n["toda_la_reserva"] for n in d["niveles"]] == [False, False, False, True]
    assert [n["alcanzado"] for n in d["niveles"]] == [True, True, True, False]


def test_niveles_se_ordenan_aunque_esten_desordenados_en_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = {"drawdown": {**CFG["drawdown"], "seguidos": [{"simbolo": "EJEMPLO.DE", "niveles": NIVELES[::-1]}]}}
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: respuesta_yahoo([100], 85))
    d = _uno(drawdown.obtener_drawdown(cfg, tmp_path / "dd.json"))
    assert [n["umbral"] for n in d["niveles"]] == [-10, -20, -30, -40]
    assert d["nivel"] == 1  # -15 %: solo el nivel de -10 %


def test_sin_niveles_los_de_por_defecto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = {"drawdown": {**CFG["drawdown"], "seguidos": [{"simbolo": "EJEMPLO.DE"}]}}
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: respuesta_yahoo([100], 85))
    d = _uno(drawdown.obtener_drawdown(cfg, tmp_path / "dd.json"))
    assert [n["umbral"] for n in d["niveles"]] == [n["caida"] for n in drawdown.NIVELES_POR_DEFECTO]


def test_un_bloque_por_seguido_en_su_orden_y_con_su_nombre(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = {
        "etf": {"valores": [{"simbolo": "EJEMPLO.DE", "nombre": "Mi ETF"}]},
        "drawdown": {**CFG["drawdown"], "seguidos": [{"simbolo": "EJEMPLO.DE"}, {"simbolo": "BTC-EUR"}]},
    }
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: respuesta_yahoo([100, 200], 150))
    d = drawdown.obtener_drawdown(cfg, tmp_path / "dd.json")
    assert [(v["ticker"], v["nombre"]) for v in d["valores"]] == [("EJEMPLO.DE", "Mi ETF"), ("BTC-EUR", "Bitcoin")]


def test_un_valor_caido_no_tapa_los_demas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = {"drawdown": {**CFG["drawdown"], "seguidos": [{"simbolo": "CAIDO.DE"}, {"simbolo": "EJEMPLO.DE"}]}}

    def yahoo(ticker: str, rango: str) -> dict:
        if ticker == "CAIDO.DE":
            raise RuntimeError("sin datos")
        return respuesta_yahoo([100], 90)

    monkeypatch.setattr(drawdown, "_yahoo_chart", yahoo)
    assert _uno(drawdown.obtener_drawdown(cfg, tmp_path / "dd.json"))["ticker"] == "EJEMPLO.DE"


def test_con_cache_solo_pide_precio_y_actualiza_maximo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "dd.json"
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: respuesta_yahoo([100, 150], 120))
    drawdown.obtener_drawdown(CFG, cache)
    # Forzamos que el precio esté "viejo" pero el histórico reciente
    c = json.loads(cache.read_text())
    c["valores"]["EJEMPLO.DE"]["precio_ts_consulta"] = 0
    cache.write_text(json.dumps(c))
    pedidos: list[str] = []

    def yahoo_falso(ticker: str, rango: str) -> dict:
        pedidos.append(rango)
        return respuesta_yahoo([149, 160], 160)

    monkeypatch.setattr(drawdown, "_yahoo_chart", yahoo_falso)
    d = _uno(drawdown.obtener_drawdown(CFG, cache))
    assert pedidos == ["5d"]  # no vuelve a bajar todo el histórico
    assert d["maximo"] == 160 and d["caida"] == 0  # el precio nuevo supera el máximo


def test_si_yahoo_falla_usa_ultimo_dato_y_avisa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "dd.json"
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: respuesta_yahoo([100, 200], 150))
    drawdown.obtener_drawdown(CFG, cache)
    c = json.loads(cache.read_text())
    c["valores"]["EJEMPLO.DE"]["precio_ts_consulta"] = 0
    cache.write_text(json.dumps(c))

    def falla(ticker: str, rango: str) -> NoReturn:
        raise RuntimeError("sin conexión")

    monkeypatch.setattr(drawdown, "_yahoo_chart", falla)
    d = _uno(drawdown.obtener_drawdown(CFG, cache))
    assert d["desactualizado"] is True
    assert d["precio"] == 150 and d["caida"] == -25.0


def test_sin_seguidos_la_seccion_queda_sin_configurar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: pytest.fail("no debe llamar a Yahoo"))
    assert drawdown.obtener_drawdown({"drawdown": {"seguidos": []}}, tmp_path / "dd.json") == {"sin_configurar": True}


def test_si_yahoo_falla_sin_cache_lanza_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def falla(ticker: str, rango: str) -> NoReturn:
        raise RuntimeError("sin conexión")

    monkeypatch.setattr(drawdown, "_yahoo_chart", falla)
    with pytest.raises(RuntimeError):
        drawdown.obtener_drawdown(CFG, tmp_path / "dd.json")


def test_cache_de_6_0_se_descarta_y_el_maximo_se_recalcula(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """La caché de un solo ticker (6.0), con el máximo de cierres semanales, se tira."""
    cache = tmp_path / "dd.json"
    vieja = {"ticker": "EJEMPLO.DE", "maximo": 140.0, "fecha_maximo": "2026-02-14", "precio": 120.0,
             "precio_ts_consulta": 9e12, "historico_ts": 9e12, "hora": "2026-12-03T17:35"}  # fmt: skip
    cache.write_text(json.dumps(vieja))
    pedidos: list[str] = []

    def yahoo(ticker: str, rango: str) -> dict:
        pedidos.append(rango)
        return respuesta_yahoo([100, 150], 120)

    monkeypatch.setattr(drawdown, "_yahoo_chart", yahoo)
    d = _uno(drawdown.obtener_drawdown(CFG, cache))
    assert pedidos == ["max"] and d["maximo"] == 150
    assert json.loads(cache.read_text())["formato"] == drawdown.FORMATO_CACHE


def test_los_que_ya_no_se_siguen_salen_de_la_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "dd.json"
    monkeypatch.setattr(drawdown, "_yahoo_chart", lambda t, r: respuesta_yahoo([100], 100))
    dos = {"drawdown": {**CFG["drawdown"], "seguidos": [{"simbolo": "EJEMPLO.DE"}, {"simbolo": "OTRO.DE"}]}}
    drawdown.obtener_drawdown(dos, cache)
    drawdown.obtener_drawdown(CFG, cache)
    assert set(json.loads(cache.read_text())["valores"]) == {"EJEMPLO.DE"}


# --- Respuestas de Yahoo incompletas o caídas ---


def _chart(host_caidos: set[str], pedidos: list[str]) -> Any:
    def get(url: str, **kw: Any) -> types.SimpleNamespace:
        host = url.split("//")[1].split(".")[0]
        pedidos.append(host)
        if host in host_caidos:
            raise requests.ConnectionError("sin conexión")
        return types.SimpleNamespace(json=lambda: {"chart": {"result": [respuesta_yahoo([1], 1)]}})

    return get


def test_si_cae_el_primer_servidor_de_yahoo_se_prueba_el_segundo(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[str] = []
    monkeypatch.setattr(comun, "get", _chart({"query1"}, pedidos))
    res = drawdown._yahoo_chart("EJEMPLO.DE", "5d")
    assert pedidos == ["query1", "query2"]
    assert res["meta"]["regularMarketPrice"] == 1


def test_si_caen_los_dos_servidores_lanza_sin_la_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "get", _chart({"query1", "query2"}, []))
    with pytest.raises(RuntimeError, match="EJEMPLO.DE") as info:
        drawdown._yahoo_chart("EJEMPLO.DE", "5d")
    assert "http" not in str(info.value)


def test_una_respuesta_sin_resultado_cuenta_como_servidor_caido(monkeypatch: pytest.MonkeyPatch) -> None:
    vacia = types.SimpleNamespace(json=lambda: {"chart": {"result": None, "error": {"code": "Not Found"}}})
    monkeypatch.setattr(comun, "get", lambda url, **kw: vacia)
    with pytest.raises(RuntimeError, match="no responde"):
        drawdown._yahoo_chart("EJEMPLO.DE", "max")


def test_sin_ningun_cierre_no_hay_maximo() -> None:
    with pytest.raises(RuntimeError, match="cierres"):
        drawdown.maximo_de_cierres(respuesta_yahoo([None, None], 100))
    sin_marcas = respuesta_yahoo([100, 120], 100)
    del sin_marcas["timestamp"]
    with pytest.raises(RuntimeError, match="cierres"):
        drawdown.maximo_de_cierres(sin_marcas)


def test_listas_de_distinta_longitud_usan_los_pares_completos() -> None:
    res = respuesta_yahoo([100, 120, 200], 100)
    res["timestamp"] = res["timestamp"][:2]  # falta la marca del tercer cierre
    maximo, _, _ = drawdown.maximo_de_cierres(res)
    assert maximo == 120


def test_un_historico_sin_cierres_no_tapa_los_demas_valores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = {"drawdown": {**CFG["drawdown"], "seguidos": [{"simbolo": "VACIO.DE"}, {"simbolo": "EJEMPLO.DE"}]}}
    monkeypatch.setattr(
        drawdown,
        "_yahoo_chart",
        lambda t, r: respuesta_yahoo([None], 90) if t == "VACIO.DE" else respuesta_yahoo([100], 90),
    )
    assert [v["ticker"] for v in drawdown.obtener_drawdown(cfg, tmp_path / "dd.json")["valores"]] == ["EJEMPLO.DE"]
