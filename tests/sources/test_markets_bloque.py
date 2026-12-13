"""Tests de las listas de mercado de 6.1 (sources/markets.py: cotizaciones en bloque, listas del
día, búsqueda y datos de cada lista). Respuestas reales de Yahoo grabadas y recortadas en
tests/fixtures/yahoo."""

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


def test_variacion_con_cierre_anterior_cero() -> None:
    assert markets.change_pct(10.0, 0.0) == 0.0


# --- Datos de cada lista (obtener_lista) ---------------------------------------------------------

CFG: dict[str, Any] = {
    "indices": {"valores": [{"simbolo": "^IBEX"}]},
    "acciones": {
        "valores": [{"simbolo": "SAN.MC", "nombre": "El meu banc"}, {"simbolo": "NOEXISTE"}],
        "del_dia": ["most_actives_es"],
    },
    "etf": {"valores": [{"simbolo": "VWCE.DE", "tradingview": "XETR:VWCE"}], "del_dia": []},
    "cripto": {"valores": [{"simbolo": "BTC-EUR"}]},
}


def test_lista_en_su_orden_con_nombre_propio_y_tradingview(yahoo: YahooFalso) -> None:
    d = markets.obtener_lista(CFG, "acciones")
    san = d["valores"][0]
    assert [v["simbolo"] for v in d["valores"]] == ["SAN.MC"]  # el que no existe se omite
    assert (san["nombre"], san["propio"], san["tradingview"]) == ("El meu banc", True, "BME:SAN")
    assert "nombre_fuente" not in san and san["serie"]
    assert [x["id"] for x in d["del_dia"]] == ["most_actives_es"]
    assert d["del_dia"][0]["valores"]  # los de la grabación con precio


def test_nombre_del_catalogo_y_lista_sin_del_dia(yahoo: YahooFalso) -> None:
    d = markets.obtener_lista(CFG, "indices")
    assert d["valores"][0]["nombre"] == "IBEX 35" and d["valores"][0]["propio"] is False and d["del_dia"] == []


def test_las_cuatro_listas_comparten_una_peticion(yahoo: YahooFalso) -> None:
    for lista in ("indices", "etf", "cripto"):
        markets.obtener_lista(CFG, lista)
    spark = [p for u, p in yahoo.peticiones if "spark" in u]
    assert len(spark) == 1 and set(spark[0]["symbols"].split(",")) >= {"^IBEX", "SAN.MC", "VWCE.DE", "BTC-EUR"}


def test_lista_oculta_no_se_pide(yahoo: YahooFalso) -> None:
    cfg = {**CFG, "secciones": {"ocultas": ["acciones"]}}
    markets.obtener_lista(cfg, "indices")
    assert "SAN.MC" not in yahoo.peticiones[0][1]["symbols"]


def test_sin_valores_ni_del_dia_sin_configurar(yahoo: YahooFalso) -> None:
    assert markets.obtener_lista({"etf": {"valores": [], "del_dia": []}}, "etf") == {"sin_configurar": True}
    assert markets.obtener_lista({}, "cripto") == {"sin_configurar": True}
    assert yahoo.peticiones == []


def test_lista_del_dia_caida_se_omite_sin_error(monkeypatch: pytest.MonkeyPatch, yahoo: YahooFalso) -> None:
    monkeypatch.setattr(markets, "del_dia", lambda i: (_ for _ in ()).throw(requests.ConnectionError()))
    d = markets.obtener_lista(CFG, "acciones")
    assert [v["simbolo"] for v in d["valores"]] == ["SAN.MC"] and d["del_dia"] == []


def test_si_no_responde_nada_lanza_para_conservar_el_ultimo_dato(monkeypatch: pytest.MonkeyPatch) -> None:
    def caido(*a: Any, **k: Any) -> None:
        raise requests.ConnectionError("sin conexión")

    monkeypatch.setattr(comun, "get", caido)
    markets._ronda.update(t=0.0, simbolos=frozenset(), datos={})
    with pytest.raises(RuntimeError):
        markets.obtener_lista(CFG, "acciones")


