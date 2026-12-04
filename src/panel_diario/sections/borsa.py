"""Sección de borsa: índices elegidos y listas de valores del día (Yahoo Finance)."""

from __future__ import annotations

from typing import Any

from panel_diario import i18n
from panel_diario.catalog import markets as catalogo
from panel_diario.sections.base import Campo, Contexto, Seccion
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


def _indices() -> list[dict]:
    """Índices con su grupo. Las claves de ui/i18n las traduce la ventana (cambia de idioma sin Python)."""

    def nombre(i: catalogo.Index) -> dict:  # el propio («IBEX 35») o, si es genérico («Or»), su clave
        clave = f"borsa.indice.{i.symbol}"
        return {"clave": clave} if i18n.existe(clave) else {"texto": i.name}

    return [{"valor": i.symbol, **nombre(i), "grupo_clave": f"borsa.grupo.{i.group}"} for i in catalogo.INDICES]


def _listas() -> list[dict]:
    return [{"valor": k, "clave": f"borsa.lista.{k}"} for k in catalogo.MOVERS]


SECCION = Seccion(
    "borsa",
    _obtener,
    claves={"borsa": {"indexs": [], "moviments": []}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="mercados",
    campos=(
        Campo("borsa.indexs", "lista", opciones=_indices),
        Campo("borsa.moviments", "lista", opciones=_listas),
    ),
    prueba="Borsa (Yahoo Finance)",
    resumen=_resumen,
)
