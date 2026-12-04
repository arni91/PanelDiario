"""Fábrica de las listas de mercado (spec 003): Índices, Acciones, ETF y Cripto son la misma
sección con otro catálogo, otras listas del día y otro icono; cada una, en su módulo."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from panel_diario.catalog import markets as catalogo
from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import markets


def _validar(lista: str) -> Callable[[dict], list[str]]:
    def validar(cfg: dict) -> list[str]:
        conf = cfg.get(lista) or {}
        valores = conf.get("valores") or []
        del_dia = conf.get("del_dia") or []
        errores = []
        if any(not isinstance(v, dict) or not str(v.get("simbolo") or "").strip() for v in valores):
            errores.append("mercados.valor_invalido")
        if any(i not in catalogo.DEL_DIA.get(lista, ()) for i in del_dia):
            errores.append("mercados.lista_desconocida")
        if not valores and not del_dia:
            errores.append("mercados.sin_valores")  # «por configurar» (RF-1): no impide guardar
        return errores

    return validar


def _del_dia(lista: str) -> Callable[[], list[dict]]:
    def opciones() -> list[dict]:
        return [{"valor": i, "clave": f"mercados.del_dia.{i}"} for i in catalogo.DEL_DIA[lista]]

    return opciones


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin valores en config.json"
    return f"{len(r['valores'])} valores · {len(r['del_dia'])} listas del día"


def seccion(lista: str, prueba: str) -> Seccion:
    """La definición de la lista de mercado `lista` (indices, acciones, etf o cripto)."""
    con_del_dia = lista in catalogo.DEL_DIA
    claves: dict[str, Any] = {"valores": []}
    campos = [Campo(f"{lista}.valores", "widget:valores")]
    if con_del_dia:
        claves["del_dia"] = []
        campos.append(Campo(f"{lista}.del_dia", "lista", opciones=_del_dia(lista)))

    def obtener(cfg: dict, ctx: Contexto) -> dict:
        return markets.obtener_lista(cfg, lista)

    return Seccion(
        lista,
        obtener,
        claves={lista: claves},
        validar=_validar(lista),
        pintor=True,
        grupo_ajustes="mercados",
        campos=tuple(campos),
        prueba=prueba,
        resumen=_resumen,
    )
