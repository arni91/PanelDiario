"""Sección de avisos meteorológicos oficiales (MeteoAlarm), con su detalle por idioma."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import avisos


def _validar(cfg: dict) -> list[str]:
    a = cfg.get("avisos_meteo") or {}
    if a.get("activo", True) and not str(a.get("feed") or "").startswith("https://"):
        return ["avisos.sin_feed"]
    return []


def _obtener(cfg: dict, ctx: Contexto) -> list:
    return avisos.obtener_avisos(cfg)


def _resumen(r: Any) -> str:
    con_detalle = sum(1 for a in r if a.get("tipo") is not None)
    return f"{len(r)} avisos activos en tus zonas ({con_detalle} con detalle)"


SECCION = Seccion(
    "avisos",
    _obtener,
    claves={"avisos_meteo": {"activo": True, "feed": "", "zonas": [], "zonas_excluir": []}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="avisos",
    campos=(
        Campo("avisos_meteo.activo", "bool"),
        Campo("avisos_meteo.feed", "texto"),
        Campo("avisos_meteo.zonas", "lista"),
        Campo("avisos_meteo.zonas_excluir", "lista"),
    ),
    prueba="Avisos (MeteoAlarm/AEMET)",
    resumen=_resumen,
)
