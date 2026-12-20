"""Comportamiento de ui/panel/cabeceras.js con elementos de mentira (node): teclado, estado abierto/cerrado,
resumen de la cabecera y reaplicado tras repintar la tarjeta."""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ui.pintores import NODE, UI, requiere_node

pytestmark = requiere_node
PRUEBA = Path(__file__).parent / "prueba_cabeceras.mjs"


@pytest.fixture(scope="module")
def r() -> dict[str, Any]:
    assert NODE
    salida = subprocess.run(
        [NODE, str(PRUEBA), str(UI / "panel" / "cabeceras.js")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(salida.stdout)


def test_la_cabecera_dice_si_esta_abierta_y_se_puede_enfocar(r: dict[str, Any]) -> None:
    assert r["plegada"] == {"role": "button", "expandida": "false", "tab": 0}
    assert r["abierta"] == "true"
    assert r["boton_intacto"]


def test_enter_y_espacio_pliegan_la_cabecera_enfocada(r: dict[str, Any]) -> None:
    assert r["enter"] == {"hecho": True, "prevenido": True, "alterna": True}
    assert r["espacio"] is True


def test_otras_teclas_y_elementos_de_dentro_no_la_pliegan(r: dict[str, Any]) -> None:
    assert r["otra_tecla"] is False
    assert r["dentro"] is False


def test_enter_sobre_un_titular_enfocado_lo_abre(r: dict[str, Any]) -> None:
    assert r["titular"] == {"hecho": True, "clics": 1, "prevenido": True}


def test_el_resumen_se_inserta_antes_de_hace_se_actualiza_y_se_quita(r: dict[str, Any]) -> None:
    assert r["resumen"] == {"texto": "18°", "antes_de_hace": True}
    assert r["sin_reescribir"]  # el mismo texto no toca el DOM: así el observador no se llama a sí mismo
    assert r["actualizado"] == "19°"
    assert r["quitado"]
    assert r["sin_datos"]
    assert r["error_contenido"]  # un resumen que falla no rompe el panel


def test_al_repintar_la_tarjeta_se_vuelve_a_aplicar_la_cabecera(r: dict[str, Any]) -> None:
    assert r["observadores"] == 1  # una sola vigilancia por tarjeta
    assert r["reaplicado"] == 1
