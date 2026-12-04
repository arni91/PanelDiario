"""Adaptador temporal (spec 002, fase 4): las secciones que aún no tienen su propio módulo.

Envuelve las fuentes tal como están y deja que las pinte panel.js. Cada sección sale de aquí al
pasar a su módulo (fase 6), y este fichero se borra cuando no queda ninguna.
"""

from __future__ import annotations

from panel_diario.sections.base import Seccion
from panel_diario.sources import (
    agenda,
    aire,
    avisos,
    carburants,
    drawdown,
    llum,
    markets,
    noticias,
    plans,
    sports,
    tiempo,
)


def _si(valor: object) -> str:
    return "sí" if valor else "no"


def _sin(r: dict) -> bool:
    return bool(r.get("sin_configurar") or r.get("sin_clave") or r.get("sin_url"))


def _drawdown(r: dict) -> str:
    if _sin(r):
        return "sin ticker en config.json"
    return (
        f"{r['precio']} {r['moneda']} · máximo {r['maximo']} ({r['fecha_maximo']}) · "
        f"caída {r['caida']} % · histórico desde {r['primer_dato']}"
    )


def _intervalo_drawdown(cfg: dict) -> int:
    return int((cfg.get("drawdown") or {}).get("actualizar_minutos", 30))


LEGADO: list[Seccion] = [
    Seccion(
        "avisos",
        lambda cfg, ctx: avisos.obtener_avisos(cfg),
        prueba="Avisos (MeteoAlarm/AEMET)",
        resumen=lambda r: f"{len(r)} avisos activos en tus zonas",
    ),
    Seccion(
        "tiempo",
        lambda cfg, ctx: tiempo.obtener_tiempo(cfg),
        prueba="Tiempo (Open-Meteo)",
        resumen=lambda r: f"{r['temp']}° {r['texto']}",
    ),
    Seccion(
        "aire",
        lambda cfg, ctx: aire.obtener_aire(cfg),
        prueba="Aire y polen (Open-Meteo)",
        resumen=lambda r: "sin activar" if _sin(r) else f"ICA {r['ica']} · {len(r['pollen'])} pólenes",
    ),
    # La agenda no se prueba: su URL es secreta y no debe salir en pantalla ni en el log
    Seccion("agenda", lambda cfg, ctx: agenda.obtener_agenda(cfg)),
    Seccion(
        "plans",
        lambda cfg, ctx: plans.obtener_plans(cfg),
        prueba="Planes (Agenda Cultural de Catalunya)",
        resumen=lambda r: (
            "sin activar"
            if _sin(r)
            else f"a {r['radi_km']} km: {len(r['per_a_tu'])} per a tu, {len(r['tot'])} en total"
        ),
    ),
    Seccion(
        "llum",
        lambda cfg, ctx: llum.obtener_llum(cfg),
        prueba="Luz (Red Eléctrica)",
        resumen=lambda r: "sin activar" if _sin(r) else f"ahora {r['ara']} €/kWh · {len(r['hores'])} horas",
    ),
    Seccion(
        "carburants",
        lambda cfg, ctx: carburants.obtener_carburants(cfg),
        prueba="Carburantes (Ministerio)",
        resumen=lambda r: "sin activar" if _sin(r) else ", ".join(f"{p['nom']} {p['mitjana']} €" for p in r["preus"]),
    ),
    Seccion(
        "borsa",
        lambda cfg, ctx: markets.obtener_borsa(cfg),
        prueba="Borsa (Yahoo Finance)",
        resumen=lambda r: (
            "sin borsa en config.json"
            if _sin(r)
            else f"{len(r['indexs'])} índices · {len(r['moviments'])} listas del día"
        ),
    ),
    Seccion(
        "drawdown",
        lambda cfg, ctx: drawdown.obtener_drawdown(cfg, ctx.datos_dir / "drawdown.json"),
        intervalo=_intervalo_drawdown,
        prueba="Caídas del ETF (Yahoo Finance)",
        resumen=_drawdown,
    ),
    Seccion(
        "esports",
        lambda cfg, ctx: sports.obtener_esports(cfg),
        prueba="Esports (ESPN y MotoGP)",
        resumen=lambda r: (
            "sin esports en config.json"
            if _sin(r)
            else f"{len(r['equips'])} equipos · F1: {_si(r['f1'])} · MotoGP: {_si(r['motogp'])}"
        ),
    ),
    # Noticias: probar_fuentes prueba cada RSS por separado (más útil que un total)
    Seccion("noticias", lambda cfg, ctx: noticias.obtener_noticias(cfg)),
]
