"""Tests de las listas de mercado de 6.1 (sources/markets.py: cotizaciones en bloque, listas del
día y búsqueda). Respuestas reales de Yahoo grabadas y recortadas en tests/fixtures/yahoo."""

import copy
import json
import types
from pathlib import Path
from typing import Any

import pytest
import requests

from panel_diario.catalog import markets as catalogo
from panel_diario.sources import comun, markets

FIX = Path(__file__).parents[1] / "fixtures" / "yahoo"


def _json(nombre: str) -> dict:
    return json.loads((FIX / nombre).read_text(encoding="utf-8"))


SPARK = _json("spark.json")
SPARK_POR_SIMBOLO = {x["symbol"]: x for x in SPARK["spark"]["result"]}


class YahooFalso:
    """Responde como Yahoo con las respuestas grabadas y apunta cada petición."""

    def __init__(self, existen: set[str] | None = None) -> None:
        self.peticiones: list[tuple[str, dict]] = []
        self.existen = existen  # cripto en EUR que «existen» además de las grabadas

    def __call__(self, url: str, params: dict | None = None, **k: Any) -> types.SimpleNamespace:
        params = params or {}
        self.peticiones.append((url, params))
        if "spark" in url:
            simbolos = params["symbols"].split(",")
            assert len(simbolos) <= markets.LOTE  # Yahoo da 400 con más
            result = []
            for s in simbolos:
                if s in SPARK_POR_SIMBOLO:
                    result.append(SPARK_POR_SIMBOLO[s])
                elif s.startswith("X") or (self.existen and s in self.existen):  # valores inventados
                    item = copy.deepcopy(SPARK_POR_SIMBOLO["SAN.MC"])
                    item["symbol"] = s
                    result.append(item)
            datos: dict = {"spark": {"result": result}}
        elif "screener" in url:
            datos = _json(f"screener_{params['scrIds']}.json")
        elif "search" in url:
            datos = _json(f"search_{params['q'].lower()}.json")
        else:
            raise AssertionError(url)
        return types.SimpleNamespace(json=lambda: datos)


@pytest.fixture
def yahoo(monkeypatch: pytest.MonkeyPatch) -> YahooFalso:
    falso = YahooFalso()
    monkeypatch.setattr(comun, "get", falso)
    markets._ronda.update(t=0.0, simbolos=frozenset(), datos={})
    return falso


def test_cotizacion_con_cierre_anterior_y_minigrafico(yahoo: YahooFalso) -> None:
    d = markets.cotizaciones(["SAN.MC", "BTC-EUR"])
    san = d["SAN.MC"]
    assert (san["precio"], san["moneda"]) == (10.644, "EUR")
    # Variación respecto al cierre anterior (previousClose), no al del principio de la semana
    assert san["cambio_pct"] == round((10.644 - 10.846) / 10.846 * 100, 2)
    assert 2 <= len(san["serie"]) <= markets.PUNTOS_SERIE and None not in san["serie"]
    assert san["hora"].count("T") == 1 and san["nombre_fuente"]
    assert d["BTC-EUR"]["moneda"] == "EUR"


def test_simbolo_que_no_existe_se_omite_sin_error(yahoo: YahooFalso) -> None:
    assert set(markets.cotizaciones(["SAN.MC", "NOEXISTE"])) == {"SAN.MC"}


def test_mas_de_20_valores_van_en_varias_peticiones_y_sin_repetir(yahoo: YahooFalso) -> None:
    simbolos = [f"X{i}" for i in range(45)] + ["X3", "X7"]  # repetidos: se piden una vez
    d = markets.cotizaciones(simbolos)
    assert len(d) == 45
    assert len(yahoo.peticiones) == 3  # 20 + 20 + 5


def test_un_lote_que_falla_lanza(monkeypatch: pytest.MonkeyPatch) -> None:
    def caido(*a: Any, **k: Any) -> None:
        raise requests.ConnectionError("sin conexión")

    monkeypatch.setattr(comun, "get", caido)
    with pytest.raises(requests.ConnectionError):
        markets.cotizaciones(["SAN.MC"])


