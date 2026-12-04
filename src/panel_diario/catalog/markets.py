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
