"""Sección del precio de la luz (PVPC de Red Eléctrica)."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import llum


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return llum.obtener_llum(cfg)


def _resumen(r: Any) -> str:
    return "sin activar" if r.get("sin_configurar") else f"ahora {r['ara']} €/kWh · {len(r['hores'])} horas"


SECCION = Seccion(
    "llum",
    _obtener,
    claves={"llum": {"activa": False}},
    pintor=True,
    grupo_ajustes="casa",
    campos=(Campo("llum.activa", "bool"),),
    prueba="Luz (Red Eléctrica)",
    resumen=_resumen,
)
