"""Tests del estado y la caché del panel (state.py)."""

import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from panel_diario import VERSION, state


@pytest.fixture
def cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    ruta = tmp_path / "cache.json"
    monkeypatch.setattr(state, "CACHE", ruta)
    return ruta


def test_arranca_con_la_cache_de_la_misma_version(cache: Path) -> None:
    cache.write_text(json.dumps({"version": VERSION, "secciones": {"llum": {"ara": 0.1}}, "leidos": ["u"]}))
    assert state.Estado().datos["secciones"] == {"llum": {"ara": 0.1}}


def test_la_cache_de_otra_version_no_se_pinta(cache: Path) -> None:
    # Una versión anterior puede haber guardado una sección con otro formato (p. ej. los carburantes
    # con "gasolineres"): si su fuente falla al arrancar, el panel no la sabría pintar.
    viejo = {"secciones": {"carburants": {"gasolineres": []}}, "errores": {"x": "y"}, "leidos": ["u"]}
    cache.write_text(json.dumps(viejo))
    datos = state.Estado().datos
    assert datos["secciones"] == {} and datos["errores"] == {}
    assert datos["leidos"] == ["u"]  # lo leído no depende del formato de las secciones


def test_sin_cache_no_lee_la_de_disco(cache: Path) -> None:
    # La demo no debe depender del estado personal: una cache.json real con secciones «por
    # configurar» ocultaba en --demo las que la demo sí trae (Índices y Cripto).
    guardado = {"version": VERSION, "sin_configurar": {"indices": ["x"]}, "leidos": ["u"]}
    cache.write_text(json.dumps(guardado))
    datos = state.Estado(con_cache=False).datos
    assert "sin_configurar" not in datos and datos["leidos"] == []


def test_la_cache_guarda_su_version(cache: Path) -> None:
    e = state.Estado()
    e.guardar()
    assert json.loads(cache.read_text())["version"] == VERSION


def test_cache_ilegible_se_ignora(cache: Path) -> None:
    cache.write_text("{no es json")
    assert state.Estado().datos["secciones"] == {}


# --- Ronda de actualización --------------------------------------------------------------


def _ok(valor: Any) -> Any:
    return lambda: valor


def _falla() -> Any:
    raise RuntimeError("servidor caído")


def test_la_ronda_guarda_lo_bueno_y_conserva_el_dato_anterior_de_lo_que_falla(cache: Path) -> None:
    e = state.Estado()
    e.datos["secciones"]["llum"] = {"ara": 0.1}
    state.actualizar(e, {}, {"tiempo": _ok({"t": 20}), "llum": _falla})
    assert e.datos["secciones"] == {"tiempo": {"t": 20}, "llum": {"ara": 0.1}}
    assert "servidor caído" in e.datos["errores"]["llum"]
    assert set(e.datos["actualizado_en"]) == {"tiempo"}
    assert state.ultima_actualizacion(e, "tiempo") is not None and state.ultima_actualizacion(e, "llum") is None
    assert not e.actualizando


def test_una_seccion_lenta_no_bloquea_la_ronda(cache: Path) -> None:
    libera = threading.Event()

    def lenta() -> Any:
        libera.wait(5)
        return {"tard": True}

    e = state.Estado()
    inicio = time.monotonic()
    state.actualizar(e, {}, {"lenta": lenta, "rapida": _ok(1)}, plazo_ronda=0.3)
    libera.set()
    assert time.monotonic() - inicio < 2
    assert e.datos["secciones"] == {"rapida": 1}
    assert "lenta" in e.datos["errores"]


def test_la_seccion_ve_el_plazo_de_la_ronda(cache: Path) -> None:
    vistos: list[float | None] = []
    state.actualizar(state.Estado(), {}, {"x": lambda: vistos.append(state.comun.PLAZO.get())}, plazo_ronda=30)
    assert vistos[0] is not None and vistos[0] - time.monotonic() <= 30
    assert state.comun.PLAZO.get() is None  # fuera de la ronda no queda plazo


def test_los_errores_de_otras_secciones_se_conservan(cache: Path) -> None:
    e = state.Estado()
    e.datos["errores"] = {"llum": "caída", "tiempo": "caída"}
    state.actualizar(e, {}, {"tiempo": _ok(1)})
    assert e.datos["errores"] == {"llum": "caída"}


def test_las_noticias_separan_titulares_y_fuentes_caidas(cache: Path) -> None:
    e = state.Estado()
    state.actualizar(e, {}, {"noticias": _ok((["titular"], ["Medi"]))})
    assert e.datos["secciones"]["noticias"] == ["titular"] and e.datos["fuentes_caidas"] == ["Medi"]


def test_no_lanza_una_segunda_ronda_mientras_hay_una_en_curso(cache: Path) -> None:
    e = state.Estado()
    dentro, libera = threading.Event(), threading.Event()
    llamadas: list[int] = []

    def tarea() -> Any:
        llamadas.append(1)
        dentro.set()
        libera.wait(5)
        return 1

    h = threading.Thread(target=state.actualizar, args=(e, {}, {"x": tarea}))
    h.start()
    assert dentro.wait(5)
    state.actualizar(e, {}, {"x": tarea})  # segunda petición durante la primera: no hace nada
    libera.set()
    h.join(5)
    assert llamadas == [1] and not e.actualizando


def test_empezar_y_terminar() -> None:
    e = state.Estado.__new__(state.Estado)
    e.lock = threading.Lock()
    e.actualizando = False
    assert e.empezar() and not e.empezar()
    e.terminar()
    assert e.empezar()