def test_hora_en_iso_local(yahoo: YahooFalso) -> None:
    hora = markets.obtener_lista(CFG, "indices")["valores"][0]["hora"]
    assert len(hora) == 16 and hora[4] == "-" and hora[10] == "T"


def test_cripto_del_dia_en_usd_con_la_moneda_en_cada_fila(monkeypatch: pytest.MonkeyPatch) -> None:
    # Los valores elegidos en EUR y la lista del día en USD, cada uno con la suya
    monkeypatch.setattr(markets, "del_dia", lambda i: [{"simbolo": "EXA-USD", "nombre_fuente": "Exemple USD"}])

    def cotizaciones(simbolos: list[str]) -> dict:
        moneda = {"EXA-USD": "USD", "BTC-EUR": "EUR"}
        return {
            s: {"precio": 1.0, "moneda": moneda[s], "cambio_pct": 2.0, "serie": [], "nombre_fuente": s}
            for s in simbolos
        }

    monkeypatch.setattr(markets, "cotizaciones", cotizaciones)
    monkeypatch.setattr(markets, "cotizaciones_de_la_ronda", lambda s: cotizaciones(sorted(s)))
    cfg = {"cripto": {"valores": [{"simbolo": "BTC-EUR"}], "del_dia": ["day_gainers_cryptocurrencies"]}}
    d = markets.obtener_lista(cfg, "cripto")
    assert d["valores"][0]["moneda"] == "EUR"
    assert [(v["simbolo"], v["moneda"]) for v in d["del_dia"][0]["valores"]] == [("EXA-USD", "USD")]


# --- Series y respuestas incompletas de spark ---


def test_la_serie_larga_se_reduce_conservando_primero_y_ultimo() -> None:
    serie = [float(i) for i in range(500)]
    r = markets._reducir(serie)
    assert len(r) == markets.PUNTOS_SERIE
    assert r[0] == 0.0 and r[-1] == 499.0
    assert r == sorted(r)  # sigue el orden de la serie


def test_la_serie_corta_se_deja_igual() -> None:
    serie = [1.0, 2.0, 3.0]
    assert markets._reducir(serie) == serie
    justa = [float(i) for i in range(markets.PUNTOS_SERIE)]
    assert markets._reducir(justa) == justa


@pytest.mark.parametrize(
    "item",
    [
        {"symbol": "X1"},
        {"symbol": "X1", "response": []},
        {"symbol": "X1", "response": [None]},
        {"symbol": "X1", "response": [{"meta": {}}]},
        {"symbol": "X1", "response": [{"meta": {"regularMarketPrice": None}}]},
    ],
)
def test_un_valor_sin_precio_no_se_devuelve(item: dict) -> None:
    assert markets._de_spark(item) is None


def test_un_valor_sin_cierre_anterior_ni_serie_ni_hora_sigue_siendo_valido() -> None:
    item = {"symbol": "X1", "response": [{"meta": {"regularMarketPrice": 12.5, "currency": "EUR"}}]}
    v = markets._de_spark(item)
    assert v is not None
    assert (v["precio"], v["moneda"]) == (12.5, "EUR")
    assert v["cambio_pct"] is None and v["hora"] is None and v["serie"] == []
    assert v["nombre_fuente"] == ""


def test_los_cierres_vacios_no_entran_en_la_serie() -> None:
    meta = {"regularMarketPrice": 3.0}
    quote = {"close": [1.0, None, 2.0, None]}
    v = markets._de_spark({"response": [{"meta": meta, "indicators": {"quote": [quote]}}]})
    assert v is not None and v["serie"] == [1.0, 2.0]


def test_una_respuesta_de_spark_sin_resultado_no_devuelve_valores(monkeypatch: pytest.MonkeyPatch) -> None:
    for datos in ({"spark": {"result": None}}, {"spark": None}, {}):
        monkeypatch.setattr(comun, "get", lambda url, datos=datos, **k: types.SimpleNamespace(json=lambda: datos))
        assert markets.cotizaciones(["SAN.MC"]) == {}
