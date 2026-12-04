"""Pintor de la agenda (ui/panel/sections/agenda.js) con datos neutros."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node
D = {"hoy": "2026-12-04"}

EVENTOS = {
    "eventos": [
        {"titulo": "Reunió", "lugar": "Sala", "enlace": "", "fecha": "2026-12-04", "inicio": "2026-12-04T10:00+01:00",
         "fin": "2026-12-04T11:00+01:00", "todo_el_dia": False},
        {"titulo": "", "lugar": "", "enlace": "", "fecha": "2026-12-04", "inicio": "", "fin": "", "todo_el_dia": True},
        {"titulo": "Demà", "lugar": "", "enlace": "", "fecha": "2026-12-05", "inicio": "2026-12-05T09:00+01:00",
         "fin": "", "todo_el_dia": False},
    ]
}  # fmt: skip


def test_hoy_con_horas_y_evento_sin_titulo() -> None:
    t = texto(pintar("agenda", EVENTOS, D=D)["html"])
    assert "10:00 Reunió fins a les 11:00 · Sala" in t
    assert "Tot el dia (sense títol)" in t
    assert "Demà" not in t.replace("Obre", "")  # el de mañana no sale en la vista de hoy


def test_sin_datos_y_con_error() -> None:
    assert "Google Calendar no respon ara." in texto(pintar("agenda", None, "caído", D=D)["html"])
    assert "Encara no hi ha dades." in texto(pintar("agenda", None, D=D)["html"])


def test_hoy_sin_eventos() -> None:
    assert "Avui no tens res al calendari." in texto(pintar("agenda", {"eventos": []}, D=D)["html"])
