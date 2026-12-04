"""Catálogo público de borsa: índices, materias primas, divisas y listas de valores del día.

Los símbolos son los de Yahoo Finance. El asistente ofrece estas listas; config.json guarda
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
