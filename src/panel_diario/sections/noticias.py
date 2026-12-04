"""Sección de noticias: titulares de los RSS de config.json, agrupados por pestaña."""

from __future__ import annotations

from typing import Any

from panel_diario.sections.base import Campo, Contexto, Seccion
from panel_diario.sources import noticias


def _validar(cfg: dict) -> list[str]:
    fuentes = cfg.get("fuentes")
    if not isinstance(fuentes, dict) or not any(fuentes.values()):
        return ["noticias.sin_fuentes"]
    return []


def _obtener(cfg: dict, ctx: Contexto) -> Any:
    # (titulares por pestaña, fuentes caídas): state.py guarda los titulares en la sección y las
    # caídas aparte, para el aviso del pie
    return noticias.obtener_noticias(cfg)


SECCION = Seccion(
    "noticias",
    _obtener,
    claves={"titulares_por_pestana": 8, "noticias_horas_max": 36},
    validar=_validar,
    pintor=True,
    grupo_ajustes="noticias",
    campos=(
        # Medios y pestañas: el widget rehace también sus fuentes y sus límites por pestaña
        Campo(
            "pestanas",
            "widget:medios",
            cubre=("fuentes", "medios_triats", "titulares_por_categoria", "max_per_font"),
        ),
        Campo("titulares_por_pestana", "entero", min=1, max=50),
        Campo("noticias_horas_max", "entero", min=1, max=720),
        Campo("prioridad_medios", "lista"),
        Campo("medios_excluidos", "lista"),
        Campo("paraules_excloses", "widget:excluidas"),
    ),
    # Sin prueba: probar_fuentes prueba cada RSS por separado (más útil que un total)
)
