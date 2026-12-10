"""Pintor común de las listas de mercado (ui/panel/mercado.js): valores con minigráfico,
listas del día, clic a TradingView y nombres genéricos traducidos."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node

IBEX = {
    "simbolo": "^IBEX",
    "nombre": "IBEX 35",
    "propio": False,
    "tradingview": "BME:IBC",
    "precio": 12000.0,
    "moneda": "EUR",
    "cambio_pct": 0.85,
    "hora": "2026-12-04T17:35",
    "serie": [11800, 11900, 12000],
}
ORO = {
    "simbolo": "GC=F",
    "nombre": "Or",
    "propio": False,
    "tradingview": "COMEX:GC1!",
    "precio": 2000.0,
    "moneda": "USD",
    "cambio_pct": -1,
    "hora": "2026-12-04T17:35",
    "serie": [2100, 2050, 2000],
}
EXA = {
    "simbolo": "EXA",
    "nombre": "Exemple",
    "propio": True,
    "tradingview": "",
    "precio": 3.5,
    "moneda": "USD",
    "cambio_pct": -4.2,
    "hora": "2026-12-04T22:00",
    "serie": [],
}
INDICES = {"valores": [IBEX, ORO], "del_dia": []}  # fmt: skip


def test_valores_con_hora_precio_y_variacion() -> None:
    t = texto(pintar("indices", INDICES)["html"])
    assert "Índexs · 04/12 17:35" in t and "IBEX 35 12.000,00 EUR +0,85 %" in t and "Or 2.000,00 USD -1,00 %" in t


def test_minigrafico_verde_si_sube_y_rojo_si_baja() -> None:
    html = pintar("indices", INDICES)["html"]
    assert html.count("<polyline") == 2
    assert 'class="mini puja"' in html and 'class="mini baixa"' in html
    assert "http" not in html.split("<svg", 1)[1].split("</svg>", 1)[0].replace("http://www.w3.org", "")


def test_clic_a_tradingview_y_sin_simbolo_no_es_clicable() -> None:
    html = pintar("acciones", {"valores": [IBEX, EXA], "del_dia": []})["html"]
    assert 'data-url="https://www.tradingview.com/chart/?symbol=BME%3AIBC"' in html
    assert html.count("data-url=") == 1 and html.count('class="valor enlace"') == 1


def test_listas_del_dia_por_su_nombre_con_el_simbolo() -> None:
    t = texto(pintar("acciones", {"valores": [], "del_dia": [{"id": "day_losers_es", "valores": [EXA]}]})["html"])
    assert "Accions · 04/12 22:00" in t and "Les que més baixen (Espanya) Exemple EXA 3,50 USD -4,20 %" in t


def test_sin_configurar_se_oculta() -> None:
    assert pintar("etf", {"sin_configurar": True})["display"] == "none"
    assert pintar("cripto", None)["display"] == "none"


def test_genericos_en_el_idioma_y_propios_tal_cual() -> None:
    propio = {**ORO, "nombre": "El meu or", "propio": True}
    t = texto(pintar("indices", {"valores": [IBEX, ORO, propio]}, idioma="en")["html"])
    assert "Indices" in t and "IBEX 35 12,000.00 EUR" in t and "Gold 2,000.00" in t and "El meu or" in t
    assert "Oro" in texto(pintar("indices", INDICES, idioma="es")["html"])


def test_error_con_dato_viejo_avisa() -> None:
    assert "Yahoo Finance" in texto(pintar("indices", INDICES, error=True)["html"])


def test_precio_de_menos_de_uno_con_tres_cifras_significativas() -> None:
    # Las listas del día de cripto traen monedas de céntimos o menos; con dos
    # decimales, 0,00877 USD salía «0,01» y 0,0018 USD, «0,00»
    filas = [
        {**EXA, "simbolo": s, "precio": p, "moneda": "USD"}
        for s, p in (("EXA-USD", 0.00877), ("EXB-USD", 0.0018375), ("EXC-USD", 0.6474), ("EXD-USD", 32.930347))
    ]
    r = pintar("cripto", {"valores": [], "del_dia": [{"id": "day_gainers_cryptocurrencies", "valores": filas}]})
    t = texto(r["html"])
    for esperado in ("0,00877 USD", "0,00184 USD", "0,647 USD", "32,93 USD"):
        assert esperado in t, (esperado, t)