def test_la_ronda_se_comparte_entre_las_listas(yahoo: YahooFalso) -> None:
    todos = {"SAN.MC", "^IBEX", "VWCE.DE", "BTC-EUR"}
    a = markets.cotizaciones_de_la_ronda(todos, ahora=1000.0)
    b = markets.cotizaciones_de_la_ronda(todos, ahora=1010.0)  # otra lista, misma ronda
    assert a is b and len(yahoo.peticiones) == 1
    markets.cotizaciones_de_la_ronda(todos, ahora=1000.0 + markets.VIDA_RONDA + 1)  # ronda siguiente
    assert len(yahoo.peticiones) == 2
    markets.cotizaciones_de_la_ronda(todos | {"X1"}, ahora=1000.0 + markets.VIDA_RONDA + 2)  # lista nueva
    assert len(yahoo.peticiones) == 3


def test_listas_del_dia(yahoo: YahooFalso) -> None:
    valores = markets.del_dia("most_actives_es")
    assert len(valores) == 5 and all(v["simbolo"].endswith(".MC") and v["nombre_fuente"] for v in valores)
    assert all(v["simbolo"] for v in markets.del_dia("most_actives_etfs"))


def test_buscar_filtra_por_tipo_y_da_tradingview(yahoo: YahooFalso) -> None:
    acciones = markets.buscar("santander", "acciones")
    assert acciones and all(a["simbolo"] != "^IBEX" for a in acciones)
    san = next(a for a in acciones if a["simbolo"] == "SAN.MC")
    assert san["tradingview"] == "BME:SAN" and san["bolsa"]
    etf = markets.buscar("VWCE", "etf")
    assert etf[0]["simbolo"] == "VWCE.DE" and etf[0]["tradingview"] == "XETR:VWCE"
    assert markets.buscar("  ", "etf") == [] and len(yahoo.peticiones) == 2


def test_buscar_cripto_ofrece_el_par_en_euros_si_existe(monkeypatch: pytest.MonkeyPatch) -> None:
    falso = YahooFalso(existen={"SOL-EUR"})
    monkeypatch.setattr(comun, "get", falso)
    r = markets.buscar("solana", "cripto")
    assert [c["simbolo"] for c in r] == ["SOL-EUR"]  # la búsqueda solo daba SOL-USD
    assert r[0]["tradingview"] == "SOLEUR" and "EUR" in r[0]["nombre"]
    # Sin par en EUR, el de USD
    monkeypatch.setattr(comun, "get", YahooFalso(existen=set()))
    assert [c["simbolo"] for c in markets.buscar("solana", "cripto")] == ["SOL-USD"]


@pytest.mark.parametrize(
    ("simbolo", "bolsa", "esperado"),
    [
        ("VWCE.DE", "GER", "XETR:VWCE"),
        ("SAN.MC", "", "BME:SAN"),
        ("NVDA", "NMS", "NASDAQ:NVDA"),
        ("SAN", "NYQ", "NYSE:SAN"),
        ("SPY", "PCX", "AMEX:SPY"),
        ("CSPX.L", "LSE", "LSE:CSPX"),
        ("IWDA.AS", "AMS", "EURONEXT:IWDA"),
        ("ENEL.MI", "MIL", "MIL:ENEL"),
        ("BTC-EUR", "CCC", "BTCEUR"),
        ("BTC-USD", "", "BTCUSD"),
        ("^IBEX", "MCE", ""),
        ("GC=F", "CMX", ""),
        ("ABC", "XYZ", ""),
        ("ABC.ZZ", "", ""),
    ],
)
def test_tradingview_de(simbolo: str, bolsa: str, esperado: str) -> None:
    assert catalogo.tradingview_de(simbolo, bolsa) == esperado
