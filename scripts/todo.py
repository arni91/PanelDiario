"""«Todo»: la batería completa, la misma en local, en el hook pre-push y en la CI.

Formato, lint (con las reglas de seguridad), tipos, tests, privacidad y auditoría de dependencias.
Para en la primera orden que falla. Uso: `uv run python scripts/todo.py`.
"""

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

PASOS = (
    ["python", "-m", "ruff", "format", "--check"],
    ["python", "-m", "ruff", "check"],
    ["python", "-m", "mypy"],
    ["python", "-m", "pytest"],
    ["python", "scripts/check_privacy.py"],
    # Como módulo: Smart App Control bloquea el ejecutable pip-audit.exe en algunos equipos.
    ["--with", "pip-audit", "python", "-m", "pip_audit"],
)


def main() -> int:
    for paso in PASOS:
        orden = " ".join(paso)
        print(f"== uv run {orden}", flush=True)
        codigo = subprocess.run(["uv", "run", *paso], cwd=RAIZ, check=False).returncode  # noqa: S603, S607  fijas
        if codigo:
            print(f"Todo: falla «uv run {orden}» ({codigo}).")
            return codigo
    print("Todo: en verde.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
