"""Sección de carburantes: precio medio de cada combustible cerca de casa (Ministerio)."""

from __future__ import annotations

from typing import Any

from panel_diario.catalog import fuel
from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import carburants


def _validar(cfg: dict) -> list[str]:
    c = cfg.get("carburants") or {}
    if not c.get("activa"):
        return []  # desactivada: la fuente devuelve {"sin_configurar": True} y no se pinta
    return [] if c.get("provincia") in fuel.PROVINCES else ["carburants.sin_provincia"]


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return carburants.obtener_carburants(cfg)


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin activar"
    return ", ".join(f"{p['id']} {p['mitjana']} €" for p in r["preus"])


def _provincias() -> list[dict]:
    """Provincias con precios de carburantes, con su nombre en el idioma de la interfaz (RF-27)."""
    return [{"valor": k, "clave": f"carburants.provincia.{k}"} for k in fuel.PROVINCES]


SECCION = Seccion(
    "carburants",
    _obtener,
    claves={"carburants": {"activa": False, "provincia": ""}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="casa",
    campos=(
        Campo("carburants.activa", "bool"),
        Campo("carburants.provincia", "opcion", opciones=_provincias),
    ),
    prueba="Carburantes (Ministerio)",
    resumen=_resumen,
)
