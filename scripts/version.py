"""Versión automática del proyecto: vMAYOR.MENOR.PARCHE (guias/versiones.md).

Mayor y menor salen de la última etiqueta `vX.Y` que pone el director. El parche es el número de
commits (sin merges) desde esa etiqueta; sin etiqueta, desde el principio, y sale v0.0.N. Con
`--paths` solo cuentan los commits que tocan esas rutas (una app dentro de un repo mayor, para que
un cambio ajeno no mueva la versión). Necesita el historial y las etiquetas completos
(`fetch-depth: 0` en la CI). Sin git imprime v0.0.0-dev.
"""

from __future__ import annotations

import argparse
import re
import subprocess  # noqa: S404 - solo se lanza git, con argumentos fijos

TAG = re.compile(r"^v(\d+)\.(\d+)")


def _git(*args: str) -> str:
    # Lista de argumentos sin shell y `git` fijo: no entra nada de fuera como orden.
    out = subprocess.run(  # noqa: S603
        ["git", *args],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
    )
    return out.stdout.strip()


def version(paths: list[str] | None = None) -> str:
    """Devuelve la versión del repositorio actual, sin la «v» solo si no hay git."""
    try:
        try:
            tag = _git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*")
            found = TAG.match(tag)
            base = f"{found.group(1)}.{found.group(2)}" if found else "0.0"
            rev = f"{tag}..HEAD"
        except subprocess.CalledProcessError:
            base, rev = "0.0", "HEAD"
        count = _git("rev-list", "--count", "--no-merges", rev, "--", *(paths or []))
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "v0.0.0-dev"
    return f"v{base}.{count}"


def main() -> None:
    """Imprime la versión; `--paths` limita el recuento a esas rutas."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", nargs="*", default=None, help="rutas que cuentan para el parche")
    print(version(parser.parse_args().paths))


if __name__ == "__main__":
    main()
