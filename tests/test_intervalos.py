"""Intervalos por sección y planificador por minuto (spec 002, RF-36 y RF-40)."""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from panel_diario import app, state
from panel_diario.sections import registry
from panel_diario.sections.base import Seccion
from panel_diario.sources import comun

AHORA = datetime(2027, 3, 17, 10, 30, tzinfo=comun.TZ)
pedidas: list[str] = []


def _seccion(id_: str, **k: Any) -> Seccion:
    def obtener(cfg: dict, ctx: object) -> dict:
        pedidas.append(id_)
        return {"de": id_}

    return Seccion(id_, obtener, **k)


@pytest.fixture(autouse=True)
def registro(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    pedidas.clear()
    propia = _seccion("propia", intervalo=lambda cfg: cfg.get("propia_min", 5))
    monkeypatch.setattr(registry, "SECCIONES", [_seccion("general"), propia])
    monkeypatch.setattr(state, "CACHE", tmp_path / "cache.json")
    monkeypatch.setattr(comun, "ahora_local", lambda: AHORA)


def _estado(hace_min: dict[str, float]) -> state.Estado:
    e = state.Estado()
    e.datos["actualizado_en"] = {k: (AHORA - timedelta(minutes=m)).isoformat() for k, m in hace_min.items()}
    return e


def test_minutos_general_con_minimo_y_propio() -> None:
    general, propia = registry.SECCIONES
    assert state.minutos(general, {}) == 30  # el valor por defecto de config
    assert state.minutos(general, {"actualizar_minutos": 3}) == 10  # 10 como mínimo
    assert state.minutos(propia, {"actualizar_minutos": 60}) == 5  # el suyo, no el general


def test_vencen_las_que_pasan_su_intervalo_y_las_nuevas() -> None:
    assert state.vencidas(_estado({}), {}, AHORA) == {"general", "propia"}
    assert state.vencidas(_estado({"general": 29, "propia": 4}), {}, AHORA) == set()
    assert state.vencidas(_estado({"general": 30, "propia": 4}), {}, AHORA) == {"general"}
    assert state.vencidas(_estado({"general": 10, "propia": 6}), {}, AHORA) == {"propia"}


def test_ocultas_y_mal_configuradas_no_vencen(monkeypatch: pytest.MonkeyPatch) -> None:
    mala = _seccion("mala", validar=lambda cfg: ["x.falta"])
    monkeypatch.setattr(registry, "SECCIONES", [*registry.SECCIONES, mala])
    assert state.vencidas(_estado({}), {"secciones": {"ocultas": ["propia"]}}, AHORA) == {"general"}


def test_el_paso_solo_pide_las_vencidas_y_una_caida_no_se_reintenta_cada_minuto() -> None:
    e = _estado({"general": 5})
    assert app.paso_actualizacion(e, {}) and pedidas == ["propia"]
    assert "general" not in e.datos["secciones"]  # no se ha pedido
    # La propia falla: su dato bueno se queda viejo, pero el intento cuenta para el intervalo
    e.datos["actualizado_en"].pop("propia")
    assert not app.paso_actualizacion(e, {})


def test_actualitza_ara_pide_todas_las_visibles() -> None:
    e = _estado({"general": 1, "propia": 1})
    assert state.vencidas(e, {}, AHORA) == set()
    state.actualizar(e, {})  # lo que hace Api.refrescar (RF-40)
    assert sorted(pedidas) == ["general", "propia"]


def test_el_etf_lleva_su_propio_intervalo() -> None:
    from panel_diario.sections import drawdown

    assert state.minutos(drawdown.SECCION, {"actualizar_minutos": 60}) == 30
    assert state.minutos(drawdown.SECCION, {"drawdown": {"actualizar_minutos": 15}}) == 15
