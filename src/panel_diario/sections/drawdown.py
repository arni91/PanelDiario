"""Seguimiento de caídas: de cada valor seguido, la caída desde su máximo histórico y la
aportación extra que toca según sus niveles (Yahoo Finance). Sin tarjeta propia: cada valor se pinta
al final de la tarjeta de su lista de mercado (registry.reparto_caidas)."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import drawdown


def _validar(cfg: dict) -> list[str]:
    seguidos = (cfg.get("drawdown") or {}).get("seguidos") or []
    if any(not isinstance(s, dict) or not str(s.get("simbolo") or "").strip() for s in seguidos):
        return ["mercados.valor_invalido"]
    niveles = [n for s in seguidos if isinstance(s, dict) for n in s.get("niveles") or []]
    if any(not isinstance(n, dict) or not isinstance(n.get("caida"), int | float) or n["caida"] >= 0 for n in niveles):
        return ["drawdown.nivel_invalido"]  # cada nivel, una caída negativa en %
    return []


def _obtener(cfg: dict, ctx: Contexto) -> dict:
    return drawdown.obtener_drawdown(cfg, ctx.datos_dir / "drawdown.json")


def _intervalo(cfg: dict) -> int:
    # La propia fuente evita pedir el precio más a menudo (caché en drawdown.json)
    return int((cfg.get("drawdown") or {}).get("actualizar_minutos", 30))


def _resumen(r: Any) -> str:
    if r.get("sin_configurar"):
        return "sin valores seguidos en config.json"
    return " | ".join(
        f"{v['ticker']} {v['precio']} {v['moneda']} · máximo {v['maximo']} ({v['fecha_maximo']}) · caída {v['caida']} %"
        for v in r["valores"]
    )


SECCION = Seccion(
    "drawdown",
    _obtener,
    claves={"drawdown": {"seguidos": [], "actualizar_minutos": 30, "recalcular_dias": 7}},
    validar=_validar,
    intervalo=_intervalo,
    tarjeta=False,
    grupo_ajustes="mercados",
    campos=(
        Campo("drawdown.seguidos", "widget:seguidos"),
        Campo("drawdown.actualizar_minutos", "entero", min=5, max=1440),
        Campo("drawdown.recalcular_dias", "entero", min=1, max=90),
    ),
    prueba="Caídas (Yahoo Finance)",
    resumen=_resumen,
)
