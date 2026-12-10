"""Comprobación del panel real al arrancar (6.2.1): mira en la propia página si tiene textos, datos de
Python y títulos traducidos, y deja el resultado en el log y en comprobacion.json (lo lee instalar.bat).
"""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

log = logging.getLogger("panel")

FICHERO = "comprobacion.json"

# Lo que la página tiene de verdad: I18n y D son variables globales del panel (ui/panel/panel.js)
ESTADO_PAGINA = """JSON.stringify({
  textos: typeof I18n === "undefined" ? 0 : Object.keys(I18n.textos || {}).length,
  version: typeof D === "undefined" || !D ? null : (D.version || null),
  titulos: [...document.querySelectorAll("main > section.card:not(.oculta) h3")]
    .map(h => ((h.firstChild && h.firstChild.textContent) || "").trim()).filter(Boolean),
})"""

# Un título que es una clave de traducción sin texto («tiempo.titulo», «mercados.titulo.etf»)
_CLAVE = re.compile(r"^[a-z_]+(\.[a-z_]+)+$")


def valorar(pagina: dict[str, Any] | None, version: str) -> list[str]:
    """Los problemas del panel según el estado de su página; lista vacía si está bien."""
    if not pagina:
        return ["la página del panel no responde"]
    problemas = []
    if not pagina.get("textos"):
        problemas.append("sin textos de interfaz")
    if pagina.get("version") != version:
        problemas.append("sin datos de Python")
    claves = [x for x in pagina.get("titulos", []) if _CLAVE.match(x)]
    if claves:
        problemas.append("títulos sin traducir: " + ", ".join(claves[:3]))
    return problemas


def comprobar(
    evaluar: Callable[[str], Any],
    version: str,
    destino: Path | None,
    intentos: int = 3,
    espera: float = 10.0,
) -> list[str]:
    """Evalúa la página hasta `intentos` veces (el panel puede tardar en recibir el puente con Python)
    y apunta el resultado. `destino`: carpeta de comprobacion.json (None en la demo: no se escribe)."""
    problemas: list[str] = []
    for i in range(intentos):
        time.sleep(espera)
        try:
            crudo = evaluar(ESTADO_PAGINA)
            pagina = json.loads(crudo) if isinstance(crudo, str) else crudo
        except Exception as ex:  # noqa: BLE001 - la comprobación nunca debe tumbar el panel
            log.info("Comprobación del panel: no se pudo leer la página (%s)", type(ex).__name__)
            pagina = None
        problemas = valorar(pagina, version)
        if not problemas:
            n = (pagina or {}).get("textos", 0)
            log.info("Comprobación del panel: OK (%s textos, %s secciones)", n, len((pagina or {}).get("titulos", [])))
            break
        if i < intentos - 1:
            log.info("Comprobación del panel: aún no (%s); reintento", "; ".join(problemas))
    else:
        log.error("Comprobación del panel: ERROR (%s)", "; ".join(problemas))
    if destino is not None:
        resultado = {
            "version": version,
            "ok": not problemas,
            "problemas": problemas,
            "hora": datetime.now().isoformat(timespec="seconds"),
        }
        (destino / FICHERO).write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    return problemas
