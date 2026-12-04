"""Textos de la interfaz en el idioma elegido (spec 002, RF-11 a RF-16).

Una sola fuente por idioma: ui/i18n/<idioma>.json, claves planas con puntos ("pie.todo_en_orden")
y variables entre llaves ("{hora}"). Los plurales van en dos claves, <clave>_one y <clave>_other,
y se eligen con la variable n. La interfaz JS (ui/common/i18n.js) recibe los mismos textos por el
puente con Python, así que no hay otra copia.
"""

from __future__ import annotations

import json
import logging
import re
from functools import cache
from pathlib import Path
from typing import Any

log = logging.getLogger("panel")

DIR = Path(__file__).parent / "ui" / "i18n"
IDIOMAS = ("ca", "es", "en")
POR_DEFECTO = "en"  # si Windows está en un idioma que el panel no tiene (spec 002, decisión 3)

_actual = "ca"  # lo fija app.py al arrancar con idioma_de(cfg); "ca" hasta entonces (y en los tests)
_VARIABLE = re.compile(r"\{(\w+)\}")


@cache
def textos(idioma: str) -> dict[str, str]:
    """Todos los textos de un idioma (se leen una vez)."""
    return json.loads((DIR / f"{idioma}.json").read_text(encoding="utf-8"))


def idioma() -> str:
    return _actual


def cambiar(nuevo: str) -> None:
    global _actual
    _actual = nuevo if nuevo in IDIOMAS else POR_DEFECTO


def por_defecto() -> str:
    """El idioma de Windows si el panel lo tiene; si no, inglés (RF-14)."""
    from panel_diario.desktop.win32 import idioma_windows  # aquí: win32 importa pywebview

    return idioma_windows() or POR_DEFECTO


def idioma_de(cfg: dict | None) -> str:
    """El idioma de config.json ("idioma") o, si no hay o no es válido, el de por defecto."""
    elegido = (cfg or {}).get("idioma")
    return elegido if elegido in IDIOMAS else por_defecto()


def existe(clave: str, idioma: str | None = None) -> bool:
    return clave in textos(idioma or _actual)


def t(clave: str, idioma: str | None = None, **variables: Any) -> str:
    """El texto de `clave` en el idioma actual (o en `idioma`) con sus variables sustituidas.

    Con la variable n, si existen <clave>_one y <clave>_other, elige el plural. Una clave que
    no existe devuelve la propia clave (y lo apunta en el log): mejor un texto raro que un fallo.
    """
    tabla = textos(idioma or _actual)
    if "n" in variables and f"{clave}_one" in tabla:
        clave = f"{clave}_one" if variables["n"] == 1 else f"{clave}_other"
    texto = tabla.get(clave)
    if texto is None:
        log.warning("Falta el texto %s (%s)", clave, idioma or _actual)
        return clave
    # Solo las variables conocidas: un texto puede llevar llaves literales («{ ... }»)
    return _VARIABLE.sub(lambda m: str(variables[m[1]]) if m[1] in variables else m[0], texto)
