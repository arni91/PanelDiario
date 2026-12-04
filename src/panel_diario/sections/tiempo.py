"""Sección del tiempo: actual, próximas 12 horas y 6 días de la ubicación de config.json."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Contexto, Seccion
from panel_diario.sources import tiempo


def _validar(cfg: dict) -> list[str]:
    u = cfg.get("ubicacion")
    if not isinstance(u, dict) or not all(isinstance(u.get(k), (int, float)) for k in ("lat", "lon")):
        return ["tiempo.sin_ubicacion"]
    return []


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return tiempo.obtener_tiempo(cfg)


def _resumen(r: Any) -> str:
    return f"{r['temp']}° {tiempo.texto(r['codigo'])}"


SECCION = Seccion(
    "tiempo",
    _obtener,
    validar=_validar,
    pintor=True,
    grupo_ajustes="general",
    prueba="Tiempo (Open-Meteo)",
    resumen=_resumen,
)
