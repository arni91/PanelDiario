"""Pintor de avisos (ui/panel/sections/avisos.js): título compuesto con tipo y nivel (RF-19), detalle
en el idioma más cercano (RF-20), tipo desconocido (RF-21) y sin detalle (RF-22)."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node
D = {"hoy": "2026-12-04"}  # viernes

NIEBLA = {
    "nivel": "amarillo",
    "tipo": 4,
    "zona": "Zona Inventada",
    "inicio": "2026-12-04T08:00+01:00",
    "fin": "2026-12-04T21:00+01:00",
    "futuro": False,
    "evento": {"es": "Aviso de nieblas de nivel amarillo", "en": "Moderate fog warning"},
    "descripcion": {"es": "Visibilidad: 100 m.", "en": "Visibility: 100 m."},
}


def test_titulo_compuesto_y_detalle_en_castellano() -> None:
    r = pintar("avisos", [NIEBLA], D=D)
    t = texto(r["html"])
    assert "Avisos meteorològics (1)" in t
    assert "Avís groc per boira · Zona Inventada · fins avui 21:00" in t
    assert "Visibilidad: 100 m." in t and "Visibility" not in t
    assert r["display"] == ""


def test_futuro_de_manana_y_de_otro_dia() -> None:
    manana = NIEBLA | {"futuro": True, "inicio": "2026-12-05T06:00+01:00", "nivel": "naranja", "tipo": 1}
    otro = NIEBLA | {"futuro": True, "inicio": "2026-12-07T06:00+01:00", "nivel": "rojo", "tipo": 10}
    t = texto(pintar("avisos", [manana, otro], D=D)["html"])
    assert "Avís taronja per vent · Zona Inventada · des de demà 06:00" in t
    assert "Avís vermell per pluja · Zona Inventada · des de dl 06:00" in t


def test_tipo_desconocido_usa_el_evento_original() -> None:
    t = texto(pintar("avisos", [NIEBLA | {"tipo": 11}], D=D)["html"])
    assert "Avís groc: Aviso de nieblas de nivel amarillo" in t


def test_sin_detalle_evento_en_ingles_sin_descripcion() -> None:
    sin = NIEBLA | {"tipo": None, "evento": {"en": "Moderate fog warning"}, "descripcion": {}}
    t = texto(pintar("avisos", [sin], D=D)["html"])
    assert "Avís groc: Moderate fog warning" in t and "Visib" not in t


def test_sin_avisos_se_oculta() -> None:
    assert pintar("avisos", [], D=D) == {"html": "", "display": "none"}


def test_escapa_el_html() -> None:
    raro = NIEBLA | {"zona": "<b>Zona</b>", "descripcion": {"es": "<script>x</script>"}}
    html = pintar("avisos", [raro], D=D)["html"]
    assert "<script>" not in html and "&lt;b&gt;Zona" in html
