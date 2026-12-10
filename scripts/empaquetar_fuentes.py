"""Empaqueta las fuentes del panel: Newsreader e IBM Plex Mono, recortadas a latín, en WOFF.

Baja los TTF y sus licencias OFL del repositorio público de Google Fonts y los deja en
src/panel_diario/ui/common/fuentes/. Se ejecuta a mano, una vez (fontTools no es dependencia):
    uv run --no-project --with fonttools python -m scripts.empaquetar_fuentes   (o con la ruta del script)
WOFF y no WOFF2: su cmap se lee con zlib, así el test de cobertura no necesita dependencias.
"""

from __future__ import annotations

import tempfile
import urllib.request
from pathlib import Path

from fontTools import subset  # type: ignore[import-not-found]

DESTINO = Path(__file__).resolve().parents[1] / "src" / "panel_diario" / "ui" / "common" / "fuentes"
ORIGEN = "https://raw.githubusercontent.com/google/fonts/main/ofl/"

# (fichero en Google Fonts, nombre en el panel)
FUENTES = [
    ("newsreader/Newsreader%5Bopsz,wght%5D.ttf", "newsreader.woff"),
    ("newsreader/Newsreader-Italic%5Bopsz,wght%5D.ttf", "newsreader-cursiva.woff"),
    ("ibmplexmono/IBMPlexMono-Regular.ttf", "plexmono-400.woff"),
    ("ibmplexmono/IBMPlexMono-Medium.ttf", "plexmono-500.woff"),
]
LICENCIAS = [("newsreader/OFL.txt", "OFL-Newsreader.txt"), ("ibmplexmono/OFL.txt", "OFL-IBMPlexMono.txt")]

# Latín básico y Latin-1, Latin Extended-A, ș/ț, puntuación general, flechas, €, ™, − y ✓
UNICODES = "U+0020-007E,U+00A0-017F,U+0218-021B,U+2010-2027,U+2030-203A,U+2044,U+20AC,U+2122,U+2190-2193,U+2212,U+2713"
RASGOS = "kern,liga,tnum,lnum,onum,pnum,case"


def bajar(ruta: str, destino: Path) -> None:
    with urllib.request.urlopen(ORIGEN + ruta, timeout=60) as r:  # noqa: S310 (URL fija, https)
        destino.write_bytes(r.read())


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for ruta, nombre in FUENTES:
            ttf = Path(tmp) / "fuente.ttf"
            bajar(ruta, ttf)
            subset.main(
                [str(ttf), f"--unicodes={UNICODES}", f"--layout-features={RASGOS}", "--flavor=woff",
                 f"--output-file={DESTINO / nombre}"]
            )  # fmt: skip
            print(nombre, (DESTINO / nombre).stat().st_size, "bytes")
    for ruta, nombre in LICENCIAS:
        bajar(ruta, DESTINO / nombre)


if __name__ == "__main__":
    main()
