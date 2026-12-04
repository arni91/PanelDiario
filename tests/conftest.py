"""Comunes a todos los tests: el idioma no depende del de Windows de quien los ejecuta."""

from collections.abc import Iterator

import pytest

from panel_diario import i18n


@pytest.fixture(autouse=True)
def idioma_fijo(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Catalán en todos los tests, como Windows en catalán; cada test que cambia de idioma lo
    hace con i18n.cambiar() o con su propio monkeypatch, y aquí se deshace."""
    monkeypatch.setattr(i18n, "por_defecto", lambda: "ca")
    anterior = i18n.idioma()
    i18n.cambiar("ca")
    yield
    i18n.cambiar(anterior)
