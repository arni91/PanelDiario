"""Pintor de noticias (ui/panel/sections/noticias.js): pestañas, filtro de periodo y leídos."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node

AHORA = 1_800_000_000
D = {
    "ahora": AHORA,
    "pestanas": [
        {"id": "portada", "nombre": "Portada"},
        {"id": "cultura", "nombre": "Cultura", "filtro_periodo": True},
    ],
    "leidos": ["https://x.example/2"],
}


def _noti(n: int, fa_dies: float, **extra: object) -> dict:
    return {"titulo": f"Titular {n}", "enlace": f"https://x.example/{n}", "medio": "Mitjà A", "otros_medios": [],
            "ts": AHORA - fa_dies * 86400, "resumen": f"Resum {n}", "tema": ""} | extra  # fmt: skip


NOTICIAS = {
    "portada": [_noti(1, 0.1, otros_medios=["Mitjà B", "Mitjà C", "Mitjà D"]), _noti(2, 0.2)],
    "cultura": [_noti(3, 2, tema="concerts"), _noti(4, 20)],
}


def test_primera_pestana_con_medios_y_leidos() -> None:
    r = pintar("noticias", NOTICIAS, D=D)
    t = texto(r["html"])
    assert "Portada Cultura" in t and "Titular 1 Mitjà A Mitjà B Mitjà C +1 fa 2 h" in t
    assert "Resum 1" not in t  # el resumen, solo en las pestañas con periodo
    assert r["html"].count('class="noti leida"') == 1


def test_pestana_con_periodo_filtra_por_semana_y_por_mes() -> None:
    t = texto(pintar("noticias", NOTICIAS, D=D, clics=[("data-tab", "cultura")])["html"])
    assert "Aquesta setmana" in t and "Titular 3 Resum 3" in t and "concerts" in t and "Titular 4" not in t
    t = texto(pintar("noticias", NOTICIAS, D=D, clics=[("data-tab", "cultura"), ("data-periodo", "30")])["html"])
    assert "Titular 3" in t and "Titular 4" in t


def test_pestana_vacia() -> None:
    assert "Encara no hi ha titulars" in texto(pintar("noticias", {}, D=D)["html"])


def test_sin_fuentes_se_oculta() -> None:
    assert pintar("noticias", {"sin_configurar": True}, D=D)["display"] == "none"
