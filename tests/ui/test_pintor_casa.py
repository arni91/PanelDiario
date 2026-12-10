"""Pintores de aire, luz y carburantes (ui/panel/sections/): tramos, ids y zonas pasan a texto."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node


def test_aire_nombres_de_tramo_y_polen() -> None:
    a = {"ica": 21, "nivell": 1, "pollen": [{"id": "grass_pollen", "valor": 30.5, "nivell": 2}]}
    t = texto(pintar("aire", a)["html"])
    assert "Qualitat de l'aire: Acceptable (índex 21)" in t and "Gramínies moderat (31 grans/m³)" in t


def test_aire_sin_polen_y_con_error() -> None:
    t = texto(pintar("aire", {"ica": 90, "nivell": 5, "pollen": []}, error=True)["html"])
    assert "Extremadament dolenta" in t and "res destacable avui" in t and "desactualitzada" in t


def test_llum_en_euros_con_coma() -> None:
    hores = [{"h": h, "preu": 0.1 + h / 100} for h in range(24)]
    luz = {"ara": 0.15, "mitjana": 0.215, "min": {"h": 0, "preu": 0.1}, "max": {"h": 23, "preu": 0.33},
         "hores": hores, "barates": [0, 1, 2]}  # fmt: skip
    t = texto(pintar("llum", luz)["html"])
    assert "0,150 €" in t and "mitjana d'avui 0,215 €" in t and "Les 3 hores més barates: 0 h, 1 h, 2 h" in t


def test_carburants_por_radio_o_provincia() -> None:
    preus = [
        {"id": "gasolina95", "mitjana": 1.6, "gasolineres": 3},
        {"id": "diesel", "mitjana": None, "gasolineres": 0},
    ]
    t = texto(pintar("carburants", {"zona": {"km": 10}, "preus": preus})["html"])
    assert "preu mitjà a menys de 10 km" in t and "Gasolina 95 1,600 €" in t and "Dièsel -" in t
    t = texto(pintar("carburants", {"zona": {"provincia": "50"}, "preus": preus})["html"])
    assert "preu mitjà a Saragossa" in t
    t = texto(pintar("carburants", {"zona": {"provincia": "50"}, "preus": preus}, idioma="es")["html"])
    assert "Zaragoza" in t
    # Lo que dejó 6.0 en cache.json (el nombre, no el código) sale tal cual
    assert "Girona" in texto(pintar("carburants", {"zona": {"provincia": "Girona"}, "preus": preus})["html"])


def test_desactivadas_se_ocultan() -> None:
    for sid in ("aire", "llum", "carburants"):
        assert pintar(sid, {"sin_configurar": True})["display"] == "none"
