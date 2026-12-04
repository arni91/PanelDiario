"""Pintor del seguimiento de caídas (ui/panel/sections/drawdown.js): un bloque por valor seguido,
fechas ISO a dd/mm/aaaa y la acción del nivel."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node


def _niveles(nivel: int) -> list[dict]:
    reglas = [(-10, 50, False), (-20, 100, False), (-30, 200, False), (-40, None, True)]
    return [{"umbral": u, "extra_pct": e, "toda_la_reserva": t, "alcanzado": i < nivel}
            for i, (u, e, t) in enumerate(reglas)]  # fmt: skip


DD = {"nombre": "ETF d'exemple", "ticker": "EXEMPLE.DE", "moneda": "EUR", "precio": 108.4, "hora": "2026-12-03T17:35",
      "maximo": 142.6, "fecha_maximo": "2026-02-14", "primer_dato": "2019-07-24", "caida": -23.98, "nivel": 2,
      "niveles": _niveles(2), "desactualizado": False, "error": None}  # fmt: skip


def test_fechas_y_accion_del_nivel() -> None:
    t = texto(pintar("drawdown", {"valores": [DD]})["html"])
    assert "108,40 EUR · 03/12 17:35" in t and "Màxim: 142,60 EUR (14/02/2026)" in t
    assert "des del 24/07/2019" in t and "aporta un 100 % més" in t


def test_desactualizado_y_sin_datos() -> None:
    viejo = DD | {"desactualizado": True, "nivel": 0, "niveles": _niveles(0)}
    t = texto(pintar("drawdown", {"valores": [viejo]})["html"])
    assert "(última: 03/12 17:35)" in t and "Tot normal" in t
    assert "Yahoo Finance no respon" in texto(pintar("drawdown", None, error=True)["html"])


def test_un_bloque_por_valor_en_su_orden() -> None:
    btc = DD | {"nombre": "Bitcoin", "ticker": "BTC-EUR", "precio": 80000.0, "caida": -5.0, "nivel": 0,
                "niveles": _niveles(0)}  # fmt: skip
    html = pintar("drawdown", {"valores": [DD, btc]})["html"]
    assert html.count('class="dd-valor"') == 2
    t = texto(html)
    assert t.startswith("📉 Seguiment de caigudes") and t.index("ETF d'exemple") < t.index("Bitcoin")


def test_sin_seguidos_se_oculta() -> None:
    assert pintar("drawdown", {"sin_configurar": True})["display"] == "none"
