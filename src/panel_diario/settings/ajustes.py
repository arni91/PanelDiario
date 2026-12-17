"""Puente de la ventana de Ajustes (ui/settings/ajustes.html) con Python.

Una sola ventana con dos modos: «ajustes» (menú lateral por grupos) y «guiat» (las mismas
pantallas paso a paso, la primera vez o con --asistente). Se oculta al cerrarla y se reabre,
nunca hay dos. Los textos viajan como claves de ui/i18n: la ventana los traduce.
"""

from __future__ import annotations

import copy
import json
import logging
import os
import threading
import webbrowser
from collections.abc import Callable
from typing import Any

import webview

from panel_diario import config, i18n
from panel_diario.catalog import outlets
from panel_diario.settings import checks, esquema, news, sports
from panel_diario.settings.checks import Invalido

log = logging.getLogger("panel")


def _responder(fn: Callable[[], Any], registrar_error: bool = True) -> dict:
    """{"ok": True, "datos": ...} o {"ok": False, "error": {"clave", "vars"}}: nunca lanza."""
    try:
        return {"ok": True, "datos": fn()}
    except Invalido as ex:  # lo que ha escrito el usuario no sirve: se le explica
        return {"ok": False, "error": ex.como_dict()}
    except Exception as ex:  # noqa: BLE001  (red caída, API que no responde...: se avisa en la ventana)
        # Sin str(ex) cuando la petición lleva un secreto en la URL (la agenda): solo el tipo
        motivo = str(ex)[:160] if registrar_error else type(ex).__name__
        log.warning("Ajustes: %s", motivo)
        return {"ok": False, "error": {"clave": "ajustes.error.red", "vars": {"motivo": motivo}}}


class ApiAjustes:
    """Métodos que llama el JavaScript de la ventana de Ajustes."""

    def __init__(self, cfg: dict, al_guardar: Callable[[dict], None], modo: str = "ajustes") -> None:
        self._cfg = cfg  # el mismo dict que usa el panel (en demo, la plantilla pública)
        self._al_guardar = al_guardar  # app.py guarda config.json y aplica los cambios sin reiniciar
        self._modo = modo
        self._grupo: str | None = None
        self._ventana: webview.Window | None = None  # privada: pywebview publica en JS los atributos públicos

    # --- Abrir y cerrar (una sola ventana) ---

    def _mostrar(self, modo: str = "ajustes", grupo: str | None = None) -> None:
        """Abre la ventana (o la trae al frente) en ese modo y grupo; si ya estaba abierta con
        cambios sin guardar, los conserva y solo cambia de grupo."""
        self._modo, self._grupo = modo, grupo
        if not self._ventana:
            return
        self._ventana.evaluate_js(f"window.abrir && window.abrir({json.dumps(modo)}, {json.dumps(grupo)})")
        self._ventana.show()
        self._ventana.restore()

    def _pedir_cierre(self) -> None:
        """La X de la ventana: la página decide (pregunta si hay cambios sin guardar). Si la
        página no responde, se oculta igualmente. En otro hilo: evaluate_js no puede esperar al de
        la interfaz desde su propio evento."""

        def tarea() -> None:
            ventana = self._ventana
            if not ventana:
                return
            try:
                atendido = ventana.evaluate_js("window.pedirCierre ? window.pedirCierre() : false")
            except Exception:  # noqa: BLE001  (página sin cargar)
                atendido = False
            if not atendido:
                ventana.hide()

        threading.Thread(target=tarea, daemon=True).start()

    def cerrar(self) -> bool:
        if self._ventana:
            self._ventana.hide()
        return True

    # --- Datos de la ventana ---

    def inicio(self) -> dict:
        """La config actual (la de partida para ver si hay cambios), el esquema y las opciones."""
        cfg = copy.deepcopy(self._cfg)
        cfg.setdefault("idioma", i18n.idioma())  # sin «idioma» (la primera vez): el que se está usando
        # Sin tema, acento o densidad (config de 6.1, sin migración): los de por defecto, no «-» en Ajustes
        for clave, admitidos in config.APARIENCIA.items():
            cfg.setdefault(clave, admitidos[0])
        return {
            "modo": self._modo,
            "grupo": self._grupo,
            "idioma": i18n.idioma(),
            "cfg": cfg,
            "esquema": esquema.esquema(),
            "ciudades": checks.CIUDADES,
            "calendarios": checks.CALENDARIOS,
            "mercados": checks.catalogo_mercados_ajustes(),
            "esports": sports.options(),
            "grupos_medios": news.outlet_groups(),
            "pestanas_catalogo": list(outlets.SECTIONS),
            "noticias_actuales": news.current_choices(cfg),
        }

    def textos(self, idioma: str | None = None) -> dict:
        """Los textos de la interfaz en ese idioma (al cambiarlo en la ventana, antes de guardar)."""
        elegido = idioma if idioma in i18n.IDIOMAS else i18n.idioma()
        return {"idioma": elegido, "textos": i18n.textos(elegido)}

    # --- Búsquedas y comprobaciones (botones de los widgets) ---

    def buscar_lugar(self, texto: str, idioma: str = "ca") -> dict:
        return _responder(lambda: checks.buscar_lugar(texto, idioma))

    def lugar(self, lugar: dict, avisos_actuales: dict | None = None) -> dict:
        return _responder(lambda: checks.cambios_de_lugar(lugar, avisos_actuales))

    def equipos(self, esport: str) -> dict:
        return _responder(lambda: sports.teams(esport))

    def buscar_equipo(self, texto: str) -> dict:
        return _responder(lambda: sports.search_teams(texto))

    def buscar_valor(self, texto: str, lista: str) -> dict:
        return _responder(lambda: checks.buscar_valor(texto, lista))

    def valores_sin_datos(self, simbolos: list[str]) -> dict:
        return _responder(lambda: checks.valores_sin_datos(simbolos))

    def verificar_rss(self, url: str) -> dict:
        return _responder(lambda: checks.verificar_rss(url))

    def verificar_ical(self, url: str) -> dict:
        return _responder(lambda: checks.verificar_ical(url), registrar_error=False)

    def noticias(self, medios: dict, pestanas: dict) -> dict:
        """Pestañas, fuentes y límites de noticias a partir de los medios y pestañas elegidos."""
        return _responder(lambda: news.build(medios, pestanas))

    # --- Guardar ---

    def guardar(self, nueva: dict) -> dict:
        """Valida la config entera; con errores no escribe nada y devuelve {"errores": {ruta: ...}}."""
        limpia, errores = esquema.preparar(nueva)
        if errores:
            return {"ok": False, "errores": errores}

        def tarea() -> dict:
            self._al_guardar(limpia)
            self._modo = "ajustes"  # tras el modo guiado, la siguiente vez se abre como Ajustes
            return limpia

        return _responder(tarea)

    # --- Enlaces ---

    def abrir(self, url: str) -> bool:
        """Abre un enlace en el navegador, no dentro de la ventana."""
        if url.startswith("https://"):
            webbrowser.open(url)
        return True

    def abrir_config(self) -> bool:
        """Abre config.json con su programa (Ajustes › Avanzado)."""
        if config.CONFIG.exists():
            os.startfile(config.CONFIG)  # noqa: S606  abre el config.json propio
        return True
