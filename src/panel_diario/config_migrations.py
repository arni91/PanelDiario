"""Migraciones de config.json: cada una pasa de la versión de formato N a la N+1.

Son funciones puras: reciben una copia y solo cambian lo suyo; las claves que no conocen se
conservan (spec 002, RF-6). Un config.json sin "config_version" es de 5.x: versión 1.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping

Migracion = Callable[[dict], dict]

CLAVE_VERSION = "config_version"

# --- 1 -> 2 (6.0, spec 002 RF-10 y RF-16) ---------------------------------------------------
# Lo de 5.x va escrito aquí, no leído del registro ni de ui/i18n: una migración no cambia aunque
# cambien después las secciones o los textos.

# Orden de las secciones en el panel de 5.x
ORDEN_5X = (
    "avisos",
    "tiempo",
    "aire",
    "agenda",
    "plans",
    "llum",
    "carburants",
    "borsa",
    "drawdown",
    "esports",
    "noticias",
)
# Nombre que 5.x guardaba en cada pestaña del catálogo (siempre en catalán)
PESTANAS_5X = {
    "portades": "Portades",
    "politica": "Política",
    "economia": "Economia",
    "internacional": "Internacional",
    "cultura": "Cultura",
    "tecnologia": "Tecnologia",
    "ia": "IA",
    "ciencia": "Ciència",
    "esports": "Esports",
}


def _v1_a_v2(cfg: dict) -> dict:
    """5.x -> 6.0: sin traducción; en catalán (el que ya ve el usuario, aunque Windows esté en otro);
    las pestañas del catálogo sin su nombre (sale en el idioma elegido) salvo las renombradas; y el
    orden y la visibilidad de las secciones, los de 5.x (todas, en su orden)."""
    cfg.pop("traduccio", None)
    cfg.setdefault("idioma", "ca")
    for p in cfg.get("pestanas") or []:
        if isinstance(p, dict) and str(p.get("nombre", "")).strip() == PESTANAS_5X.get(str(p.get("id"))):
            del p["nombre"]
    cfg.setdefault("secciones", {"orden": list(ORDEN_5X), "ocultas": []})
    return cfg


# Versión N -> función que pasa de N a N+1
MIGRACIONES: dict[int, Migracion] = {1: _v1_a_v2}

VERSION_FORMATO = 1 + len(MIGRACIONES)  # versión que escribe y entiende esta aplicación


class VersionInvalida(ValueError):
    """config_version no es un entero positivo."""


def version_de(cfg: dict) -> int:
    """Versión de formato de un config.json (1 si no la lleva)."""
    v = cfg.get(CLAVE_VERSION, 1)
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise VersionInvalida(repr(v))
    return v


def migrar(cfg: dict, hasta: int | None = None, migraciones: Mapping[int, Migracion] | None = None) -> dict:
    """Copia de cfg migrada paso a paso hasta la versión `hasta` (por defecto, VERSION_FORMATO);
    si ya está ahí o más arriba, igual."""
    pasos = MIGRACIONES if migraciones is None else migraciones
    hasta = VERSION_FORMATO if hasta is None else hasta
    nuevo = copy.deepcopy(cfg)
    v = version_de(nuevo)
    while v < hasta:
        nuevo = pasos[v](copy.deepcopy(nuevo))
        v += 1
        nuevo[CLAVE_VERSION] = v
    return nuevo
