"""Registro de secciones: la única lista de secciones del panel, en su orden por defecto.

Ninguna otra parte del código enumera secciones (spec 002, RF-1): recorren SECCIONES.
"""

from __future__ import annotations

from panel_diario.sections import agenda, aire, avisos, borsa, carburants, drawdown, esports, llum, plans, tiempo
from panel_diario.sections._legacy import LEGADO
from panel_diario.sections.base import Seccion

_DEFINIDAS = {
    s.id: s
    for s in [
        *LEGADO,
        *(m.SECCION for m in (agenda, aire, avisos, borsa, carburants, drawdown, esports, llum, plans, tiempo)),
    ]
}

# Orden por defecto = el del panel en 5.x
_ORDEN = [
    "avisos",
    "tiempo",
    "aire",
    "agenda",
    "plans",
    "llum",
    "carburants",
    "borsa",
    "drawdown",
    "esports",
    "noticias",
]
SECCIONES: list[Seccion] = [_DEFINIDAS[i] for i in _ORDEN]


def por_id() -> dict[str, Seccion]:
    return {s.id: s for s in SECCIONES}


def ordenadas(cfg: dict) -> list[Seccion]:
    """Las secciones en el orden de config.json ("secciones.orden"); las que no salen ahí (por
    ejemplo, una sección nueva de una versión posterior) van al final, en su orden por defecto."""
    orden = [i for i in ((cfg.get("secciones") or {}).get("orden") or []) if isinstance(i, str)]
    todas = por_id()
    primero = [todas[i] for i in dict.fromkeys(orden) if i in todas]
    return primero + [s for s in SECCIONES if s not in primero]


def ocultas(cfg: dict) -> set[str]:
    """Ids de las secciones que el usuario ha ocultado ("secciones.ocultas")."""
    return {i for i in ((cfg.get("secciones") or {}).get("ocultas") or []) if isinstance(i, str)}


def visibles(cfg: dict) -> list[Seccion]:
    """Las secciones que se muestran (y se piden a la red: RF-26), en orden."""
    fuera = ocultas(cfg)
    return [s for s in ordenadas(cfg) if s.id not in fuera]
