"""Migraciones de config.json: cada una pasa de la versión de formato N a la N+1.

Son funciones puras: reciben una copia y solo cambian lo suyo; las claves que no conocen se
conservan (spec 002, RF-6). Un config.json sin "config_version" es de 5.x: versión 1.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping

Migracion = Callable[[dict], dict]

CLAVE_VERSION = "config_version"

# Versión N -> función que pasa de N a N+1. La 1 -> 2 (6.0) se activa al acabar la spec 002.
MIGRACIONES: dict[int, Migracion] = {}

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
