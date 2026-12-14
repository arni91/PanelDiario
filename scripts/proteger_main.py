"""Hook pre-push de git: rechaza un push a `main` o `master` hacia un remoto no local.

No depende de ninguna IA: frena también un push hecho a mano o desde un script. Deja pasar la
copia `onedrive`, que es un clon en disco (su URL es una ruta local), y cualquier push a otra rama.
git le pasa el remoto y su URL como argumentos y una línea por rama en la entrada estándar:
`<ref local> <sha local> <ref remota> <sha remoto>`. Se bloquea si alguna ref remota es
`refs/heads/main` o `refs/heads/master` (también al borrarla). Cualquier fallo bloquea.

No va por pre-commit: su pre-push solo mira la primera rama del push y se salta las que ya están
en el remoto (`git push origin feat/x:main` pasaría). Se instala una vez por clon como hook de
configuración de git (2.54 o posterior), que se encadena con el `.git/hooks/pre-push` que ya
haya (el de pre-commit, por ejemplo) sin tocarlo. En el PC apunta al original de la plantilla, que
siempre existe: con una ruta relativa, una rama o un worktree sin el script no podrían subir nada.

    git config set hook.proteger-main.command "python C:/dev/_plantilla/scripts/proteger_main.py"
    git config set --append hook.proteger-main.event pre-push

Comprobarlo: `git hook list pre-push` muestra `proteger-main`. Con un git anterior a 2.54 la
configuración se ignora sin aviso. Si de verdad hace falta subir a main, lo hace el director a mano
(`git push --no-verify`, que se salta también los demás hooks del push).
Solo Python estándar.
"""

from __future__ import annotations

import re
import sys

PROTECTED = {"refs/heads/main", "refs/heads/master"}


def local_url(url: str) -> bool:
    """La URL del remoto es una carpeta de este PC (no GitHub ni otra máquina)."""
    if url.lower().startswith("file://"):
        return True
    return bool(re.match(r"^([a-zA-Z]:[\\/]|/[^/])", url)) and "://" not in url


def reason(remote: str, url: str, lines: list[str]) -> str | None:
    """Motivo para rechazar el push, o None si puede seguir."""
    if local_url(url):
        return None
    for line in lines:
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 4:
            return f"línea de git que no se entiende ({line.strip()})"
        remote_ref = parts[2]
        if remote_ref.lower() in PROTECTED:
            return f"push a {remote_ref} de {remote}: los cambios entran por PR"
    return None


def main(argv: list[str]) -> int:
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    try:
        if len(argv) < 3:
            raise ValueError("faltan el remoto y su URL")
        lines = sys.stdin.buffer.read().decode("utf-8").splitlines()
        found = reason(argv[1], argv[2], lines)
    except Exception as error:  # noqa: BLE001  (cualquier fallo bloquea)
        found = f"no se entiende lo que pasa git ({type(error).__name__}: {error})"
    if found:
        print(f"Bloqueado por scripts/proteger_main.py: {found}.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
