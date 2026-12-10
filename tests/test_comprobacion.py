"""Comprobación del panel real al arrancar (comprobacion.py, 6.2.1)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from panel_diario import comprobacion

BIEN = {"textos": 506, "version": "9.9.9", "titulos": ["Temps", "Agenda"]}


def test_panel_bien_sin_problemas() -> None:
    assert comprobacion.valorar(BIEN, "9.9.9") == []


def test_panel_con_claves_y_sin_datos_como_el_de_6_2_0() -> None:
    # El panel real de 6.2.0 tras un arranque lento: sin textos, sin D y con las claves de título
    pagina = {"textos": 0, "version": None, "titulos": ["tiempo.titulo", "mercados.titulo.etf"]}
    problemas = comprobacion.valorar(pagina, "9.9.9")
    assert problemas[0] == "sin textos de interfaz"
    assert problemas[1] == "sin datos de Python"
    assert "tiempo.titulo" in problemas[2]


def test_pagina_que_no_responde() -> None:
    assert comprobacion.valorar(None, "9.9.9") == ["la página del panel no responde"]


def test_titulo_con_punto_que_no_es_clave() -> None:
    # Un título de verdad con punto («Carburants · preu mitjà ...») no cuenta como clave
    assert comprobacion.valorar({**BIEN, "titulos": ["Preu de la llum", "ETF"]}, "9.9.9") == []


@pytest.fixture(autouse=True)
def sin_esperas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comprobacion.time, "sleep", lambda s: None)


def test_reintenta_y_escribe_ok(tmp_path: Path) -> None:
    respuestas = iter([json.dumps({"textos": 0, "version": None, "titulos": []}), json.dumps(BIEN)])
    assert comprobacion.comprobar(lambda js: next(respuestas), "9.9.9", tmp_path) == []
    r = json.loads((tmp_path / comprobacion.FICHERO).read_text(encoding="utf-8"))
    assert r["ok"] is True and r["version"] == "9.9.9"


def test_error_tras_los_intentos(tmp_path: Path) -> None:
    def falla(js: str) -> str:
        raise RuntimeError("sin ventana")

    problemas = comprobacion.comprobar(falla, "9.9.9", tmp_path, intentos=2)
    assert problemas == ["la página del panel no responde"]
    assert json.loads((tmp_path / comprobacion.FICHERO).read_text(encoding="utf-8"))["ok"] is False


def test_en_la_demo_no_escribe(tmp_path: Path) -> None:
    comprobacion.comprobar(lambda js: BIEN, "9.9.9", None)
    assert not (tmp_path / comprobacion.FICHERO).exists()
