"""«fa X min» de cada sección desde su actualizado_en (spec 002, RF-39): haceISO de formato.js."""

from pathlib import Path

import pytest

from tests.ui.pintores import pintar, requiere_node

pytestmark = requiere_node
AHORA = 1_800_000_000  # D.ahora (segundos)


def _hace(iso: str | None, tmp_path: Path, idioma: str = "ca") -> str:
    """Pinta haceISO(iso) con un pintor de prueba que solo llama a esa función."""
    pintor = tmp_path / "prova.js"
    pintor.write_text(
        'Secciones.registrar("prova", { pintar(el, d) { el.innerHTML = haceISO(d); } });', encoding="utf-8"
    )
    return pintar("prova", iso, D={"ahora": AHORA}, idioma=idioma, pintor=pintor)["html"]


@pytest.mark.parametrize(
    ("minutos", "ca", "en"),
    [(0, "ara", "now"), (12, "fa 12 min", "12 min ago"), (180, "fa 3 h", "3 h ago")],
)
def test_cuanto_hace_en_cada_idioma(tmp_path: Path, minutos: int, ca: str, en: str) -> None:
    from datetime import UTC, datetime

    iso = datetime.fromtimestamp(AHORA - minutos * 60, UTC).astimezone().isoformat(timespec="seconds")
    assert _hace(iso, tmp_path) == ca
    assert _hace(iso, tmp_path, "en") == en


def test_sin_fecha_no_pinta_nada(tmp_path: Path) -> None:
    assert _hace(None, tmp_path) == "" and _hace("no es una fecha", tmp_path) == ""
