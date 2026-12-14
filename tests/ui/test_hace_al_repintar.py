"""El «fa X min» del título sigue ahí cuando una sección se repinta sola tras un clic (pestañas
de Noticias, hoy / semana de Agenda, para ti / todo de Planes): panel.js solo lo pone al cargar."""

import re
from datetime import UTC, datetime

import pytest

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node
AHORA = 1_800_000_000
HACE_12_MIN = datetime.fromtimestamp(AHORA - 12 * 60, UTC).isoformat(timespec="seconds")
PLAN = {"titol": "Pla", "lloc": "Sala", "km": 3, "inicio": "2026-11-14", "fin": "2026-11-14", "categoria": "",
        "interessos": [], "paraules": [], "gratuit": False, "enllac": "https://x.example/"}  # fmt: skip

CASOS = [
    ("noticias", {"portada": [], "cultura": []}, ("data-tab", "cultura")),
    ("agenda", {"eventos": []}, ("data-agenda", "semana")),
    ("plans", {"radi_km": 20, "dies": 7, "per_a_tu": [PLAN], "tot": [PLAN]}, ("data-plans", "tot")),
]
D = {
    "ahora": AHORA,
    "hoy": "2026-11-13",
    "pestanas": [{"id": "portada", "nombre": "Portada"}, {"id": "cultura", "nombre": "Cultura"}],
    "actualizado_en": {id_: HACE_12_MIN for id_, _, _ in CASOS},
}


def _titulo(html: str) -> str:
    m = re.search(r"<h3>(.*?)</h3>", html, re.S)
    assert m, html
    return texto(m.group(1))


@pytest.mark.parametrize(("id_", "datos", "clic"), CASOS, ids=[c[0] for c in CASOS])
def test_el_titulo_conserva_cuanto_hace_tras_un_clic(id_: str, datos: dict, clic: tuple[str, str]) -> None:
    assert "fa 12 min" in _titulo(pintar(id_, datos, D=D)["html"])
    assert "fa 12 min" in _titulo(pintar(id_, datos, D=D, clics=[clic])["html"])


def test_sin_fecha_el_titulo_no_lleva_cuanto_hace() -> None:
    html = pintar("noticias", {"portada": []}, D=D | {"actualizado_en": {}})["html"]
    assert "hace" not in html and _titulo(html) == "Notícies"
