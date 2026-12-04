"""Pintores en los tres idiomas: textos, títulos compuestos y formatos (spec 002, RF-11, RF-13, RF-16, RF-19-22)."""

import pytest

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node
D = {"hoy": "2026-12-04"}  # viernes


def _aviso(**extra: object) -> dict:
    return {"nivel": "amarillo", "orden": 1, "zona": "Zona Inventada", "inicio": "2026-12-04T08:00",
            "fin": "2026-12-05T20:00", "futuro": False, "tipo": 4,
            "evento": {"es": "Aviso de nieblas", "en": "Moderate fog warning"},
            "descripcion": {"es": "Visibilidad: 100 m.", "en": "Visibility: 100 m."}} | extra  # fmt: skip


@pytest.mark.parametrize(
    ("idioma", "titulo", "detalle", "cuando"),
    [
        ("ca", "Avís groc per boira", "Visibilidad: 100 m.", "fins demà 20:00"),  # ca: castellano, el más cercano
        ("es", "Aviso amarillo por niebla", "Visibilidad: 100 m.", "hasta mañana 20:00"),
        ("en", "Yellow fog warning", "Visibility: 100 m.", "until tomorrow 20:00"),
    ],
)
def test_aviso_compuesto_y_detalle_mas_cercano(idioma: str, titulo: str, detalle: str, cuando: str) -> None:
    t = texto(pintar("avisos", [_aviso()], D=D, idioma=idioma)["html"])
    assert f"{titulo} · Zona Inventada · {cuando}" in t and detalle in t


def test_tipo_desconocido_usa_el_evento_y_sin_detalle_el_ingles() -> None:
    t = texto(pintar("avisos", [_aviso(tipo=11)], D=D, idioma="es")["html"])
    assert "Aviso amarillo: Aviso de nieblas" in t  # RF-21
    sin_detalle = _aviso(tipo=None, evento={"en": "Moderate fog warning"}, descripcion={})
    t = texto(pintar("avisos", [sin_detalle], D=D, idioma="ca")["html"])
    assert "Avís groc: Moderate fog warning · Zona Inventada" in t  # RF-22


def test_numeros_y_monedas_en_ingles() -> None:
    borsa = {"indexs": [{"simbol": "^IBEX", "nom": "IBEX 35", "preu": 12000.0, "canvi_pct": -0.5, "moneda": "EUR",
                         "hora": "2026-12-04T17:35"},
                        {"simbol": "GC=F", "nom": "Or", "preu": 2000.0, "canvi_pct": 1, "moneda": "USD",
                         "hora": "2026-12-04T17:35"}],
             "moviments": [{"id": "day_gainers", "valors": []}]}  # fmt: skip
    t = texto(pintar("borsa", borsa, idioma="en")["html"])
    assert "Markets · 04/12 17:35" in t and "IBEX 35 12,000.00 -0.50 %" in t and "Gold 2,000.00" in t
    assert "Top gainers" in t
    t = texto(pintar("borsa", borsa, idioma="es")["html"])
    assert "IBEX 35 12.000,00 -0,50 %" in t and "Oro" in t and "Las que más suben" in t


def test_euros_y_horas_de_la_luz_en_ingles() -> None:
    hores = [{"h": h, "preu": 0.1 + h / 100} for h in range(24)]
    luz = {"ara": 0.15, "mitjana": 0.215, "min": {"h": 0, "preu": 0.1}, "max": {"h": 23, "preu": 0.33},
           "hores": hores, "barates": [0, 1, 2]}  # fmt: skip
    t = texto(pintar("llum", luz, idioma="en")["html"])
    assert "€0.150 per kWh now · today's average €0.215" in t
    assert "Cheapest at 0:00 (€0.100)" in t and "The 3 cheapest hours: 0:00, 1:00, 2:00" in t


def test_dias_y_hace_en_cada_idioma() -> None:
    esports = {"equips": [{"nom": "Equip A", "esport": "futbol", "ultim": None, "proxims": [
        {"rival": "Rival B", "local": True, "competicio": "Lliga", "inicio": "2026-12-06T21:00"}]}],
        "f1": None, "motogp": None}  # fmt: skip
    assert "vs Rival B Sun 6/12 · 21:00" in texto(pintar("esports", esports, idioma="en")["html"])
    assert "vs Rival B do 6/12 · 21:00" in texto(pintar("esports", esports, idioma="es")["html"])


def test_pestanas_del_catalogo_traducidas_y_las_propias_tal_cual() -> None:
    d = {"ahora": 1_800_000_000, "pestanas": [{"id": "portades"}, {"id": "tema1", "nombre": "Notícies locals"},
                                              {"id": "ia", "nombre": "La meva IA"}]}  # fmt: skip
    t = texto(pintar("noticias", {}, D=d, idioma="en")["html"])
    assert "News Front pages Notícies locals La meva IA" in t
    noti = {"titulo": "Titular", "enlace": "https://x.example/1", "medio": "Mitjà", "ts": 1_800_000_000 - 7200,
            "tema": "Oficial"}  # fmt: skip
    t = texto(pintar("noticias", {"portades": [noti]}, D=d, idioma="en")["html"])
    assert "Titular Mitjà 2 h ago Official" in t


def test_pie_de_dato_viejo_en_castellano() -> None:
    aire = {"ica": 21, "nivell": 1, "pollen": []}
    t = texto(pintar("aire", aire, error=True, idioma="es")["html"])
    assert "Calidad del aire: Aceptable (índice 21)" in t and "Dato desactualizado: Open-Meteo no responde" in t
