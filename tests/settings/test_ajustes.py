"""Tests del puente de la ventana de Ajustes (settings/ajustes.py). Sin red ni ventanas reales."""

import json
from pathlib import Path
from typing import Any

import pytest

from panel_diario import config
from panel_diario.settings.ajustes import ApiAjustes
from panel_diario.sources import agenda, comun


def plantilla() -> dict:
    return config.cargar_config(config.EJEMPLO, escribir_migracion=False)


class VentanaFalsa:
    """Lo que ApiAjustes usa de webview.Window: apunta lo que se le pide."""

    def __init__(self, respuesta: Any = True) -> None:
        self.llamadas: list[str] = []
        self._respuesta = respuesta

    def evaluate_js(self, js: str) -> Any:
        self.llamadas.append(js)
        return self._respuesta

    def show(self) -> None:
        self.llamadas.append("show")

    def restore(self) -> None:
        self.llamadas.append("restore")

    def hide(self) -> None:
        self.llamadas.append("hide")


def test_inicio_da_la_config_el_esquema_y_las_opciones() -> None:
    cfg = plantilla()
    ini = ApiAjustes(cfg, lambda c: None).inicio()
    assert ini["modo"] == "ajustes" and ini["cfg"]["idioma"] == "ca"  # sin idioma: el que se usa
    assert "idioma" not in cfg  # la config de partida no se toca
    assert [g["id"] for g in ini["esquema"]["grupos"]][0] == "general"
    assert len(ini["ciudades"]) >= 10 and ini["calendarios"][-1]["id"] == "altre"
    assert ini["grupos_medios"] and ini["pestanas_catalogo"][0] == "portades"
    assert ini["noticias_actuales"]["medios"]  # la plantilla ya trae medios del catálogo
    json.dumps(ini)


def test_inicio_sin_apariencia_muestra_la_de_por_defecto() -> None:
    """Un config de 6.1 no trae tema, acento ni densidad (sin migración): Ajustes muestra los de por defecto,
    no «-» ni ningún acento elegido; un valor que no existe se queda, para marcarlo como error."""
    cfg = {k: v for k, v in plantilla().items() if k not in config.APARIENCIA}
    cfg["densidad"] = "enorme"
    ini = ApiAjustes(cfg, lambda c: None).inicio()
    assert (ini["cfg"]["tema"], ini["cfg"]["acento"], ini["cfg"]["densidad"]) == ("auto", "salvia", "enorme")
    assert "tema" not in cfg  # la config de partida no se toca


def test_textos_en_el_idioma_pedido_o_el_actual() -> None:
    api = ApiAjustes(plantilla(), lambda c: None)
    assert api.textos("en")["textos"]["ajustes.titulo"] == "Settings"
    assert api.textos("xx")["idioma"] == "ca"


def test_guardar_valido_entrega_la_config_limpia() -> None:
    recibidas: list[dict] = []
    api = ApiAjustes(plantilla(), recibidas.append, modo="guiat")
    nueva = {**plantilla(), "idioma": "es", "etf": {"valores": [{"simbolo": " vwce.de "}], "del_dia": []}}
    r = api.guardar(nueva)
    assert r["ok"] is True and recibidas[0]["etf"]["valores"] == [{"simbolo": "VWCE.DE"}]
    assert api._modo == "ajustes"  # tras el modo guiado, la próxima vez se abre como Ajustes


def test_guardar_con_errores_no_entrega_nada() -> None:
    recibidas: list[dict] = []
    api = ApiAjustes(plantilla(), recibidas.append)
    r = api.guardar({**plantilla(), "idioma": "ca", "actualizar_minutos": 1})
    assert r["ok"] is False and r["errores"]["actualizar_minutos"]["clave"] == "ajustes.error.rango"
    assert recibidas == []


def test_errores_como_claves_sin_lanzar_excepciones(monkeypatch: pytest.MonkeyPatch) -> None:
    api = ApiAjustes(plantilla(), lambda c: None)
    assert api.buscar_lugar(" ") == {"ok": False, "error": {"clave": "ajustes.error.ciudad_vacia", "vars": {}}}

    def sin_red(url: str, **kw: Any) -> None:
        raise ConnectionError("sense connexió")

    monkeypatch.setattr(comun, "get", sin_red)
    r = api.buscar_lugar("Girona")
    assert r["error"]["clave"] == "ajustes.error.red" and "sense connexió" in r["error"]["vars"]["motivo"]


def test_un_fallo_inesperado_del_calendario_no_enseña_la_direccion(monkeypatch: pytest.MonkeyPatch) -> None:
    def falla(url: str) -> int:
        raise RuntimeError(f"fallo leyendo {url}")

    monkeypatch.setattr(agenda, "comprobar_ical", falla)
    r = ApiAjustes(plantilla(), lambda c: None).verificar_ical("https://cal.example.com/secret-xyz.ics")
    assert r["ok"] is False and "secret-xyz" not in json.dumps(r)


def test_noticias_rehace_pestanas_y_fuentes() -> None:
    r = ApiAjustes(plantilla(), lambda c: None).noticias({"medios": ["Ara"]}, {"seccions": ["portades", "cultura"]})
    assert r["ok"] and r["datos"]["pestanas"] == [{"id": "portades"}, {"id": "cultura"}]  # sin nombre


def test_una_sola_ventana_que_se_trae_al_frente() -> None:
    """Abrirla otra vez no crea otra; la página decide si conserva los cambios."""
    api = ApiAjustes(plantilla(), lambda c: None)
    ventana = VentanaFalsa()
    api._ventana = ventana  # type: ignore[assignment]
    api._mostrar("ajustes", "casa")
    assert ventana.llamadas == ['window.abrir && window.abrir("ajustes", "casa")', "show", "restore"]


def test_cerrar_pregunta_a_la_pagina_y_si_no_responde_se_oculta() -> None:
    """La X la atiende la página (pregunta si hay cambios); sin respuesta, se oculta."""
    import threading

    for respuesta, ocultada in ((True, False), (None, True)):
        api = ApiAjustes(plantilla(), lambda c: None)
        ventana = VentanaFalsa(respuesta)
        api._ventana = ventana  # type: ignore[assignment]
        antes = set(threading.enumerate())
        api._pedir_cierre()
        for h in set(threading.enumerate()) - antes:
            h.join(timeout=2)
        assert ("hide" in ventana.llamadas) is ocultada


def test_guardar_config_hace_copia_de_la_anterior(tmp_path: Path) -> None:
    ruta = tmp_path / "config.json"
    ruta.write_text('{"viejo": true}', encoding="utf-8")
    config.guardar_config({"nuevo": "sí"}, ruta)
    assert json.loads(ruta.read_text(encoding="utf-8")) == {"nuevo": "sí"}
    assert json.loads((tmp_path / "config.json.bak").read_text(encoding="utf-8")) == {"viejo": True}
