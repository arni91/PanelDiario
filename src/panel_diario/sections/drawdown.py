"""Sección de caídas de un ETF desde su máximo y aportaciones extra (Yahoo Finance)."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import drawdown


def _validar(cfg: dict) -> list[str]:
    niveles = (cfg.get("drawdown") or {}).get("niveles") or []
    if any(not isinstance(n.get("caida"), int | float) or n["caida"] >= 0 for n in niveles):
        return ["drawdown.nivel_invalido"]  # cada nivel, una caída negativa en %
    return []


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return drawdown.obtener_drawdown(cfg, ctx.datos_dir / "drawdown.json")


def _intervalo(cfg: dict) -> int:
    # La propia fuente evita pedir el precio más a menudo (caché en drawdown.json)
    return int((cfg.get("drawdown") or {}).get("actualizar_minutos", 30))


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin ticker en config.json"
    return (
        f"{r['precio']} {r['moneda']} · máximo {r['maximo']} ({r['fecha_maximo']}) · "
        f"caída {r['caida']} % · histórico desde {r['primer_dato']}"
    )


SECCION = Seccion(
    "drawdown",
    _obtener,
    claves={"drawdown": {"ticker": "", "nombre": "", "actualizar_minutos": 30, "recalcular_dias": 7}},
    validar=_validar,
    intervalo=_intervalo,
    pintor=True,
    grupo_ajustes="mercados",
    campos=(
        Campo("drawdown.ticker", "widget:ticker", cubre=("drawdown.nombre",)),
        Campo("drawdown.niveles", "widget:niveles"),
        Campo("drawdown.actualizar_minutos", "entero", min=5, max=1440),
        Campo("drawdown.recalcular_dias", "entero", min=1, max=90),
    ),
    prueba="Caídas del ETF (Yahoo Finance)",
    resumen=_resumen,
)
