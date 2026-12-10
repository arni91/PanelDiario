"""Caídas dentro de las listas (ui/panel/caidas.js): el apartado «Caigudes»
al final de la tarjeta de su lista, con un bloque por valor seguido (el mismo dibujo que tenía la tarjeta de caídas)."""

from typing import Any

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node


def _niveles(nivel: int) -> list[dict]:
    reglas = [(-10, 50, False), (-20, 100, False), (-30, 200, False), (-40, None, True)]
    return [{"umbral": u, "extra_pct": e, "toda_la_reserva": t, "alcanzado": i < nivel}
            for i, (u, e, t) in enumerate(reglas)]  # fmt: skip


DD = {"nombre": "ETF d'exemple", "ticker": "EXEMPLE.DE", "moneda": "EUR", "precio": 108.4, "hora": "2026-12-03T17:35",
      "maximo": 142.6, "fecha_maximo": "2026-02-14", "primer_dato": "2019-07-24", "caida": -23.98, "nivel": 2,
      "niveles": _niveles(2), "desactualizado": False, "error": None}  # fmt: skip
BTC = DD | {"nombre": "Bitcoin", "ticker": "BTC-EUR", "precio": 80000.0, "caida": -5.0, "nivel": 0,
            "niveles": _niveles(0)}  # fmt: skip
FILA = {"simbolo": "EXEMPLE.DE", "nombre": "ETF d'exemple", "propio": True, "tradingview": "", "precio": 108.4,
        "moneda": "EUR", "cambio_pct": 0.5, "hora": "2026-12-03T17:35", "serie": []}  # fmt: skip
LISTA = {"valores": [FILA], "del_dia": []}


def _etf(lista: Any, caidas: Any, reparto: list[str], error_lista: Any = None, error_caidas: Any = None) -> dict:
    D = {"secciones": {"drawdown": caidas}, "errores": {"drawdown": error_caidas} if error_caidas else {},
         "caidas_reparto": {"etf": reparto} if reparto else {}}  # fmt: skip
    return pintar("etf", lista, error=error_lista, D=D)


def test_apartado_al_final_con_fechas_y_accion_del_nivel() -> None:
    t = texto(_etf(LISTA, {"valores": [DD]}, ["EXEMPLE.DE"])["html"])
    assert t.index("ETF d'exemple 108,40") < t.index("Caigudes")  # las filas no cambian, el apartado al final
    assert "108,40 EUR · 03/12 17:35" in t and "Màxim: 142,60 EUR (14/02/2026)" in t
    assert "des del 24/07/2019" in t and "aporta un 100 % més" in t


def test_solo_los_de_su_lista_en_el_orden_en_que_se_marcaron() -> None:
    html = _etf(LISTA, {"valores": [DD, BTC]}, ["BTC-EUR", "EXEMPLE.DE"])["html"]
    assert html.count('class="dd-valor"') == 2
    t = texto(html[html.index('class="caidas"') :])
    assert t.index("Bitcoin") < t.index("ETF d'exemple")
    assert 'class="caidas"' not in _etf(LISTA, {"valores": [DD, BTC]}, [])["html"]  # no le toca ninguno


def test_dato_viejo_dentro_del_apartado() -> None:
    # El aviso de las caídas va dentro de su apartado; la lista sigue igual
    html = _etf(LISTA, {"valores": [DD | {"desactualizado": True}]}, ["EXEMPLE.DE"], error_caidas="x")["html"]
    caidas = html[html.index('class="caidas"') :]
    assert "(última: 03/12 17:35)" in texto(caidas) and "Yahoo Finance no respon" in texto(caidas)
    assert "Yahoo Finance no respon" not in texto(html[: html.index('class="caidas"')])
    t = texto(_etf(LISTA, None, ["EXEMPLE.DE"], error_caidas="x")["html"])
    assert "Caigudes" in t and "Yahoo Finance no respon" in t  # sin ningún dato guardado


def test_un_fallo_de_la_lista_no_oculta_las_caidas() -> None:
    r = _etf(None, {"valores": [DD]}, ["EXEMPLE.DE"], error_lista="x")
    assert r["display"] == "" and "Caigudes" in texto(r["html"]) and 'class="dd-valor"' in r["html"]
    assert _etf(None, {"valores": [DD]}, [])["display"] == "none"  # sin caídas, como antes


def test_sin_seguidos_no_hay_apartado() -> None:
    assert 'class="caidas"' not in _etf(LISTA, {"sin_configurar": True}, ["EXEMPLE.DE"])["html"]


def test_en_cada_idioma() -> None:
    for idioma, titulo in (("es", "Caídas"), ("en", "Drawdowns")):
        D = {"secciones": {"drawdown": {"valores": [DD]}}, "caidas_reparto": {"etf": ["EXEMPLE.DE"]}}
        assert titulo in texto(pintar("etf", LISTA, D=D, idioma=idioma)["html"])
