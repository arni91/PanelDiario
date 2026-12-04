"""Sección de planes cerca de casa (Agenda Cultural de Catalunya)."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Contexto, Seccion
from panel_diario.sources import plans


def _validar(cfg: dict) -> list[str]:
    # Desactivada no es «sin configurar»: la fuente devuelve {"sin_configurar": True} y no se pinta
    if not (cfg.get("plans") or {}).get("activa"):
        return []
    u = cfg.get("ubicacion") or {}
    return [] if "lat" in u and "lon" in u else ["plans.sin_ubicacion"]


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return plans.obtener_plans(cfg)


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin activar"
    return f"a {r['radi_km']} km: {len(r['per_a_tu'])} per a tu, {len(r['tot'])} en total"


SECCION = Seccion(
    "plans",
    _obtener,
    claves={"plans": {"activa": False, "radi_km": 20, "dies": 7, "interessos": [], "paraules": []}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="plans",
    prueba="Planes (Agenda Cultural de Catalunya)",
    resumen=_resumen,
)
