"""Tests del registro de secciones."""

import json
from pathlib import Path
from typing import Any

import pytest

from panel_diario import config, state
from panel_diario.sections import registry
from panel_diario.sections.base import Contexto, Seccion

PAQUETE = Path(__file__).resolve().parents[2] / "src" / "panel_diario"
IDS = [s.id for s in registry.SECCIONES]
TARJETAS = [i for i in IDS if i != "drawdown"]  # las caídas, sin tarjeta propia


def test_ids_unicos_y_orden_por_defecto_del_panel() -> None:
    assert len(IDS) == len(set(IDS))
    assert IDS == [
        "avisos", "tiempo", "aire", "agenda", "plans", "llum", "carburants",
        "indices", "acciones", "etf", "cripto", "drawdown", "esports", "noticias",
    ]  # fmt: skip


def test_cada_seccion_tiene_datos_de_demo() -> None:
    demo = json.loads((PAQUETE / "demo.json").read_text(encoding="utf-8"))
    assert set(IDS) <= set(demo["secciones"])


def test_pintores_y_registro_coinciden() -> None:
    ficheros = {p.stem for p in (PAQUETE / "ui" / "panel" / "sections").glob("*.js")}
    con_pintor = {s.id for s in registry.SECCIONES if s.pintor}
    assert ficheros == con_pintor


def test_orden_de_config_y_las_que_faltan_al_final() -> None:
    cfg = {"secciones": {"orden": ["noticias", "tiempo", "noticias", "inventada", 3]}}
    ids = [s.id for s in registry.ordenadas(cfg)]
    assert ids[:2] == ["noticias", "tiempo"] and sorted(ids) == sorted(TARJETAS)
    assert ids[2:] == [i for i in TARJETAS if i not in ("noticias", "tiempo")]


def test_ocultas_no_son_visibles() -> None:
    cfg = {"secciones": {"ocultas": ["llum", "borsa"]}}
    assert registry.ocultas(cfg) == {"llum", "borsa"}
    assert [s.id for s in registry.visibles(cfg)] == [i for i in TARJETAS if i not in ("llum", "borsa")]


def test_sin_clave_secciones_todas_visibles() -> None:
    assert [s.id for s in registry.visibles({})] == TARJETAS


def _falsa(id_: str, **k: Any) -> Seccion:
    return Seccion(id_, lambda cfg, ctx: {"de": id_}, **k)


def test_las_ocultas_no_se_piden(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "SECCIONES", [_falsa("a"), _falsa("b")])
    t = state.tareas({"secciones": {"ocultas": ["b"]}})
    assert list(t) == ["a"] and t["a"]() == {"de": "a"}


def test_una_seccion_mal_configurada_no_se_pide_y_se_apunta(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mala = _falsa("mala", validar=lambda cfg: ["error.falta_url"])
    monkeypatch.setattr(registry, "SECCIONES", [_falsa("buena"), mala])
    monkeypatch.setattr(state, "CACHE", tmp_path / "cache.json")
    assert list(state.tareas({})) == ["buena"]
    e = state.Estado()
    state.actualizar(e, {})
    assert e.datos["secciones"] == {"buena": {"de": "buena"}}
    assert e.datos["sin_configurar"] == {"mala": ["error.falta_url"]}


def test_la_seccion_recibe_la_carpeta_de_datos(monkeypatch: pytest.MonkeyPatch) -> None:
    vista: list[Contexto] = []
    monkeypatch.setattr(registry, "SECCIONES", [Seccion("x", lambda cfg, ctx: vista.append(ctx))])
    state.tareas({})["x"]()
    assert vista[0].datos_dir == state.DATOS_DIR


def test_los_defaults_incluyen_los_de_cada_seccion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "SECCIONES", [_falsa("x", claves={"x": {"activa": False, "dias": 3}})])
    assert config.valor({}, "x.dias") == 3
    assert config.valor({}, "actualizar_minutos") == 30  # los generales siguen ahí


