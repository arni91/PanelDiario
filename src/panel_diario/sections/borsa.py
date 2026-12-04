"""Sección de borsa: índices elegidos y listas de valores del día (Yahoo Finance)."""

from __future__ import annotations

from typing import Any

from panel_diario.catalog import markets as catalogo
from panel_diario.sections.base import Contexto, Seccion
from panel_diario.sources import markets


def _validar(cfg: dict) -> list[str]:
    b = cfg.get("borsa") or {}
    errores = []
    if any(catalogo.find_index(s) is None for s in b.get("indexs", [])):
        errores.append("borsa.indice_desconocido")
    if any(s not in catalogo.MOVERS for s in b.get("moviments", [])):
        errores.append("borsa.lista_desconocida")
    return errores


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return markets.obtener_borsa(cfg)


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin borsa en config.json"
    return f"{len(r['indexs'])} índices · {len(r['moviments'])} listas del día"


SECCION = Seccion(
    "borsa",
    _obtener,
    claves={"borsa": {"indexs": [], "moviments": []}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="mercados",
    prueba="Borsa (Yahoo Finance)",
    resumen=_resumen,
)
