"""config.json y todas sus copias llevan datos personales: git tiene que ignorarlas (repositorio público)."""

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="sin git")


def _ignorado(nombre: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", nombre], cwd=RAIZ, check=False)
    return r.returncode == 0


@pytest.mark.parametrize(
    "nombre", ["config.json", "config.json.bak", "config.json.v1.bak", "config.json.v2.bak", "config.json.v10.bak"]
)
def test_config_y_copias_ignoradas(nombre: str) -> None:
    assert _ignorado(nombre)


def test_plantilla_publica_no_ignorada() -> None:
    assert not _ignorado("config.example.json")
