"""Adaptador temporal (spec 002, fase 4): las secciones que aún no tienen su propio módulo.

Envuelve las fuentes tal como están y deja que las pinte panel.js. Cada sección sale de aquí al
pasar a su módulo (fase 6), y este fichero se borra cuando no queda ninguna.
"""

from __future__ import annotations

from panel_diario.sections.base import Seccion
from panel_diario.sources import (
    noticias,
)


def _sin(r: dict) -> bool:
    return bool(r.get("sin_configurar") or r.get("sin_clave") or r.get("sin_url"))


LEGADO: list[Seccion] = [
    # Noticias: probar_fuentes prueba cada RSS por separado (más útil que un total)
    Seccion("noticias", lambda cfg, ctx: noticias.obtener_noticias(cfg)),
]
