"""Sección de caídas: validación de los valores y niveles, intervalo y resumen."""

import pytest

from panel_diario.sections import drawdown

NIVEL = {"caida": -10, "extra_pct": 50}


def _cfg(*seguidos: object) -> dict:
    return {"drawdown": {"seguidos": list(seguidos)}}


def test_sin_valores_seguidos_es_valida() -> None:
    assert drawdown.SECCION.validar({}) == []
    assert drawdown.SECCION.validar({"drawdown": None}) == []
    assert drawdown.SECCION.validar(_cfg()) == []


def test_valor_con_niveles_correctos_es_valido() -> None:
    assert drawdown.SECCION.validar(_cfg({"simbolo": "EJEMPLO.DE", "niveles": [NIVEL, {"caida": -20.5}]})) == []


@pytest.mark.parametrize("valor", [{}, {"simbolo": ""}, {"simbolo": "   "}, {"simbolo": None}, "EJEMPLO.DE", 5])
def test_un_valor_sin_simbolo_es_un_error(valor: object) -> None:
    assert drawdown.SECCION.validar(_cfg({"simbolo": "OK.DE"}, valor)) == ["mercados.valor_invalido"]


@pytest.mark.parametrize(
    "nivel",
    [{"caida": 0}, {"caida": 10}, {"caida": "-10"}, {"caida": None}, {}, "-10", {"extra_pct": 50}],
)
def test_un_nivel_que_no_es_una_caida_negativa_es_un_error(nivel: object) -> None:
    cfg = _cfg({"simbolo": "EJEMPLO.DE", "niveles": [NIVEL, nivel]})
    assert drawdown.SECCION.validar(cfg) == ["drawdown.nivel_invalido"]


def test_el_simbolo_invalido_se_avisa_antes_que_los_niveles() -> None:
    cfg = _cfg({"simbolo": "", "niveles": [{"caida": 5}]})
    assert drawdown.SECCION.validar(cfg) == ["mercados.valor_invalido"]


def test_intervalo_por_defecto_y_el_de_config() -> None:
    assert callable(drawdown.SECCION.intervalo)
    assert drawdown.SECCION.intervalo({}) == 30
    assert drawdown.SECCION.intervalo({"drawdown": {"actualizar_minutos": 45}}) == 45
    assert drawdown.SECCION.intervalo({"drawdown": None}) == 30


def test_resumen_de_cada_valor_y_sin_configurar() -> None:
    valor = {
        "ticker": "EJEMPLO.DE",
        "precio": 90,
        "moneda": "EUR",
        "maximo": 120,
        "fecha_maximo": "2026-01-02",
        "caida": -25.0,
    }
    r = drawdown.SECCION.resumen({"valores": [valor, {**valor, "ticker": "OTRO.DE"}]})
    assert r.count(" | ") == 1
    assert "EJEMPLO.DE 90 EUR · máximo 120 (2026-01-02) · caída -25.0 %" in r
    assert drawdown.SECCION.resumen({"sin_configurar": True}) == "sin valores seguidos en config.json"


def test_no_tiene_tarjeta_propia() -> None:
    assert drawdown.SECCION.tarjeta is False
