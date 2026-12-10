"""Pintor de planes (ui/panel/sections/plans.js): fechas en corto y nombres de los interesos."""

import pytest

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node
D = {"hoy": "2026-11-13"}  # viernes


def _plan(inicio: str, fin: str, **extra: object) -> dict:
    return {"titol": "Pla", "lloc": "Sala", "km": 3, "inicio": inicio, "fin": fin, "categoria": "", "interessos": [],
            "paraules": [], "gratuit": False, "enllac": "https://x.example/"} | extra  # fmt: skip


@pytest.mark.parametrize(
    ("inicio", "fin", "esperado"),
    [
        ("2026-11-14", "2026-11-14", "ds 14/11"),
        ("2026-10-01", "2026-11-22", "fins dg 22/11"),  # ya empezado
        ("2026-11-14", "2026-11-15", "ds 14/11 fins dg 15/11"),  # rango futuro: dos líneas
    ],
)
def test_fechas_en_corto(inicio: str, fin: str, esperado: str) -> None:
    t = texto(pintar("plans", {"radi_km": 20, "dies": 7, "per_a_tu": [], "tot": [_plan(inicio, fin)]}, D=D)["html"])
    assert esperado + " Pla" in t


def test_interesos_por_nombre_y_palabras_propias() -> None:
    x = _plan("2026-11-14", "2026-11-14", interessos=["electronica", "lgtbi"], paraules=["jazz"], gratuit=True)
    t = texto(pintar("plans", {"radi_km": 20, "dies": 7, "per_a_tu": [x], "tot": [x]}, D=D)["html"])
    assert "Música electrònica LGTBIQ+ jazz" in t and "gratuït" in t


def test_desactivada_se_oculta() -> None:
    assert pintar("plans", {"sin_configurar": True}, D=D)["display"] == "none"


def test_un_rango_futuro_va_en_dos_lineas_dentro_de_la_columna() -> None:
    # En una línea («dj 10/12 - dv 18/12») no cabía en los 104 px de la columna y pisaba el título
    html = pintar("plans", {"radi_km": 20, "dies": 7, "per_a_tu": [], "tot": [_plan("2026-11-14", "2026-11-20")]}, D=D)
    assert '<div class="h"><div>ds 14/11</div><div>fins dv 20/11</div></div>' in html["html"]
