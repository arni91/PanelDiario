"""Sección de agenda: eventos de hoy y de los próximos días de los calendarios iCal."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import agenda


def _urls(cfg: dict) -> list[str]:
    return [u for u in ((cfg.get("agenda") or {}).get("ical_urls") or []) if isinstance(u, str) and u.strip()]


def _validar(cfg: dict) -> list[str]:
    return [] if _urls(cfg) else ["agenda.sin_url"]


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return agenda.obtener_agenda(cfg)


def _resumen(r: Any) -> str:
    return f"{len(r.get('eventos', []))} eventos"


# No se prueba en probar_fuentes: su dirección es secreta y no debe salir en pantalla ni en el log
SECCION = Seccion(
    "agenda",
    _obtener,
    claves={"agenda": {"ical_urls": [], "dias": 7}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="agenda",
    campos=(
        Campo("agenda.ical_urls", "widget:ical"),
        Campo("agenda.dias", "entero", min=1, max=31),
    ),
    resumen=_resumen,
)
