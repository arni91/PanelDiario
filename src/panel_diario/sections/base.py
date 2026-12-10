"""Contrato de una sección del panel: todo lo que el resto necesita saber de ella."""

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


@dataclass(frozen=True)
class Campo:
    """Un control de la ventana de Ajustes: una clave de config.json.

    - ruta: la clave, con puntos ("plans.radi_km"). Su texto es ajustes.campo.<ruta> y, si
      existe, su ayuda ajustes.ayuda.<ruta>.
    - tipo: bool, entero, texto, opcion (una de `opciones`), lista (varias de `opciones` o, sin
      ellas, textos libres) o widget:<nombre> (ui/settings/widgets/<nombre>.js, lógica propia).
    - min y max: límites de un entero (también los comprueba Python al guardar).
    - opciones: función que da [{"valor", "texto", "grupo"?}] en el idioma actual.
    - cubre: otras claves que escribe un widget además de la suya (p. ej. la ciudad, los avisos).
    """

    ruta: str
    tipo: str
    min: int | None = None
    max: int | None = None
    opciones: Callable[[], list[dict]] | None = None
    cubre: tuple[str, ...] = ()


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
    - validar: claves de texto de los errores de su parte de config.json (vacío = válida). Las
      que acaban en ".sin_<algo>" dicen que falta un dato: la sección queda «por configurar» y
      Ajustes deja guardar. Las demás son un valor erróneo: Ajustes no guarda.
    - intervalo: GENERAL (el de config.json, "actualizar_minutos") o una función cfg -> minutos.
    - pintor: True si tiene su pintor en ui/panel/sections/<id>.js (el panel lo carga por su id).
    - tarjeta: False si no tiene tarjeta propia (las caídas, que se pintan en su
      lista): no sale en el orden ni en la visibilidad, y se pide solo si hace falta (por_pedir).
    - grupo_ajustes: grupo de la ventana de Ajustes donde salen sus controles (`campos`).
    - prueba: nombre en probar_fuentes ("" = no se prueba) y resumen de sus datos.
    """

    id: str
    obtener: Callable[[dict, Contexto], Any]
    claves: Mapping[str, Any] = field(default_factory=dict)
    validar: Callable[[dict], list[str]] = _sin_errores
    intervalo: str | Callable[[dict], int] = GENERAL
    pintor: bool = False
    tarjeta: bool = True
    grupo_ajustes: str = ""
    campos: tuple[Campo, ...] = ()
    prueba: str = ""
    resumen: Callable[[Any], str] = _resumen_generico
