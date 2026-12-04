"""Tests del catálogo de mercados (catalog/markets.py, spec 003, RF-12, RF-15 y RF-17)."""

import pytest

from panel_diario import i18n
from panel_diario.catalog import markets


def test_ningun_simbolo_repetido_y_todos_con_tradingview_y_grupo() -> None:
    todos = [v for valores in markets.CATALOGO.values() for v in valores]
    simbolos = [v.simbolo for v in todos]
    assert len(simbolos) == len(set(simbolos))
    assert all(v.tradingview and v.grupo and v.nombre for v in todos)


def test_cripto_en_euros_sin_monedas_estables_e_indices_sin_cripto() -> None:
    cripto = markets.CATALOGO["cripto"]
    assert 12 <= len(cripto) <= 20
    assert all(v.simbolo.endswith("-EUR") for v in cripto)
    assert not {"USDT-EUR", "USDC-EUR", "DAI-EUR"} & {v.simbolo for v in cripto}
    assert all(not v.simbolo.endswith(("-USD", "-EUR")) for v in markets.CATALOGO["indices"])  # RF-15


@pytest.mark.parametrize("lista", ["acciones", "etf", "cripto"])
def test_la_deduccion_de_tradingview_coincide_con_el_catalogo(lista: str) -> None:
    # Lo que se deduce de un valor buscado (sin catálogo) es lo que el catálogo fija a mano, salvo
    # los de EE. UU. (la bolsa la da la búsqueda) y las excepciones como BRK-B (NYSE:BRK.B)
    for v in markets.CATALOGO[lista]:
        deducido = markets.tradingview_de(v.simbolo)
        if deducido:
            assert deducido == v.tradingview, v.simbolo


def test_del_catalogo() -> None:
    assert markets.del_catalogo("VWCE.DE").tradingview == "XETR:VWCE"  # type: ignore[union-attr]
    assert markets.del_catalogo("NOEXISTE") is None


def test_grupos_y_nombres_genericos_tienen_texto_en_los_tres_idiomas() -> None:
    grupos = {v.grupo for valores in markets.CATALOGO.values() for v in valores}
    for idioma in i18n.IDIOMAS:
        assert all(i18n.existe(f"mercados.grupo.{g}", idioma) for g in grupos), idioma
        for s in ("GC=F", "BZ=F", "EURUSD=X"):
            assert i18n.existe(f"mercados.valor.{s}", idioma), (idioma, s)
