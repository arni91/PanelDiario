"""Contrato de una sección del panel (spec 002, RF-1): todo lo que el resto necesita saber de ella."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Intervalo de las secciones que siguen el general de config.json ("actualizar_minutos")
GENERAL = "general"


@dataclass(frozen=True)
class Contexto:
    """Lo que una sección necesita además de config.json para pedir sus datos."""

    datos_dir: Path  # carpeta de datos del panel (cachés propias, como la del ETF)


def _sin_errores(cfg: dict) -> list[str]:
    return []


def _resumen_generico(datos: Any) -> str:
    return f"{len(datos)} elementos" if isinstance(datos, (list, dict)) else "datos recibidos"


@dataclass(frozen=True)
class Seccion:
    """Definición de una sección.

    - id: el de config.json, cache.json, demo.json, el <section> del panel y su pintor JS.
    - obtener: pide los datos (a una fuente de sources/); lanza excepción si falla.
    - claves: claves de config.json de la sección y su valor por defecto.
    - validar: claves de texto de los errores de su parte de config.json (vacío = válida).
    - intervalo: GENERAL o una función cfg -> minutos.
    - pintor: True si tiene su pintor en ui/panel/sections/<id>.js; False mientras la pinta panel.js
      (adaptador temporal de la spec 002, fase 4: desaparece al pasar todas las secciones).
    - grupo_ajustes: grupo de la ventana de Ajustes donde salen sus controles.
    - prueba: nombre en probar_fuentes ("" = no se prueba) y resumen de sus datos.
    """

    id: str
    obtener: Callable[[dict, Contexto], Any]
    claves: Mapping[str, Any] = field(default_factory=dict)
    validar: Callable[[dict], list[str]] = _sin_errores
    intervalo: str | Callable[[dict], int] = GENERAL
    pintor: bool = False
    grupo_ajustes: str = ""
    prueba: str = ""
    resumen: Callable[[Any], str] = _resumen_generico
