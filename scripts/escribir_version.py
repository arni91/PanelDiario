"""Escribe src/panel_diario/_version.py con la versión calculada desde git (scripts/version.py).

Se ejecuta al instalar y al empaquetar, nunca al arrancar. Sin git (carpeta copiada de un .zip) no
toca nada: se queda la versión que ya traía el fichero. Uso: `uv run python scripts/escribir_version.py`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from version import version  # noqa: E402

DESTINO = Path(__file__).resolve().parent.parent / "src" / "panel_diario" / "_version.py"


def escribir(destino: Path = DESTINO) -> str:
    """Escribe el fichero y devuelve la versión; sin git no lo toca."""
    v = version()
    if not v.endswith("-dev"):
        destino.write_text(
            f'"""Generado por scripts/escribir_version.py; no se versiona."""\n\nVERSION = "{v}"\n', encoding="utf-8"
        )
    return v


if __name__ == "__main__":
    print(escribir())