# --- Caídas dentro de las listas -------------------------------------


def _mercados(**listas: list[str]) -> dict:
    cfg: dict = {lista: {"valores": [{"simbolo": s} for s in simbolos]} for lista, simbolos in listas.items()}
    return cfg


def test_las_caidas_no_tienen_tarjeta_ni_salen_en_el_orden() -> None:
    assert not registry.por_id()["drawdown"].tarjeta
    cfg = {"secciones": {"orden": ["drawdown", "tiempo"], "ocultas": ["drawdown"]}}
    assert "drawdown" not in [s.id for s in registry.ordenadas(cfg)]
    assert [s.id for s in registry.ordenadas(cfg)][0] == "tiempo"


def test_cada_seguido_sale_en_su_lista_en_el_orden_en_que_se_marco() -> None:
    cfg = _mercados(etf=["A.DE", "B.DE"], cripto=["BTC-EUR"])
    cfg["drawdown"] = {"seguidos": [{"simbolo": "BTC-EUR"}, {"simbolo": "B.DE"}, {"simbolo": "A.DE"}]}
    assert registry.reparto_caidas(cfg) == {"cripto": ["BTC-EUR"], "etf": ["B.DE", "A.DE"]}


def test_un_seguido_en_dos_listas_sale_en_la_primera_visible_del_orden() -> None:
    cfg = _mercados(indices=["GC=F"], etf=["GC=F"])
    cfg["drawdown"] = {"seguidos": [{"simbolo": "GC=F"}]}
    assert registry.reparto_caidas(cfg) == {"indices": ["GC=F"]}
    cfg["secciones"] = {"orden": ["etf", "indices"]}
    assert registry.reparto_caidas(cfg) == {"etf": ["GC=F"]}  # con el orden cambiado
    cfg["secciones"] = {"ocultas": ["etf"]}
    assert registry.reparto_caidas(cfg) == {"indices": ["GC=F"]}  # la primera que no está oculta


def test_con_su_lista_oculta_o_sin_lista_no_sale() -> None:
    cfg = _mercados(etf=["A.DE"])
    cfg["drawdown"] = {"seguidos": [{"simbolo": "A.DE"}, {"simbolo": "PERDIDO.DE"}]}
    assert registry.reparto_caidas(cfg) == {"etf": ["A.DE"]}  # PERDIDO.DE no está en ninguna
    cfg["secciones"] = {"ocultas": ["etf"]}
    assert registry.reparto_caidas(cfg) == {}


def test_las_caidas_se_piden_solo_si_alguna_sale(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _mercados(etf=["A.DE"])
    cfg["drawdown"] = {"seguidos": [{"simbolo": "A.DE"}]}
    assert "drawdown" in [s.id for s in registry.por_pedir(cfg)]
    assert "drawdown" in state.tareas(cfg)  # Se sigue pidiendo, con su propio intervalo
    cfg["secciones"] = {"ocultas": ["etf"]}
    assert "drawdown" not in [s.id for s in registry.por_pedir(cfg)]
    assert "drawdown" not in [s.id for s in registry.por_pedir({})]


def test_las_caidas_vencen_con_su_propio_intervalo() -> None:
    from datetime import datetime, timedelta

    cfg = _mercados(etf=["A.DE"])
    cfg["drawdown"] = {"seguidos": [{"simbolo": "A.DE"}], "actualizar_minutos": 15}
    e = state.Estado()
    ahora = datetime.now().astimezone()
    e.datos["actualizado_en"] = {"drawdown": (ahora - timedelta(minutes=16)).isoformat()}
    assert "drawdown" in state.vencidas(e, cfg, ahora)
    e.datos["actualizado_en"] = {"drawdown": (ahora - timedelta(minutes=10)).isoformat()}
    assert "drawdown" not in state.vencidas(e, cfg, ahora)
