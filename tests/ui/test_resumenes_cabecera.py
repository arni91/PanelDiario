"""Resumen de una línea que algunos pintores dejan en la cabecera plegada (tiempo, agenda y luz)."""

from datetime import datetime

from tests.ui.pintores import pintar, requiere_node

pytestmark = requiere_node
# Las 12:00 del 4 de diciembre de 2026, en la zona horaria de quien pasa los tests
D = {"hoy": "2026-12-04", "ahora": datetime(2026, 12, 4, 12, 0).timestamp()}


def _tiempo(lluvias: list[int]) -> dict:
    horas = [
        {"hora": f"2026-12-04T{12 + i:02d}:00", "icono": "sol", "temp": 18, "lluvia": x} for i, x in enumerate(lluvias)
    ]
    return {"temp": 18, "codigo": 0, "icono": "sol", "sensacion": 17, "viento": 10, "lugar": "Casa", "horas": horas,
            "dias": [], "salida_sol": "2026-12-04T08:00", "puesta_sol": "2026-12-04T17:30"}  # fmt: skip


def test_el_tiempo_resume_con_la_temperatura_y_el_estado() -> None:
    assert pintar("tiempo", _tiempo([0, 10, 20]), D=D)["resumen"] == "18° · Serè"


def test_el_tiempo_avisa_de_lluvia_probable_en_las_proximas_horas() -> None:
    assert pintar("tiempo", _tiempo([0, 60, 20]), D=D)["resumen"] == "18° · pluja 60%"
    # La lluvia de dentro de más de seis horas no cuenta
    assert pintar("tiempo", _tiempo([0] * 7 + [90]), D=D)["resumen"] == "18° · Serè"


def _evento(titulo: str, inicio: str, todo: bool = False) -> dict:
    fecha = inicio[:10]
    return {
        "titulo": titulo,
        "lugar": "",
        "enlace": "",
        "fecha": fecha,
        "inicio": inicio,
        "fin": "",
        "todo_el_dia": todo,
    }


def test_la_agenda_resume_con_la_proxima_cita_de_hoy() -> None:
    datos = {
        "eventos": [
            _evento("Dentista", "2026-12-04T09:00+01:00"),
            _evento("Reunió", "2026-12-04T16:30+01:00"),
            _evento("Gimnàs", "2026-12-04T19:00+01:00"),
            _evento("Demà", "2026-12-05T08:00+01:00"),
        ]
    }
    assert pintar("agenda", datos, D=D)["resumen"] == "16:30 Reunió"


def test_la_agenda_dice_que_no_queda_nada_hoy() -> None:
    datos = {"eventos": [_evento("Dentista", "2026-12-04T09:00+01:00"), _evento("Demà", "2026-12-05T08:00+01:00")]}
    assert pintar("agenda", datos, D=D)["resumen"] == "Res més avui"
    assert pintar("agenda", {"eventos": []}, D=D)["resumen"] == "Res més avui"


def test_la_agenda_cuenta_un_evento_de_todo_el_dia() -> None:
    datos = {"eventos": [_evento("Aniversari", "2026-12-04", todo=True)]}
    assert pintar("agenda", datos, D=D)["resumen"] == "Aniversari"


def test_la_luz_resume_con_el_precio_de_ahora_y_calla_sin_el() -> None:
    datos = {"ara": 0.214, "mitjana": 0.19, "min": {"h": 14, "preu": 0.13}, "max": {"h": 20, "preu": 0.32},
             "barates": [3, 13, 14], "hores": [{"h": h, "preu": 0.2} for h in range(24)]}  # fmt: skip
    assert "ara" in pintar("llum", datos, D=D)["resumen"]
    assert pintar("llum", {**datos, "ara": None}, D=D)["resumen"] == ""
