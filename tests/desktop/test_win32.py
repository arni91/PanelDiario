"""Tests de win32.py: el ancho que pide la página se pasa a píxeles reales con cualquier escala."""

import pytest

from panel_diario.desktop import win32


@pytest.mark.parametrize(
    ("pedido", "vista", "real_actual", "esperado"),
    [
        (134, 134, 134, 134),  # sin escala: igual
        (134, 160, 200, 168),  # escalado del 125 %: la página ve 160 px donde hay 200 reales
        (134, 107.2, 134, 168),  # zoom del 125 % sin escalado de Windows (lo que cortaba el «0%»)
    ],
)
def test_el_ancho_pedido_se_pasa_a_pixeles_reales_con_la_vista(
    pedido: int, vista: float, real_actual: int, esperado: int
) -> None:
    assert win32.ancho_en_pixeles_reales(pedido, real_actual, 34, 34, vista) == esperado


def test_sin_vista_usa_la_proporcion_del_alto() -> None:
    # Compatibilidad: si la página no dice cuánto ve, se usa alto real / alto de la página
    assert win32.ancho_en_pixeles_reales(100, 300, 51, 34, None) == 150


@pytest.mark.parametrize(
    ("derecha", "ancho", "esperado"),
    [
        (1900, 166, 1734),  # dentro de la pantalla: el borde derecho no se mueve
        (1946, 166, 1754),  # se salía 26 px por la derecha: se pega al borde del monitor
        (150, 166, 0),  # ni por la izquierda
    ],
)
def test_al_cambiar_de_ancho_la_ficha_no_se_sale_del_monitor(derecha: int, ancho: int, esperado: int) -> None:
    assert win32.x_con_borde_derecho(derecha, ancho, 0, 1920) == esperado


# Píldora: área de trabajo del monitor donde queda, con el mismo margen en los cuatro lados (6.2.2)
UN_MONITOR = (0, 0, 1920, 1040)  # 1920x1080 con la barra de tareas abajo
IZQUIERDA = (-1280, 0, 1280, 984)  # segundo monitor a la izquierda: x negativa


def _monitores(x: int, y: int) -> tuple[int, int, int, int]:
    return IZQUIERDA if x < 0 else UN_MONITOR


@pytest.mark.parametrize(
    ("x", "y", "esperado"),
    [
        (1800, -30, [1920 - 150 - 16, 16]),  # arrastrada fuera arriba a la derecha: al margen, no pegada
        (500, 300, [500, 300]),  # en medio: no se toca
        (-20, 2000, [16, 1040 - 34 - 16]),  # abajo a la izquierda: encima de la barra de tareas, con margen
    ],
)
def test_la_pildora_no_pasa_del_margen_del_area_de_trabajo(x: int, y: int, esperado: list[int]) -> None:
    assert win32.colocar_en_area(x, y, 150, 34, UN_MONITOR) == esperado


@pytest.mark.parametrize(
    ("x", "y", "esperado"),
    [
        (1920 - 150 - 50, 40, [1920 - 150 - 16, 16]),  # a 34 y 24 px del margen: imán a la esquina
        (1920 - 150 - 60, 200, [1920 - 150 - 60, 200]),  # a 44 px del margen derecho: se queda
        (30, 500, [16, 500]),  # cerca del borde izquierdo: solo ese borde
    ],
)
def test_al_soltarla_cerca_de_un_borde_el_iman_la_pone_al_margen(x: int, y: int, esperado: list[int]) -> None:
    assert win32.colocar_en_area(x, y, 150, 34, UN_MONITOR, iman=win32.IMAN_FICHA) == esperado


def test_con_dos_monitores_se_limita_al_monitor_donde_queda(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(win32, "area_del_monitor", _monitores)
    # En el monitor de la izquierda (x negativa), arrastrada a su esquina de arriba a la izquierda
    assert win32.posicion_de_ficha(-1290, -10, 150, 34) == [-1280 + 16, 16]
    # Y si se suelta cerca de su borde derecho, el imán la pone al margen de ese monitor, no del otro
    assert win32.posicion_de_ficha(-150 - 40, 400, 150, 34, iman=True) == [-150 - 16, 400]
    # En el principal, igual que con un monitor
    assert win32.posicion_de_ficha(1900, 5, 150, 34) == [1920 - 150 - 16, 16]


def test_al_cambiar_de_ancho_respeta_el_margen() -> None:
    assert win32.x_con_borde_derecho(1920, 166, 0, 1920, margen=16) == 1920 - 16 - 166


def test_fuera_de_windows_no_hay_monitor_secundario(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(win32.os, "name", "posix")
    assert win32.area_del_monitor_secundario() is None
