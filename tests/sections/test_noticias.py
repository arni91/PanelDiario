"""Sección de noticias: su validación de config.json (sin fuentes queda «por configurar»)."""

import pytest

from panel_diario.sections import noticias


@pytest.mark.parametrize("cfg", [{}, {"fuentes": None}, {"fuentes": []}, {"fuentes": {}}, {"fuentes": {"mundo": []}}])
def test_sin_fuentes_la_seccion_queda_por_configurar(cfg: dict) -> None:
    assert noticias.SECCION.validar(cfg) == ["noticias.sin_fuentes"]


def test_con_alguna_fuente_es_valida() -> None:
    cfg = {"fuentes": {"mundo": [], "cultura": [{"nombre": "A", "url": "u"}]}}
    assert noticias.SECCION.validar(cfg) == []
