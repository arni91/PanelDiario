"""Versión automática: scripts/version.py y scripts/escribir_version.py sobre repos git de prueba."""

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre: str) -> ModuleType:
    sys.path.insert(0, str(RAIZ / "scripts"))
    espec = importlib.util.spec_from_file_location(nombre, RAIZ / "scripts" / f"{nombre}.py")
    assert espec and espec.loader
    modulo = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(modulo)
    return modulo


version = _cargar("version")
escribir_version = _cargar("escribir_version")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _git(tmp_path, "init", "-q")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _commit(repo: Path, nombre: str = "a.txt") -> None:
    fichero = repo / nombre
    fichero.write_text(fichero.read_text() + "x" if fichero.exists() else "x")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "c")


def _sin_git(*_args: str) -> str:
    raise FileNotFoundError


def test_sin_etiquetas_sale_v0_0_n(repo: Path) -> None:
    _commit(repo)
    _commit(repo)
    assert version.version() == "v0.0.2"


def test_con_etiqueta_cuenta_desde_ella(repo: Path) -> None:
    _commit(repo)
    _git(repo, "tag", "v1.1")
    assert version.version() == "v1.1.0"
    _commit(repo)
    assert version.version() == "v1.1.1"


def test_paths_ignora_commits_ajenos(repo: Path) -> None:
    (repo / "app").mkdir()
    _commit(repo, "app/a.txt")
    _commit(repo, "otro.txt")
    assert version.version(["app"]) == "v0.0.1"


def test_sin_git_sale_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(version, "_git", _sin_git)
    assert version.version() == "v0.0.0-dev"


def test_escribir_deja_el_fichero(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    _commit(repo)
    destino = tmp_path_factory.mktemp("d") / "_version.py"
    assert escribir_version.escribir(destino) == "v0.0.1"
    assert 'VERSION = "v0.0.1"' in destino.read_text()


def test_escribir_sin_git_no_toca_el_fichero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(escribir_version, "version", lambda: "v0.0.0-dev")
    destino = tmp_path / "_version.py"
    destino.write_text("VERSION = 'v9.9.9'\n")
    escribir_version.escribir(destino)
    assert destino.read_text() == "VERSION = 'v9.9.9'\n"
