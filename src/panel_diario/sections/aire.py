"""Sección de calidad del aire y polen (Open-Meteo)."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import aire


def _validar(cfg: dict) -> list[str]:
    if not (cfg.get("aire") or {}).get("activa"):
        return []  # desactivada: la fuente devuelve {"sin_configurar": True} y no se pinta
    u = cfg.get("ubicacion") or {}
    return [] if "lat" in u and "lon" in u else ["aire.sin_ubicacion"]


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return aire.obtener_aire(cfg)


def _resumen(r: Any) -> str:
    return "sin activar" if r.get("sin_configurar") else f"ICA {r['ica']} · {len(r['pollen'])} pólenes"


SECCION = Seccion(
    "aire",
    _obtener,
    claves={"aire": {"activa": False}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="casa",
    campos=(Campo("aire.activa", "bool"),),
    prueba="Aire y polen (Open-Meteo)",
    resumen=_resumen,
)
