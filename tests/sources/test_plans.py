"""Tests de los planes (sources/plans.py). La Agenda Cultural de Catalunya se simula."""

import types
from datetime import datetime
from typing import Any

import pytest

from panel_diario.sources import comun, plans

CASA = {"lat": 41.47, "lon": 2.08}  # un pueblo del área metropolitana
CFG = {"plans": {"activa": True, "interessos": ["electronica"], "paraules": ["jazz"]}, "ubicacion": CASA}


def _plan(codi: str, titol: str, inicio: str, fin: str, **extra: str) -> dict:
    return {
        "codi": codi,
        "denominaci": titol,
        "data_inici": f"{inicio}T00:00:00.000",
        "data_fi": f"{fin}T00:00:00.000",
        "espai": "Sala d'exemple",
        "latitud": "41.47",
        "longitud": "2.08",
        "tags_categor_es": "agenda:categories/concerts",
        "gratuita": "No",
        "permanent": "No",
        **extra,
    }


AGENDA = [
    _plan("1", "Exposició llarga", "2026-10-01", "2027-01-17", tags_categor_es="agenda:categories/exposicions"),
    _plan("2", "Concert de jazz", "2026-11-15", "2026-11-15", url="https://sala.example/", latitud="41.38"),
    _plan("3", "Nit de techno", "2026-11-14", "2026-11-14", linkbotoentrades="https://entrades.example/3"),
    _plan("3", "Nit de techno", "2026-11-14", "2026-11-14", espai="Una altra sala"),  # repetido en otro espacio
    _plan("4", "Col·lecció permanent", "2020-01-01", "2030-01-01", permanent="Sí"),
    _plan("5", "Xerrada", "2026-11-13", "2026-11-16", gratuita="Sí"),
    _plan("6", "Techno lluny", "2026-11-14", "2026-11-14", latitud="41.98"),  # a unos 57 km: fuera del radio
    _plan("7", "Techno sense lloc", "2026-11-14", "2026-11-14", latitud=""),
]


@pytest.fixture
def agenda_cultural(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    peticiones: list[dict] = []

    def get(url: str, params: dict | None = None, **k: Any) -> types.SimpleNamespace:
        peticiones.append(params or {})
        return types.SimpleNamespace(json=lambda: AGENDA)

    monkeypatch.setattr(comun, "get", get)
    monkeypatch.setattr(comun, "ahora_local", lambda: datetime(2026, 11, 13, 9, 0, tzinfo=comun.TZ))
    return peticiones


def test_primero_lo_de_tus_interesos_y_despues_toda_la_agenda(agenda_cultural: list[dict]) -> None:
    r = plans.obtener_plans(CFG)
    where = agenda_cultural[0]["$where"]
    assert "latitud::number between 41.2898 and 41.6502" in where  # 20 km al norte y al sur
    assert "data_inici <= '2026-11-20'" in where  # los próximos 7 días
    assert [p["titol"] for p in r["per_a_tu"]] == ["Nit de techno", "Concert de jazz"]
    assert r["per_a_tu"][1]["paraules"] == ["jazz"] and r["per_a_tu"][1]["interessos"] == []  # palabra propia
    # Lo corto por fecha de inicio y lo largo detrás; sin repetidos, permanentes, lejanos ni sin lugar
    assert [p["titol"] for p in r["tot"]] == ["Xerrada", "Nit de techno", "Concert de jazz", "Exposició llarga"]
    assert r["radi_km"] == 20 and r["dies"] == 7


def test_cada_plan_con_lo_que_pinta_el_panel(agenda_cultural: list[dict]) -> None:
    techno, jazz = plans.obtener_plans(CFG)["per_a_tu"]
    assert techno == {
        "titol": "Nit de techno",
        "lloc": "Sala d'exemple",
        "km": 0,
        "inicio": "2026-11-14",
        "fin": "2026-11-14",
        "categoria": "concerts",
        "interessos": ["electronica"],  # id del catálogo: el nombre lo pone la interfaz
        "paraules": [],
        "gratuit": False,
        "enllac": "https://entrades.example/3",  # sin enlace propio, el de las entradas
    }
    assert jazz["km"] == 10  # 0,09° de latitud
    assert jazz["enllac"] == "https://sala.example/"  # ni enlace ni entradas: la web del espacio


@pytest.mark.parametrize(
    "cfg",
    [
        {"plans": {}, "ubicacion": CASA},
        {"plans": {"activa": False}, "ubicacion": CASA},
        {"plans": {"activa": True}},  # sin ubicación
    ],
)
def test_sin_configurar_no_sale_a_internet(cfg: dict) -> None:
    assert plans.obtener_plans(cfg) == {"sin_configurar": True}


def test_la_categoria_de_la_agenda_marca_el_interes_aunque_el_texto_no_lo_diga() -> None:
    # «dansa» es la categoría; el título no dice nada de danza
    plan = _plan("8", "Gisèle", "2026-11-14", "2026-11-14", tags_categor_es="agenda:categories/dansa")
    wanted = plans._wanted({"interessos": ["dansa", "teatre"]})
    assert [w.name for w in plans._matches(plan, wanted)] == ["dansa"]


def test_un_interes_y_una_palabra_propia_con_el_mismo_nombre_no_se_confunden() -> None:
    plan = _plan("9", "Concert de jazz", "2026-11-14", "2026-11-14")
    wanted = plans._wanted({"interessos": ["jazz"], "paraules": ["jazz"]})
    for_you, _ = plans.build_plans([plan], wanted, (CASA["lat"], CASA["lon"]), 20)
    assert for_you[0]["interessos"] == ["jazz"] and for_you[0]["paraules"] == ["jazz"]


def test_los_intereses_de_un_config_de_6_2_siguen_valiendo() -> None:
    # Los 8 ids de 6.2, sin migrar; un id que ya no existe se ignora
    ids_6_2 = ["lgtbi", "electronica", "performance", "drag", "feminisme", "reivindicatiu", "underground"]
    wanted = plans._wanted({"interessos": [*ids_6_2, "art_contemporani", "ja_no_existeix"]})
    assert [w.name for w in wanted] == [*ids_6_2, "art_contemporani"]
