"""Revisión de privacidad: falla si un fichero versionado contiene algo personal o de un cliente.

Busca, sin distinguir mayúsculas, los términos de .privado/terminos.txt (lista local, fuera de git)
y cualquier cosa con forma de clave, token o dirección iCal secreta. La lanzan pre-commit y la CI
(sin la lista, en la CI solo busca formas de claves).
A mano:  python scripts/check_privacy.py [ficheros...]
Sin ficheros, revisa todos los que git versionaría (los ignorados por .gitignore no cuentan).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TERMS_FILE = REPO / ".privado" / "terminos.txt"

# Formas típicas de secretos: se buscan aunque no estén en la lista de términos.
PATTERNS = {
    "clave hexadecimal larga": re.compile(r"\b[0-9a-f]{32,}\b", re.IGNORECASE),
    "clave de Anthropic": re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"),
    "token de GitHub": re.compile(r"\b(ghp_|gho_|github_pat_)[A-Za-z0-9_]{20,}"),
    "clave de Google": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"),
    # Se escribe por partes para que este mismo fichero no dé positivo en la revisión.
    "dirección iCal secreta": re.compile(r"calendar/ical/[^\s\"']+/priv" + "ate-", re.IGNORECASE),
}
HEX = "clave hexadecimal larga"

# Ficheros generados llenos de huellas públicas de paquetes: ahí no se busca hexadecimal.
LOCK_FILES = {"uv.lock", "package-lock.json", "skills-lock.json"}


def read_terms(path: Path) -> list[str]:
    """Un término por línea; se ignoran las vacías y las que empiezan por #."""
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def tracked_files() -> list[Path]:
    """Ficheros que git versiona o versionaría (también los nuevos sin añadir; no los ignorados)."""
    # -z y UTF-8: sin ellos git entrecomilla los nombres con acentos y se quedarían sin revisar.
    output = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [REPO / name for name in output.split("\0") if name and (REPO / name).is_file()]


def scan_text(text: str, terms: list[str], check_hex: bool = True) -> list[tuple[int, str]]:
    """Devuelve (número de línea, motivo) de cada hallazgo. El motivo nunca incluye el secreto.

    Una línea que nombra SHA-256 es una huella pública (por ejemplo, la de una descarga que se
    comprueba): ahí no se busca hexadecimal.
    """
    findings = []
    for number, line in enumerate(text.splitlines(), start=1):
        lower = line.lower()
        findings += [
            (
                number,
                f"término privado «{term}»",
            )
            for term in terms
            if term.lower() in lower
        ]
        for reason, pattern in PATTERNS.items():
            if reason == HEX and (not check_hex or "sha256" in lower.replace("-", "")):
                continue
            if pattern.search(line):
                findings.append((number, reason))
    return findings


def main(argv: list[str]) -> int:
    # La consola de Windows no usa UTF-8 por defecto: sin esto, los acentos salen rotos.
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    terms = read_terms(TERMS_FILE)
    if not terms:
        print("Aviso: no hay términos en .privado/terminos.txt; solo se buscan formas de claves.")
    files = [Path(arg).resolve() for arg in argv] if argv else tracked_files()
    total = 0
    for path in files:
        if path == TERMS_FILE.resolve():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue  # binarios (imágenes, PDF) y ficheros borrados: no hay texto que revisar
        for number, reason in scan_text(text, terms, check_hex=path.name not in LOCK_FILES):
            print(f"{path.relative_to(REPO).as_posix()}:{number}: {reason}")
            total += 1
    if total:
        print(f"\nRevisión de privacidad: {total} hallazgos. Déjalos genéricos antes del commit.")
        return 1
    print(f"Revisión de privacidad: limpio ({len(files)} ficheros).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
