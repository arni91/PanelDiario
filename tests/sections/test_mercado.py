"""Fábrica de listas de mercado (_mercado.py): validación, opciones de las listas del día y resumen."""

import pytest

from panel_diario.catalog import markets as catalogo
from panel_diario.sections import _mercado, etf, indices

VALOR = {"simbolo": "EJEMPLO.DE"}


def test_una_lista_vacia_queda_por_configurar() -> None:
    assert etf.SECCION.validar({}) == ["mercados.sin_valores"]
    assert etf.SECCION.validar({"etf": {"valores": [], "del_dia": []}}) == ["mercados.sin_valores"]


def test_basta_con_una_lista_del_dia_o_con_un_valor() -> None:
    assert etf.SECCION.validar({"etf": {"valores": [VALOR]}}) == []
    assert etf.SECCION.validar({"etf": {"del_dia": ["most_actives_etfs"]}}) == []


@pytest.mark.parametrize("valor", [{}, {"simbolo": " "}, {"simbolo": None}, "EJEMPLO.DE"])
def test_un_valor_sin_simbolo_es_un_error(valor: object) -> None:
    assert etf.SECCION.validar({"etf": {"valores": [VALOR, valor]}}) == ["mercados.valor_invalido"]


def test_una_lista_del_dia_de_otro_mercado_es_desconocida() -> None:
    cfg = {"etf": {"valores": [VALOR], "del_dia": ["day_gainers"]}}  # es de acciones, no de ETF
    assert etf.SECCION.validar(cfg) == ["mercados.lista_desconocida"]


def test_los_indices_no_tienen_listas_del_dia() -> None:
    assert indices.SECCION.validar({"indices": {"valores": [VALOR], "del_dia": ["day_gainers"]}}) == [
        "mercados.lista_desconocida"
    ]
    assert "del_dia" not in indices.SECCION.claves["indices"]
    assert [c.ruta for c in indices.SECCION.campos] == ["indices.valores"]


def test_errores_acumulados_valor_y_lista() -> None:
    cfg = {"etf": {"valores": [{}], "del_dia": ["nope"]}}
    assert etf.SECCION.validar(cfg) == ["mercados.valor_invalido", "mercados.lista_desconocida"]


def test_las_opciones_de_las_listas_del_dia_son_las_del_catalogo() -> None:
    campo = next(c for c in etf.SECCION.campos if c.ruta == "etf.del_dia")
    assert campo.opciones is not None
    opciones = campo.opciones()
    assert [o["valor"] for o in opciones] == list(catalogo.DEL_DIA["etf"])
    assert all(o["clave"] == f"mercados.del_dia.{o['valor']}" for o in opciones)


def test_el_resumen_cuenta_valores_y_listas_del_dia() -> None:
    assert etf.SECCION.resumen({"valores": [1, 2, 3], "del_dia": [1]}) == "3 valores · 1 listas del día"
    assert etf.SECCION.resumen({"sin_configurar": True}) == "sin valores en config.json"


def test_cada_lista_se_define_con_su_propio_id_y_claves() -> None:
    s = _mercado.seccion("etf", "ETF (Yahoo Finance)")
    assert s.id == "etf" and set(s.claves["etf"]) == {"valores", "del_dia"}
