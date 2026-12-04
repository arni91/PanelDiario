"""
Comprueba una a una todas las fuentes de config.json y dice cuáles responden.

Uso:  uv run python -m panel_diario.probar_fuentes
"""

import sys
import tempfile
from pathlib import Path

from panel_diario.catalog import markets as catalogo_mercados
from panel_diario.config import cargar_config
from panel_diario.sections import registry
from panel_diario.sections.base import Contexto
from panel_diario.sources import markets, noticias


def linea(ok: bool, nombre: str, detalle: str) -> None:
    marca = "OK   " if ok else "FALLA"
    print(f"  [{marca}] {nombre:<38} {detalle}")


def main() -> int:
    """Prueba cada RSS y cada API con la config real y resume cuántas fallan (código 1 si alguna)."""
    cfg = cargar_config()
    fallos = 0

    print("\nNOTICIAS (RSS)")
    for cat, lista in cfg["fuentes"].items():
        for f in lista:
            items, err = noticias._leer_feed(f, cat, horas_max=24 * 7)
            ok = err is None and len(items) > 0
            fallos += not ok
            linea(ok, f"{cat} / {f['nombre']}", f"{len(items)} titulares" if ok else (err or "0 titulares recientes"))

    print("\nOTROS DATOS")
    ctx = Contexto(datos_dir=Path(tempfile.mkdtemp()))  # sin cachés: descarga todo
    for seccion in registry.SECCIONES:
        if not seccion.prueba:
            continue
        try:
            linea(True, seccion.prueba, seccion.resumen(seccion.obtener(cfg, ctx)))
        except Exception as ex:  # noqa: BLE001
            fallos += 1
            linea(False, seccion.prueba, str(ex)[:90])

    print("\nCATÁLOGO DE MERCADOS (Yahoo)")
    for lista, valores in catalogo_mercados.CATALOGO.items():
        simbolos = [v.simbolo for v in valores]
        try:
            faltan = [s for s in simbolos if s not in markets.cotizaciones(simbolos)]
            detalle = f"{len(simbolos)} valores" if not faltan else "sin datos: " + ", ".join(faltan)
        except Exception as ex:  # noqa: BLE001
            faltan, detalle = simbolos, type(ex).__name__
        fallos += bool(faltan)
        linea(not faltan, lista, detalle)

    print(f"\nResultado:{'todo responde' if not fallos else f'{fallos} fallos'}\n")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
