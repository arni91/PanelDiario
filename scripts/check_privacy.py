"""Revisión de privacidad: falla si un fichero versionado contiene algo personal o de un cliente.

Busca, sin distinguir mayúsculas, los términos de .privado/terminos.txt (lista local, fuera de git)
y cualquier cosa con forma de clave, token o dirección iCal secreta. Además, falla si un fichero de
texto versionado tiene una raya o una semirraya: se escribe con puntuación normal. La lanzan
pre-commit y la CI (sin la lista, en la CI solo busca formas de claves y rayas).
A mano:  python scripts/check_privacy.py [ficheros...]
Sin ficheros, revisa todos los que git versionaría (los ignorados por .gitignore no cuentan).
Con --commit-msg FICHERO revisa un mensaje de commit (lo lanza el hook commit-msg de pre-commit).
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
    # Con escapes, para que este mismo fichero no dé positivo en la revisión.
    "raya o semirraya (usa puntuación normal)": re.compile("[\u2014\u2013]"),
}
HEX = "clave hexadecimal larga"
# Acción de GitHub fijada por commit (`uses: dueño/repo@<sha>`): el SHA es público, no una clave.
ACTION_PIN = re.compile(r"^\s*-?\s*uses:\s*[\w.-]+/[\w./-]+@[0-9a-f]{40}\b", re.IGNORECASE)

# Ficheros generados llenos de huellas públicas de paquetes: ahí no se busca hexadecimal.
LOCK_FILES = {"uv.lock", "package-lock.json", "skills-lock.json"}
# DXF: el valor del código de grupo 310 son datos binarios en hexadecimal (miniaturas, paquetes
# de materiales del CAD, comprimidos): ahí no se busca hexadecimal, y un término tampoco se puede
# encontrar, porque no está escrito como texto. Un DXF con 310 se revisa a mano antes de
# versionarlo.
DXF_BINARY_CODE = "310"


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


def scan_text(
    text: str, terms: list[str], check_hex: bool = True, dxf: bool = False
) -> list[tuple[int, str]]:
    """Devuelve (número de línea, motivo) de cada hallazgo. El motivo nunca incluye el secreto.

    Una línea que nombra SHA-256 es una huella pública (por ejemplo, la de una descarga que se
    comprueba): ahí no se busca hexadecimal. En un DXF (`dxf`), tampoco en el valor de un código
    de grupo 310, que son datos binarios.
    """
    findings = []
    previous = ""
    for number, line in enumerate(text.splitlines(), start=1):
        binary = dxf and previous.strip() == DXF_BINARY_CODE
        previous = line
        lower = line.lower()
        findings += [
            (
                number,
                f"término privado «{term}»",
            )
            for term in terms
            if term.lower() in lower
        ]
        skip_hex = (
            not check_hex
            or binary
            or "sha256" in lower.replace("-", "")
            or bool(ACTION_PIN.match(line))
        )
        for reason, pattern in PATTERNS.items():
            if reason == HEX and skip_hex:
                continue
            if pattern.search(line):
                findings.append((number, reason))
    return findings


def commit_message_text(raw: str) -> str:
    """Texto que git guardará: sin las líneas de comentario (#) ni lo que va tras la tijera.

    Las líneas quitadas se dejan vacías para que los números de línea sigan valiendo.
    """
    lines = []
    for line in raw.splitlines():
        if line.startswith("# ------------------------ >8 ------------------------"):
            break
        lines.append("" if line.startswith("#") else line)
    return "\n".join(lines)


def check_commit_message(path: Path, terms: list[str]) -> int:
    text = commit_message_text(path.read_text(encoding="utf-8"))
    findings = scan_text(text, terms)
    for number, reason in findings:
        print(f"mensaje de commit:{number}: {reason}")
    if findings:
        print(f"\nRevisión del mensaje: {len(findings)} hallazgos. Corrígelo y repite el commit.")
        return 1
    return 0


def main(argv: list[str]) -> int:
    # La consola de Windows no usa UTF-8 por defecto: sin esto, los acentos salen rotos.
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    terms = read_terms(TERMS_FILE)
    if argv[:1] == ["--commit-msg"] and len(argv) == 2:
        return check_commit_message(Path(argv[1]), terms)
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
        check_hex = path.name not in LOCK_FILES
        dxf = path.suffix.lower() == ".dxf"
        for number, reason in scan_text(text, terms, check_hex=check_hex, dxf=dxf):
            print(f"{path.relative_to(REPO).as_posix()}:{number}: {reason}")
            total += 1
    if total:
        print(
            f"\nRevisión de privacidad: {total} hallazgos. Corrígelos antes del commit."
            " Lo privado, genérico; las rayas, con puntuación normal."
        )
        return 1
    print(f"Revisión de privacidad: limpio ({len(files)} ficheros).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
