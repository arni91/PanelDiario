"""Tests del puente con la píldora (app.py): el ancho se ajusta a lo que mide su contenido."""

from pathlib import Path
from typing import Any

import pytest

from panel_diario import app
from panel_diario.desktop import win32


class _Estado:
    datos: dict = {"secciones": {}}


@pytest.fixture
def llamadas(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """Sustituye las llamadas a Win32 y apunta con qué se han hecho."""
    vistas: list[tuple] = []

    def cambiar_ancho(hwnd: int, ancho: int, alto: int, padre: int | None = None, vista: float | None = None) -> int:
        vistas.append(("ancho", hwnd, ancho, alto, padre))
        if vista is not None:
            vistas.append(("vista", vista))
        return 900

    monkeypatch.setattr(app, "cambiar_ancho", cambiar_ancho)
    return vistas


def _ficha() -> app.ApiFicha:
    panel: Any = None
    estado: Any = _Estado()
    return app.ApiFicha(estado, panel, [1000, 20])


def test_sin_ventana_se_guarda_el_ancho_y_se_aplica_al_mostrarse(llamadas: list[tuple]) -> None:
    ficha = _ficha()
    assert ficha.ajustar_ancho(131.4)
    assert ficha.ancho == 131 and llamadas == []
    ficha._hwnd = 7
    ficha.aplicar_ancho()
    assert llamadas == [("ancho", 7, 131, app.ALTO_FICHA, None)]
    assert ficha.pos == [900, 20]  # borde derecho fijo: la x cambia, la y no


def test_anclada_al_escritorio_se_coloca_respecto_al_escritorio(llamadas: list[tuple]) -> None:
    ficha = _ficha()
    ficha._hwnd, ficha.anclaje = 7, (7, 99)
    ficha.ajustar_ancho(120)
    assert llamadas[0] == ("ancho", 7, 120, app.ALTO_FICHA, 99)


def test_el_mismo_ancho_no_se_vuelve_a_aplicar(llamadas: list[tuple]) -> None:
    ficha = _ficha()
    ficha._hwnd = 7
    ficha.ajustar_ancho(120)
    ficha.ajustar_ancho(120)
    assert len(llamadas) == 1  # un solo cambio de ancho, no dos


@pytest.mark.parametrize(("pedido", "queda"), [(0, app.ANCHO_FICHA_MIN), (5000, app.ANCHO_FICHA_MAX)])
def test_un_ancho_absurdo_se_limita(llamadas: list[tuple], pedido: int, queda: int) -> None:
    ficha = _ficha()
    ficha.ajustar_ancho(pedido)
    assert ficha.ancho == queda


def test_si_windows_falla_no_rompe_y_lo_reintenta(monkeypatch: pytest.MonkeyPatch) -> None:
    def falla(*_: object) -> int:
        raise OSError("SetWindowPos falló")

    monkeypatch.setattr(app, "cambiar_ancho", falla)
    ficha = _ficha()
    ficha._hwnd = 7
    assert ficha.ajustar_ancho(120) is False
    assert ficha._ancho_aplicado is None  # la siguiente medida lo vuelve a intentar


def test_el_ancho_de_la_vista_llega_a_windows(llamadas: list[tuple]) -> None:
    # La página dice cuántos px ve ahora: así el ancho real sale bien aunque tenga zoom
    ficha = _ficha()
    ficha._hwnd = 7
    ficha.ajustar_ancho(134, 107.2)
    assert ("vista", 107.2) in llamadas


def test_al_arrastrar_no_se_sale_por_la_derecha_aunque_tenga_zoom(monkeypatch: pytest.MonkeyPatch) -> None:
    # Con zoom, la ventana real (186 px) es más ancha que el ancho de la página (150 px):
    # el límite de la pantalla se calcula con el tamaño real, si no, sobresale un trozo.
    monkeypatch.setattr(app, "tamano_ventana", lambda hwnd: (186, 40))
    monkeypatch.setattr(app, "posicion_de_ficha", lambda x, y, w, h, iman=False: [min(x, 1920 - w), max(y, 0)])
    movida: list[list[int]] = []
    monkeypatch.setattr(app, "mover_hija", lambda hwnd, padre, pos: movida.append(pos))
    ficha = _ficha()
    ficha._hwnd, ficha.anclaje, ficha.ancho = 7, (7, 99), 150
    ficha.mover_rel(5000, -50)
    if ficha._guardar_tm:
        ficha._guardar_tm.cancel()
    assert movida == [[1920 - 186, 0]]


def _un_monitor(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un monitor de 1920x1080 con la barra de tareas: el de app.py y el que usa win32.posicion_de_ficha
    (si no, salía la pantalla de quien pasa los tests)."""
    monkeypatch.setattr(app, "area_del_monitor", lambda x, y: (0, 0, 1920, 1040))
    monkeypatch.setattr(win32, "area_del_monitor", lambda x, y: (0, 0, 1920, 1040))


def test_al_soltarla_se_aplica_el_iman_y_se_guarda(monkeypatch: pytest.MonkeyPatch) -> None:
    # Mientras se arrastra, sin imán; al soltarla, con imán (6.2.2)
    monkeypatch.setattr(app, "tamano_ventana", lambda hwnd: (150, 34))
    _un_monitor(monkeypatch)
    movida: list[list[int]] = []
    monkeypatch.setattr(app, "mover_hija", lambda hwnd, padre, pos: movida.append(pos))
    ficha = _ficha()
    ficha._hwnd, ficha.anclaje, ficha.pos = 7, (7, 99), [1700, 50]
    ficha.mover_rel(30, -10)  # a 24 px del margen derecho y 24 del de arriba: aún sin imán
    ficha.soltar()
    if ficha._guardar_tm:
        ficha._guardar_tm.cancel()
    assert movida == [[1730, 40], [1920 - 150 - 16, 16]]
    assert ficha.pos == [1754, 16]


def test_sin_posicion_guardada_sale_arriba_a_la_derecha_con_el_margen(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    monkeypatch.setattr(app, "POSICION", tmp_path / "no-existe.json")
    _un_monitor(monkeypatch)
    assert app.posicion_inicial_ficha() == [1920 - app.ANCHO_FICHA - 16, 16]


def test_una_posicion_guardada_pegada_al_borde_recibe_el_margen(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    pos = tmp_path / "pos.json"
    pos.write_text('{"x": 1744, "y": 0}', encoding="utf-8")
    monkeypatch.setattr(app, "POSICION", pos)
    monkeypatch.setattr(app, "escritorio_virtual", lambda: (0, 0, 1920, 1080))
    _un_monitor(monkeypatch)
    assert app.posicion_inicial_ficha() == [1920 - app.ANCHO_FICHA - 16, 16]


# --- Caídas dentro de las listas ---------------------------------------------


def test_el_panel_recibe_donde_sale_cada_caida_y_no_su_tarjeta() -> None:
    from panel_diario import demo
    from panel_diario.sources import comun
    from panel_diario.state import Estado

    estado = Estado(con_cache=False)
    estado.datos.update(demo.cargar(comun.ahora_local()))
    cfg = {"etf": {"valores": [{"simbolo": "PROPI.DE"}]}, "drawdown": {"seguidos": [{"simbolo": "PROPI.DE"}]}}
    d = app.Api(estado, cfg, {}).obtener()
    assert d["caidas_reparto"] == {"etf": ["PROPI.DE"]}
    assert "drawdown" not in [s["id"] for s in d["secciones_orden"]]
    # En la demo, con sus propias listas: config.json (o lo guardado en Ajustes) no cambia dónde salen
    d = app.Api(estado, cfg, {}, demo=True).obtener()
    assert d["caidas_reparto"] == {"etf": ["EXEMPLE.DE"], "cripto": ["BTC-EUR"]}
    d = app.Api(estado, {**cfg, "secciones": {"ocultas": ["etf"]}}, {}, demo=True).obtener()
    assert d["caidas_reparto"] == {"cripto": ["BTC-EUR"]}  # su lista oculta: no sale


def _panel_con_segunda_pantalla(monkeypatch: pytest.MonkeyPatch, segunda: tuple[int, int, int, int] | None) -> app.Api:
    """Un panel con la principal de 1920x1040 y, si se pide, una segunda pantalla."""
    _un_monitor(monkeypatch)
    monkeypatch.setattr(app, "area_del_monitor_secundario", lambda: segunda)
    estado: Any = _Estado()
    panel = app.Api(estado, {}, {})
    panel._alto = 600
    return panel


def test_con_segunda_pantalla_y_la_pildora_en_la_principal_el_panel_va_arriba_a_la_derecha_de_la_segunda(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    panel = _panel_con_segunda_pantalla(monkeypatch, (-1920, 0, 1536, 816))
    panel._ficha = _ficha()  # en [1000, 20]: la pantalla principal
    panel._colocar()
    assert panel._pos == [-1920 + 1536 - app.ANCHO - 12, 24]


def test_con_segunda_pantalla_y_la_pildora_en_ella_el_panel_se_coloca_junto_a_la_pildora(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    panel = _panel_con_segunda_pantalla(monkeypatch, (1920, 0, 1536, 816))
    ficha = _ficha()
    ficha.pos = [2500, 20]
    panel._ficha = ficha
    panel._colocar()
    assert panel._pos == [2500 + ficha.ancho - app.ANCHO, 20 + app.ALTO_FICHA + 8]


def test_sin_segunda_pantalla_el_panel_sigue_a_la_pildora_en_la_principal(monkeypatch: pytest.MonkeyPatch) -> None:
    panel = _panel_con_segunda_pantalla(monkeypatch, None)
    ficha = _ficha()
    panel._ficha = ficha
    panel._colocar()
    assert panel._pos == [1000 + ficha.ancho - app.ANCHO, 20 + app.ALTO_FICHA + 8]


def test_el_panel_ya_no_se_oculta_al_perder_el_foco() -> None:
    assert not hasattr(app.Api, "ocultar_por_foco")
    js = (Path(__file__).parent.parent / "src/panel_diario/ui/panel/panel.js").read_text(encoding="utf-8")
    assert 'addEventListener("blur"' not in js
