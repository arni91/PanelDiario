"""Ejecuta los pintores JS de las secciones con node (tests/ui/harness.mjs) para probarlos desde pytest."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

RAIZ = Path(__file__).resolve().parents[2]
UI = RAIZ / "src" / "panel_diario" / "ui"
HARNESS = Path(__file__).with_name("harness.mjs")
NODE = shutil.which("node")

requiere_node = pytest.mark.skipif(NODE is None, reason="hace falta node para ejecutar los pintores JS")


def pintar(
    id_: str, datos: Any, error: Any = None, D: dict | None = None, clics: Sequence[tuple[str, str]] = ()
) -> dict[str, str]:
    """HTML y display que deja el pintor de la sección `id_` con esos datos (y tras esos clics:
    (atributo data-*, valor))."""
    assert NODE
    ficheros = [UI / "common" / "util.js", UI / "panel" / "formato.js", UI / "panel" / "sections" / f"{id_}.js"]
    entrada = {
        "ficheros": [str(f) for f in ficheros],
        "id": id_,
        "datos": datos,
        "error": error,
        "D": D or {},
        "clics": [{"atributo": a, "valor": v} for a, v in clics],
    }
    r = subprocess.run(
        [NODE, str(HARNESS)], input=json.dumps(entrada), capture_output=True, text=True, encoding="utf-8", check=True
    )
    return json.loads(r.stdout)


def texto(html: str) -> str:
    """El texto visible de un trozo de HTML (sin etiquetas y con los espacios juntados)."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()
