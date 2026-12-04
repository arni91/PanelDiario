"""RF-2: una sección nueva (su definición y sus datos de demo) aparece en todas partes sin tocar nada más.

La sección de prueba se inyecta en el registro. Comprueba la ronda de actualización, la instantánea
del panel (que carga su pintor por id), los valores por defecto y la demo. Sus textos los exige
test_i18n.py (cada sección registrada, con su nombre en los tres idiomas); Ajustes y el modo
guiado (fase 8) añaden aquí sus comprobaciones.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from panel_diario import app, config, demo, state
from panel_diario.sections import registry
from panel_diario.sections.base import Seccion
from panel_diario.sources import comun

PROVA = Seccion(
    "prova",
    lambda cfg, ctx: {"valor": cfg["prova"]["valor"]},
    claves={"prova": {"valor": 7}},
    pintor=True,
)


@pytest.fixture(autouse=True)
def registro_con_prova(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(registry, "SECCIONES", [*registry.SECCIONES, PROVA])
    monkeypatch.setattr(state, "CACHE", tmp_path / "cache.json")


def test_se_actualiza_con_sus_valores_por_defecto() -> None:
    cfg = {"prova": config.valor({}, "prova")}  # sin «prova» en config.json: los de su definición
    solo_prova = {"secciones": {"ocultas": [s.id for s in registry.SECCIONES if s.id != "prova"]}}
    assert list(state.tareas(cfg | solo_prova)) == ["prova"]
    e = state.Estado()
    state.actualizar(e, cfg | solo_prova)
    assert e.datos["secciones"] == {"prova": {"valor": 7}} and "prova" in e.datos["actualizado_en"]


def test_llega_al_panel_en_su_sitio_y_con_pintor() -> None:
    e = state.Estado()
    e.datos["secciones"]["prova"] = {"valor": 1}
    d = app.Api(e, {}, {}).obtener()
    assert d["secciones_orden"][-1] == {"id": "prova", "pintor": True}  # el panel carga sections/prova.js
    assert d["secciones"]["prova"] == {"valor": 1}


def test_sale_en_la_demo(tmp_path: Path) -> None:
    datos: dict[str, Any] = json.loads(demo.DEMO.read_text(encoding="utf-8"))
    datos["secciones"]["prova"] = {"valor": 3}
    ruta = tmp_path / "demo.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    assert demo.cargar(datetime(2027, 3, 17, 10, 30, tzinfo=comun.TZ), ruta)["secciones"]["prova"] == {"valor": 3}
