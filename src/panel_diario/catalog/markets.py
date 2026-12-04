"""Catálogo público de borsa: índices, materias primas, divisas y listas de valores del día.

Los símbolos son los de Yahoo Finance. Ajustes ofrece estas listas; config.json guarda
los elegidos en "borsa".
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Index:
    """Un índice (o activo) que se sigue: símbolo de Yahoo, nombre corto y grupo.

    El nombre es el propio del índice («IBEX 35»); los genéricos («Or») tienen su texto en
    ui/i18n (borsa.indice.<símbolo>), igual que los grupos (borsa.grupo.<grupo>).
    """

    symbol: str
    name: str
    group: str  # id del grupo


INDICES: tuple[Index, ...] = (
    Index("^IBEX", "IBEX 35", "europa"),
    Index("^STOXX50E", "Euro Stoxx 50", "europa"),
    Index("^STOXX", "Stoxx Europe 600", "europa"),
    Index("^GDAXI", "DAX", "europa"),
    Index("^FCHI", "CAC 40", "europa"),
    Index("^FTSE", "FTSE 100", "europa"),
    Index("^GSPC", "S&P 500", "eeuu"),
    Index("^IXIC", "Nasdaq", "eeuu"),
    Index("^DJI", "Dow Jones", "eeuu"),
    Index("^N225", "Nikkei 225", "asia"),
    Index("GC=F", "Or", "materias"),
    Index("BZ=F", "Petroli Brent", "materias"),
    Index("EURUSD=X", "Euro / dòlar", "divisas"),
    Index("BTC-USD", "Bitcoin", "cripto"),
)

DEFAULT_INDICES = ("^IBEX", "^STOXX50E", "^GSPC", "^IXIC")

# Listas de valores del día de Yahoo Finance (mercado de EE. UU.): sus ids; el nombre que ve el
# usuario, en ui/i18n (borsa.lista.<id>)
MOVERS: tuple[str, ...] = ("day_gainers", "day_losers", "most_actives")

DEFAULT_MOVERS = ("day_gainers", "day_losers")


def find_index(symbol: str) -> Index | None:
    return next((i for i in INDICES if i.symbol == symbol), None)


# --- 6.1: listas de mercado (spec 003) ---------------------------------------------------------

# Listas del día de Yahoo (screeners) por lista de mercado: sus ids; el nombre, en ui/i18n
# (mercados.del_dia.<id>). Comprobadas el 2026-12-04; las de ETF solo existen para EE. UU.
DEL_DIA: dict[str, tuple[str, ...]] = {
    "acciones": ("day_gainers", "day_losers", "most_actives", "day_gainers_es", "day_losers_es", "most_actives_es"),
    "etf": ("most_actives_etfs",),
}

# Bolsa de Yahoo (sufijo del símbolo o código de bolsa de la búsqueda) -> prefijo de TradingView
_TV_SUFIJO = {"DE": "XETR", "MC": "BME", "L": "LSE", "MI": "MIL", "AS": "EURONEXT", "PA": "EURONEXT"}
_TV_BOLSA = {
    "GER": "XETR",
    "MCE": "BME",
    "NYQ": "NYSE",
    "NMS": "NASDAQ",
    "NGM": "NASDAQ",
    "NCM": "NASDAQ",
    "PCX": "AMEX",  # NYSE Arca: en TradingView, AMEX
    "LSE": "LSE",
    "MIL": "MIL",
    "AMS": "EURONEXT",
    "PAR": "EURONEXT",
}


def tradingview_de(simbolo: str, bolsa: str = "") -> str:
    """Símbolo de TradingView deducido del de Yahoo y su bolsa (spec 003, RF-17); "" si no se sabe.

    "VWCE.DE" -> "XETR:VWCE", "SAN.MC" -> "BME:SAN", "NVDA" de NMS -> "NASDAQ:NVDA",
    "BTC-EUR" (cripto) -> "BTCEUR" (TradingView lo resuelve sin bolsa).
    """
    if bolsa == "CCC" or (not bolsa and simbolo.endswith(("-EUR", "-USD"))):
        return simbolo.replace("-", "") if "-" in simbolo else ""
    if simbolo.startswith("^") or "=" in simbolo:
        return ""  # índices, futuros y divisas no siguen ninguna regla: van fijados en el catálogo
    base, _, sufijo = simbolo.partition(".")
    prefijo = _TV_SUFIJO.get(sufijo) if sufijo else _TV_BOLSA.get(bolsa)
    return f"{prefijo}:{base}" if prefijo and base else ""


@dataclass(frozen=True)
class Valor:
    """Un valor de catálogo de una lista de mercado (spec 003, RF-15): símbolo de Yahoo, nombre,
    símbolo de TradingView y grupo (en ui/i18n: mercados.grupo.<grupo>).

    El nombre es el propio («IBEX 35», «Inditex»); los genéricos («Or») tienen su texto en ui/i18n
    (mercados.valor.<símbolo>). Todos comprobados en Yahoo y en TradingView el 2026-12-04.
    """

    simbolo: str
    nombre: str
    tradingview: str
    grupo: str


# Índices, materias primas y divisas (los de 5.x sin Bitcoin, que pasa a Cripto)
CAT_INDICES: tuple[Valor, ...] = (
    Valor("^IBEX", "IBEX 35", "BME:IBC", "europa"),
    Valor("^STOXX50E", "Euro Stoxx 50", "TVC:SX5E", "europa"),
    Valor("^STOXX", "Stoxx Europe 600", "TVC:SXXP", "europa"),
    Valor("^GDAXI", "DAX", "XETR:DAX", "europa"),
    Valor("^FCHI", "CAC 40", "EURONEXT:PX1", "europa"),
    Valor("^FTSE", "FTSE 100", "TVC:UKX", "europa"),
    Valor("^GSPC", "S&P 500", "SP:SPX", "eeuu"),
    Valor("^IXIC", "Nasdaq", "NASDAQ:IXIC", "eeuu"),
    Valor("^DJI", "Dow Jones", "DJ:DJI", "eeuu"),
    Valor("^N225", "Nikkei 225", "TVC:NI225", "asia"),
    Valor("GC=F", "Or", "COMEX:GC1!", "materias"),
    Valor("BZ=F", "Petroli Brent", "ICEEUR:BRN1!", "materias"),
    Valor("EURUSD=X", "Euro / dòlar", "FX:EURUSD", "divisas"),
)

# Acciones: las de más peso del IBEX 35, del Euro Stoxx 50 y de EE. UU.
CAT_ACCIONES: tuple[Valor, ...] = (
    Valor("SAN.MC", "Banco Santander", "BME:SAN", "espana"),
    Valor("BBVA.MC", "BBVA", "BME:BBVA", "espana"),
    Valor("ITX.MC", "Inditex", "BME:ITX", "espana"),
    Valor("IBE.MC", "Iberdrola", "BME:IBE", "espana"),
    Valor("CABK.MC", "CaixaBank", "BME:CABK", "espana"),
    Valor("TEF.MC", "Telefónica", "BME:TEF", "espana"),
    Valor("REP.MC", "Repsol", "BME:REP", "espana"),
    Valor("AENA.MC", "Aena", "BME:AENA", "espana"),
    Valor("FER.MC", "Ferrovial", "BME:FER", "espana"),
    Valor("AMS.MC", "Amadeus", "BME:AMS", "espana"),
    Valor("ASML.AS", "ASML", "EURONEXT:ASML", "europa"),
    Valor("SAP.DE", "SAP", "XETR:SAP", "europa"),
    Valor("MC.PA", "LVMH", "EURONEXT:MC", "europa"),
    Valor("SIE.DE", "Siemens", "XETR:SIE", "europa"),
    Valor("TTE.PA", "TotalEnergies", "EURONEXT:TTE", "europa"),
    Valor("ALV.DE", "Allianz", "XETR:ALV", "europa"),
    Valor("OR.PA", "L'Oréal", "EURONEXT:OR", "europa"),
    Valor("AIR.PA", "Airbus", "EURONEXT:AIR", "europa"),
    Valor("SU.PA", "Schneider Electric", "EURONEXT:SU", "europa"),
    Valor("DTE.DE", "Deutsche Telekom", "XETR:DTE", "europa"),
    Valor("AAPL", "Apple", "NASDAQ:AAPL", "eeuu"),
    Valor("MSFT", "Microsoft", "NASDAQ:MSFT", "eeuu"),
    Valor("NVDA", "NVIDIA", "NASDAQ:NVDA", "eeuu"),
    Valor("AMZN", "Amazon", "NASDAQ:AMZN", "eeuu"),
    Valor("GOOGL", "Alphabet", "NASDAQ:GOOGL", "eeuu"),
    Valor("META", "Meta", "NASDAQ:META", "eeuu"),
    Valor("TSLA", "Tesla", "NASDAQ:TSLA", "eeuu"),
    Valor("AVGO", "Broadcom", "NASDAQ:AVGO", "eeuu"),
    Valor("BRK-B", "Berkshire Hathaway", "NYSE:BRK.B", "eeuu"),
    Valor("JPM", "JPMorgan Chase", "NYSE:JPM", "eeuu"),
)

# ETF: UCITS en Xetra (los 9 de 6.0 y algunos más) y los más negociados de EE. UU.
CAT_ETFS: tuple[Valor, ...] = (
    Valor("VWCE.DE", "Vanguard FTSE All-World", "XETR:VWCE", "ucits"),
    Valor("EUNL.DE", "iShares Core MSCI World", "XETR:EUNL", "ucits"),
    Valor("XDWD.DE", "Xtrackers MSCI World", "XETR:XDWD", "ucits"),
    Valor("IUSQ.DE", "iShares MSCI ACWI", "XETR:IUSQ", "ucits"),
    Valor("SPYI.DE", "SPDR MSCI ACWI IMI", "XETR:SPYI", "ucits"),
    Valor("SXR8.DE", "iShares Core S&P 500", "XETR:SXR8", "ucits"),
    Valor("VUAA.DE", "Vanguard S&P 500", "XETR:VUAA", "ucits"),
    Valor("SXRV.DE", "iShares Nasdaq 100", "XETR:SXRV", "ucits"),
    Valor("IS3N.DE", "iShares Core MSCI EM IMI", "XETR:IS3N", "ucits"),
    Valor("EUNK.DE", "iShares Core MSCI Europe", "XETR:EUNK", "ucits"),
    Valor("SXRT.DE", "iShares Core Euro Stoxx 50", "XETR:SXRT", "ucits"),
    Valor("XEON.DE", "Xtrackers EUR Overnight Rate Swap", "XETR:XEON", "ucits"),
    Valor("SPY", "SPDR S&P 500", "AMEX:SPY", "eeuu"),
    Valor("VOO", "Vanguard S&P 500", "AMEX:VOO", "eeuu"),
    Valor("IVV", "iShares Core S&P 500", "AMEX:IVV", "eeuu"),
    Valor("VTI", "Vanguard Total Stock Market", "AMEX:VTI", "eeuu"),
    Valor("QQQ", "Invesco QQQ", "NASDAQ:QQQ", "eeuu"),
)

# Cripto: las primeras por capitalización con par en EUR en Yahoo, sin monedas estables
CAT_CRIPTO: tuple[Valor, ...] = (
    Valor("BTC-EUR", "Bitcoin", "BTCEUR", "cripto"),
    Valor("ETH-EUR", "Ethereum", "ETHEUR", "cripto"),
    Valor("XRP-EUR", "XRP", "XRPEUR", "cripto"),
    Valor("BNB-EUR", "BNB", "BNBEUR", "cripto"),
    Valor("SOL-EUR", "Solana", "SOLEUR", "cripto"),
    Valor("TRX-EUR", "TRON", "TRXEUR", "cripto"),
    Valor("DOGE-EUR", "Dogecoin", "DOGEEUR", "cripto"),
    Valor("ADA-EUR", "Cardano", "ADAEUR", "cripto"),
    Valor("BCH-EUR", "Bitcoin Cash", "BCHEUR", "cripto"),
    Valor("LINK-EUR", "Chainlink", "LINKEUR", "cripto"),
    Valor("XLM-EUR", "Stellar", "XLMEUR", "cripto"),
    Valor("AVAX-EUR", "Avalanche", "AVAXEUR", "cripto"),
    Valor("LTC-EUR", "Litecoin", "LTCEUR", "cripto"),
    Valor("DOT-EUR", "Polkadot", "DOTEUR", "cripto"),
    Valor("HBAR-EUR", "Hedera", "HBAREUR", "cripto"),
)

CATALOGO: dict[str, tuple[Valor, ...]] = {
    "indices": CAT_INDICES,
    "acciones": CAT_ACCIONES,
    "etf": CAT_ETFS,
    "cripto": CAT_CRIPTO,
}


def del_catalogo(simbolo: str) -> Valor | None:
    """El valor del catálogo (de cualquier lista) con ese símbolo de Yahoo."""
    return next((v for valores in CATALOGO.values() for v in valores if v.simbolo == simbolo), None)
