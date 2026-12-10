"""Ejecuta los pintores JS de las secciones con node (tests/ui/harness.mjs) para probarlos desde pytest."""

from __future__ import annotations

import html as html_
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
    id_: str,
    datos: Any,
    error: Any = None,
    D: dict | None = None,
    clics: Sequence[tuple[str, str]] = (),
    idioma: str = "ca",
    pintor: Path | None = None,
) -> dict[str, str]:
    """HTML y display que deja el pintor de la sección `id_` con esos datos, en ese idioma (y tras
    esos clics: (atributo data-*, valor)). `pintor`: otro fichero de pintor (los tests de formato.js)."""
    assert NODE
    ficheros = [UI / "common" / "util.js", UI / "common" / "i18n.js", UI / "common" / "iconos.js"]
    ficheros.append(UI / "panel" / "formato.js")
    ficheros.append(UI / "panel" / "caidas.js")
    ficheros.append(UI / "panel" / "mercado.js")
    ficheros.append(pintor or UI / "panel" / "sections" / f"{id_}.js")
    entrada = {
        "ficheros": [str(f) for f in ficheros],
        "id": id_,
        "datos": datos,
        "error": error,
        "D": D or {},
        "idioma": idioma,
        "textos": json.loads((UI / "i18n" / f"{idioma}.json").read_text(encoding="utf-8")),
        "clics": [{"atributo": a, "valor": v} for a, v in clics],
    }
    r = subprocess.run(
        [NODE, str(HARNESS)], input=json.dumps(entrada), capture_output=True, text=True, encoding="utf-8", check=True
    )
    return json.loads(r.stdout)


def texto(html: str) -> str:
    """El texto visible de un trozo de HTML (sin etiquetas y con los espacios juntados)."""
    return html_.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip())


def evaluar(ficheros: Sequence[Path], expresion: str) -> Any:
    """Valor (JSON) de una expresión JS tras cargar esos ficheros en un contexto limpio de node."""
    assert NODE
    script = (
        "const fs=require('fs'),vm=require('vm');const ctx=vm.createContext({});"
        "for(const f of JSON.parse(process.argv[1]))vm.runInContext(fs.readFileSync(f,'utf8'),ctx,{filename:f});"
        "process.stdout.write(JSON.stringify(vm.runInContext(process.argv[2],ctx)));"
    )
    rutas = json.dumps([str(f) for f in ficheros])
    r = subprocess.run(
        [NODE, "-e", script, rutas, expresion], capture_output=True, text=True, encoding="utf-8", check=True
    )
    return json.loads(r.stdout)
