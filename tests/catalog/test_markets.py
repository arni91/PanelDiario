"""Tests del catálogo de mercados (catalog/markets.py)."""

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
    assert all(not v.simbolo.endswith(("-USD", "-EUR")) for v in markets.CATALOGO["indices"])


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


def test_los_etf_de_6_3_estan_en_el_catalogo() -> None:
    # Renta fija, oro, dividendos, sectores y ESG, con su bolsa comprobada
    tickers = (
        "VAGF EUNH EUN5 IBCI BND AGG TLT 4GLD EGLN GLD IAU VHYL VGWD TDIV ISPA SCHD VIG "
        "XDWT XDWH XDWF XDW0 QDVE XLK XLV XLE XZW0 SUSW IUSK ESGV"
    ).split()
    en_catalogo = {v.simbolo.split(".")[0] for v in markets.CATALOGO["etf"]}
    assert len(tickers) == 29 and set(tickers) <= en_catalogo
    # Los de EE. UU., en su grupo; los UCITS, con sufijo de bolsa europea
    assert all((v.grupo == "eeuu") == ("." not in v.simbolo) for v in markets.CATALOGO["etf"])


def test_listas_del_dia_de_6_3() -> None:
    # Las de cripto existen solo en USD (cada fila enseña su moneda)
    assert markets.DEL_DIA["etf"][1:] == ("top_performing_etfs", "day_gainers_etfs", "day_losers_etfs")
    assert set(markets.DEL_DIA["cripto"]) == {
        "most_actives_cryptocurrencies",
        "day_gainers_cryptocurrencies",
        "day_losers_cryptocurrencies",
    }
    for idioma in i18n.IDIOMAS:
        for i in markets.DEL_DIA["cripto"]:
            assert "USD" in i18n.t(f"mercados.del_dia.{i}", idioma=idioma), (idioma, i)
