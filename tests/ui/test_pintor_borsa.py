"""Pintor de borsa (ui/panel/sections/borsa.js): hora del mercado y nombres de las listas del día."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node

BORSA = {
    "indexs": [{"simbol": "^IBEX", "nom": "IBEX 35", "preu": 12000.0, "canvi_pct": 0.85, "moneda": "EUR",
                "hora": "2026-12-04T17:35"}],
    "moviments": [
        {"id": "day_losers", "valors": [{"simbol": "EXA", "nom": "Exemple", "preu": 3.5, "canvi_pct": -4.2}]},
    ],
}  # fmt: skip


def test_hora_y_listas_por_nombre() -> None:
    t = texto(pintar("borsa", BORSA)["html"])
    assert "Borsa · 04/12 17:35" in t and "IBEX 35 12.000,00 +0,85 %" in t
    assert "Les que més baixen Exemple EXA 3,50 -4,20 %" in t


def test_sin_configurar_se_oculta() -> None:
    assert pintar("borsa", {"sin_configurar": True})["display"] == "none"
