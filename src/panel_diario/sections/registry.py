"""Registro de secciones: la única lista de secciones del panel, en su orden por defecto.

Ninguna otra parte del código enumera secciones: recorren SECCIONES.
"""

from __future__ import annotations

from panel_diario.catalog import markets as catalogo_mercados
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

# Orden por defecto = el del panel en 5.x, con las listas de mercado de 6.1 en el sitio de «Borsa»;
# las caídas, sin tarjeta desde 6.3, siguen en la lista pero no cuentan en el orden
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


def con_tarjeta() -> list[Seccion]:
    """Las secciones con tarjeta propia en el panel, en su orden por defecto."""
    return [s for s in SECCIONES if s.tarjeta]


def ordenadas(cfg: dict) -> list[Seccion]:
    """Las secciones con tarjeta en el orden de config.json ("secciones.orden"); las que no salen
    ahí (por ejemplo, una sección nueva de una versión posterior) van al final, en su orden por defecto."""
    orden = [i for i in ((cfg.get("secciones") or {}).get("orden") or []) if isinstance(i, str)]
    todas = {s.id: s for s in con_tarjeta()}
    primero = [todas[i] for i in dict.fromkeys(orden) if i in todas]
    return primero + [s for s in con_tarjeta() if s not in primero]


def ocultas(cfg: dict) -> set[str]:
    """Ids de las secciones que el usuario ha ocultado ("secciones.ocultas")."""
    return {i for i in ((cfg.get("secciones") or {}).get("ocultas") or []) if isinstance(i, str)}


def visibles(cfg: dict) -> list[Seccion]:
    """Las secciones con tarjeta que se muestran, en orden."""
    fuera = ocultas(cfg)
    return [s for s in ordenadas(cfg) if s.id not in fuera]


def _simbolos(cfg: dict, lista: str) -> set[str]:
    valores = (cfg.get(lista) or {}).get("valores") or []
    return {str(v.get("simbolo") or "").strip() for v in valores if isinstance(v, dict)}


def reparto_caidas(cfg: dict) -> dict[str, list[str]]:
    """En qué tarjeta sale cada valor seguido: en la primera lista de
    mercado visible, en el orden del panel, que lo contiene; dentro de ella, en el orden en que se
    marcó. Si no está en ninguna lista visible (oculta, o ya en ninguna), no sale."""
    seguidos = (cfg.get("drawdown") or {}).get("seguidos") or []
    listas = [(s.id, _simbolos(cfg, s.id)) for s in visibles(cfg) if s.id in catalogo_mercados.CATALOGO]
    reparto: dict[str, list[str]] = {}
    for seguido in seguidos:
        simbolo = str(seguido.get("simbolo") or "").strip() if isinstance(seguido, dict) else ""
        lista = next((i for i, simbolos in listas if simbolo and simbolo in simbolos), None)
        if lista and simbolo not in reparto.get(lista, []):
            reparto.setdefault(lista, []).append(simbolo)
    return reparto


def por_pedir(cfg: dict) -> list[Seccion]:
    """Lo que se pide a la red: las visibles y, sin tarjeta, las caídas si alguno
    de sus valores sale en una lista visible (con su propio intervalo)."""
    extra = [por_id()["drawdown"]] if reparto_caidas(cfg) else []
    return visibles(cfg) + extra
