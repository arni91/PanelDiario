"""Tests del catálogo de carburantes (catalog/fuel.py)."""

import pytest

from panel_diario import i18n
from panel_diario.catalog import fuel


def test_las_52_provincias_con_su_codigo() -> None:
    assert len(fuel.PROVINCES) == 52
    assert all(len(pid) == 2 and pid.isdigit() for pid in fuel.PROVINCES)


@pytest.mark.parametrize(
    ("nombre", "codigo"),
    [
        ("Girona", "17"),
        ("gerona", "17"),
        ("València", "46"),
        ("Valencia", "46"),
        ("Saragossa", "50"),
        ("Illes Balears", "07"),
        (" Bizkaia ", "48"),
    ],
)
def test_reconoce_la_provincia_en_varios_idiomas(nombre: str, codigo: str) -> None:
    assert fuel.find_province(nombre) == codigo


def test_provincia_desconocida() -> None:
    assert fuel.find_province("Gironès") is None
    assert fuel.find_province("") is None


def test_gasolina_95_98_y_diesel_sin_repetir() -> None:
    assert [p.id for p in fuel.PRODUCTS] == ["gasolina95", "gasolina98", "diesel"]
    campos = [p.ministry_field for p in fuel.PRODUCTS]
    assert len(campos) == len(set(campos))


@pytest.mark.parametrize(
    ("codigo", "ca", "es"),
    [("17", "Girona", "Girona"), ("50", "Saragossa", "Zaragoza"), ("07", "Illes Balears", "Illes Balears"),
     ("03", "Alacant", "Alicante"), ("15", "la Corunya", "A Coruña")],
)  # fmt: skip
def test_provincias_en_el_idioma_de_la_interfaz(codigo: str, ca: str, es: str) -> None:
    """En catalán, su nombre catalán; en castellano e inglés, el oficial en castellano (spec 003, RF-27)."""
    assert i18n.t(f"carburants.provincia.{codigo}", idioma="ca") == ca
    assert i18n.t(f"carburants.provincia.{codigo}", idioma="es") == es
    assert i18n.t(f"carburants.provincia.{codigo}", idioma="en") == es


def test_cada_provincia_tiene_su_nombre_en_los_tres_idiomas() -> None:
    for codigo, nombres in fuel.PROVINCES.items():
        assert i18n.t(f"carburants.provincia.{codigo}", idioma="ca") == nombres[0]
        assert all(i18n.existe(f"carburants.provincia.{codigo}", i) for i in i18n.IDIOMAS)
