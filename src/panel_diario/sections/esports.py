"""Sección de deportes: equipos elegidos (ESPN), Fórmula 1 (ESPN) y MotoGP (motogp.com)."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import sports


def _validar(cfg: dict) -> list[str]:
    equipos = (cfg.get("esports") or {}).get("equips", [])
    if any(not (e.get("lliga") and e.get("id")) for e in equipos):
        return ["esports.equipo_incompleto"]  # cada equipo necesita su liga y su id de ESPN
    return []


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return sports.obtener_esports(cfg)


def _si(valor: object) -> str:
    return "sí" if valor else "no"


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin esports en config.json"
    return f"{len(r['equips'])} equipos · F1: {_si(r['f1'])} · MotoGP: {_si(r['motogp'])}"


SECCION = Seccion(
    "esports",
    _obtener,
    claves={"esports": {"equips": [], "f1": False, "motogp": False}},
    validar=_validar,
    pintor=True,
    grupo_ajustes="deportes",
    campos=(Campo("esports.equips", "widget:equipos", cubre=("esports.f1", "esports.motogp")),),
    prueba="Esports (ESPN y MotoGP)",
    resumen=_resumen,
)
