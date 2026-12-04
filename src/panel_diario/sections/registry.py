"""Registro de secciones: la única lista de secciones del panel, en su orden por defecto.

Ninguna otra parte del código enumera secciones (spec 002, RF-1): recorren SECCIONES.
"""

from __future__ import annotations

from panel_diario.sections import (
    acciones,
    agenda,
    aire,
    avisos,
    carburants,
    cripto,
    drawdown,
    esports,
    etf,
    indices,
    llum,
    noticias,
    plans,
    tiempo,
)
from panel_diario.sections.base import Seccion

_MODULOS = (
    acciones, agenda, aire, avisos, carburants, cripto, drawdown, esports, etf, indices, llum, noticias, plans, tiempo,
)  # fmt: skip
_DEFINIDAS = {m.SECCION.id: m.SECCION for m in _MODULOS}

# Orden por defecto = el del panel en 5.x, con las listas de mercado de 6.1 en el sitio de «Borsa»
_ORDEN = [
    "avisos",
    "tiempo",
    "aire",
    "agenda",
    "plans",
    "llum",
    "carburants",
    "indices",
    "acciones",
    "etf",
    "cripto",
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
