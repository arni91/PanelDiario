"""
Panel Diario - arranque y ventanas.

Crea las tres ventanas de pywebview (la píldora del escritorio, el panel desplegado y Ajustes),
el puente con su JavaScript (Api, ApiFicha; ApiAjustes está en settings/ajustes.py),
el icono de la bandeja y el bucle que actualiza los datos cada N minutos.

Uso (desde la raíz del proyecto, con el entorno de uv):
    uv run pythonw -m panel_diario          (normal, sin consola)
    uv run python -m panel_diario --demo    (datos de prueba, sin internet)
    uv run python -m panel_diario --consola (muestra el log en consola)
    uv run python -m panel_diario --asistente (abre Ajustes en modo guiado al arrancar)
"""

from __future__ import annotations

import json
import logging
import sys
import threading
import time
import webbrowser
from collections.abc import Callable
from logging.handlers import RotatingFileHandler
from typing import Any

import webview

from panel_diario import VERSION, comprobacion, i18n
from panel_diario import demo as demo_datos
from panel_diario.config import (
    CONFIG,
    DATOS_DIR,
    EJEMPLO,
    PAQUETE,
    POSICION,
    ConfigError,
    apariencia,
    aplicar_zona_horaria,
    borrar_ficheros_obsoletos,
    cargar_config,
    es_de_version_futura,
    guardar_config,
)
from panel_diario.desktop.bandeja import iniciar_bandeja, refrescar_icono, rehacer_menu
from panel_diario.desktop.win32 import (
    anclar_al_escritorio,
    area_del_monitor,
    area_del_monitor_secundario,
    avisar_error,
    buscar_ventana,
    cambiar_ancho,
    colocar_en_area,
    dentro_de_pantalla,
    desanclar_del_escritorio,
    escritorio_virtual,
    mover_hija,
    ocultar_de_barra_tareas,
    poner_icono,
    posicion_de_ficha,
    tamano_pantalla,
    tamano_ventana,
    ya_en_marcha,
)
from panel_diario.sections import registry
from panel_diario.settings import esquema as esquema_ajustes
from panel_diario.settings.ajustes import ApiAjustes
from panel_diario.sources import comun, tiempo
from panel_diario.state import Estado, actualizar, vencidas

ANCHO = 440  # ancho del panel desplegado
ANCHO_FICHA = 176  # ancho inicial de la ficha; luego se ajusta a lo que lleva dentro (ajustar_ancho)
# Límites del ajuste: por si la página midiera mal (aún sin pintar o con un texto inesperado)
ANCHO_FICHA_MIN = 60
ANCHO_FICHA_MAX = 260
ALTO_FICHA = 34
TITULO_PANEL = "Panel Diario"
TITULO_FICHA = "Panel Diario - ficha"

log = logging.getLogger("panel")


def configurar_log(consola: bool) -> None:
    """Log en %APPDATA%\\PanelDiario\\panel.log (rota a los 500 KB) y, si se pide, también en consola."""
    log.setLevel(logging.INFO)
    fh = RotatingFileHandler(DATOS_DIR / "panel.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(fh)
    if consola:
        log.addHandler(logging.StreamHandler(sys.stdout))


# ---------------------------------------------------------------------------
# Puente con el JavaScript del panel (ui/panel/index.html)
# ---------------------------------------------------------------------------


class Api:
    """Puente con el JavaScript del panel desplegado (ui/panel/index.html): datos, abrir enlaces, mostrar y ocultar."""

    def __init__(self, estado: Estado, cfg: dict, icono_ref: dict, demo: bool = False) -> None:
        """La ventana y la píldora se asignan después, en main(), cuando ya existen."""
        self._estado = estado
        self._demo = demo  # en la demo no se sale a la red ni se toca la caché de verdad
        self._cfg = cfg
        self._icono_ref = icono_ref
        self._ventana: webview.Window | None = None
        self._ficha: ApiFicha | None = None  # para colocar el panel junto a ella
        self._abrir_ajustes: Callable[[str | None], None] | None = None  # lo asigna main()
        self._alto = 860
        self._pos = [0, 0]  # posición actual del panel (la llevamos nosotros)
        self._visible = False
        self._oculto_en = 0.0
        self._lock = threading.Lock()

    # --- llamadas desde JS ---
    def obtener(self) -> dict:
        d = self._estado.instantanea()
        d["pestanas"] = self._cfg.get("pestanas", [])  # nombre y orden de las pestañas de noticias
        d["idioma"] = i18n.idioma()  # si cambia, el panel pide los textos nuevos (textos())
        d["config_futura"] = es_de_version_futura(self._cfg)
        d["apariencia"] = apariencia(self._cfg)  # tema, acento y densidad
        d["hoy"] = comun.ahora_local().date().isoformat()  # las fechas de las secciones son ISO locales
        # Secciones visibles en su orden, y si tienen pintor propio (ui/panel/sections/<id>.js)
        d["secciones_orden"] = [{"id": s.id, "pintor": s.pintor} for s in registry.visibles(self._cfg)]
        # Qué valores seguidos pinta cada lista de mercado al final de su tarjeta; en
        # la demo, con sus listas y seguidos, no con los de config.json (ni con los de Ajustes al guardar)
        cfg_caidas = {**self._cfg, **demo_datos.config_mercados(d["secciones"])} if self._demo else self._cfg
        d["caidas_reparto"] = registry.reparto_caidas(cfg_caidas)
        return d

    def textos(self) -> dict:
        """Los textos de la interfaz en el idioma elegido (ui/i18n/<idioma>.json)."""
        return {"idioma": i18n.idioma(), "textos": i18n.textos(i18n.idioma())}

    def ajustes(self, seccion: str | None = None, grupo: str | None = None) -> bool:
        """Botón ⚙ del pie, aviso «N per configurar» (con la primera sección pendiente) o enlace a
        un grupo: abre Ajustes en ese grupo o en el de la sección."""
        if self._abrir_ajustes:
            if grupo not in esquema_ajustes.GRUPOS:
                grupo = esquema_ajustes.grupo_de_seccion(seccion) if seccion else None
            self._abrir_ajustes(grupo)
        return True

    def refrescar(self) -> bool:
        if self._demo:
            self._recargar()  # los datos de la demo no se actualizan: actualizar() iría a internet
            return True

        def tarea() -> None:
            actualizar(self._estado, self._cfg)
            refrescar_icono(self._estado, self._icono_ref)
            self._recargar()  # con el panel abierto, sin plegar lo que el usuario tiene desplegado

        threading.Thread(target=tarea, daemon=True).start()
        return True

    def abrir(self, url: str) -> bool:
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            webbrowser.open(url)
            self.marcar_leido(url)
        return True

    def marcar_leido(self, url: str) -> bool:
        with self._estado.lock:
            leidos = self._estado.datos.setdefault("leidos", [])
            if url not in leidos:
                leidos.append(url)
                del leidos[:-600]
        return True

    def ocultar(self) -> bool:
        # Se oculta siempre, aunque creamos que ya estaba oculto (si no, la ✕ podría no responder)
        if self._ventana:
            if self._visible:
                self._oculto_en = time.time()
            self._visible = False
            try:
                self._ventana.hide()
                log.info("Panel oculto")
            except Exception as ex:  # noqa: BLE001
                log.warning("Error al ocultar el panel: %s", ex)
        return True

    def mover_rel(self, dx: float, dy: float) -> bool:
        """Arrastre: mueve el panel dx, dy desde donde está."""
        if not self._ventana:
            return False
        nueva = dentro_de_pantalla(self._pos[0] + int(dx), self._pos[1] + int(dy), ANCHO, self._alto)
        try:
            self._ventana.move(nueva[0], nueva[1])
            self._pos = nueva  # solo si el movimiento ha funcionado (si no, la posición se dispararía)
        except Exception as ex:  # noqa: BLE001
            log.warning("Error al mover el panel: %s", ex)
        return True

    # --- llamadas desde Python ---
    def _repintar(self) -> None:
        if self._visible and self._ventana:
            try:
                self._ventana.evaluate_js("window.alMostrar && window.alMostrar()")
            except Exception:  # noqa: BLE001, S110  si la ventana no responde, se repinta luego
                pass

    def _recargar(self) -> None:
        """Repinta con los datos actuales sin plegar nada (cambio de idioma)."""
        if self._visible and self._ventana:
            try:
                self._ventana.evaluate_js("window.cargar && window.cargar()")
            except Exception:  # noqa: BLE001, S110  si la ventana no responde, se repinta luego
                pass

    def _colocar(self) -> None:
        """Sitúa el panel al lado de la ficha (o abajo a la derecha si no hay ficha)."""
        alto = self._alto
        segundo = area_del_monitor_secundario()  # con dos pantallas, el panel se abre en la segunda
        if segundo:
            mx, my, mw, mh = segundo
            fx, fy = self._ficha.pos if self._ficha and self._ficha.pos else (0, 0)
            if self._ficha and mx <= fx < mx + mw and my <= fy < my + mh:
                # La píldora también está ahí: junto a ella, como siempre
                x = fx + self._ficha.ancho - ANCHO
                y = fy + ALTO_FICHA + 8 if fy + ALTO_FICHA / 2 < my + mh / 2 else fy - alto - 8
            else:
                x, y = mx + mw - ANCHO - 12, my + 24  # arriba a la derecha de esa pantalla
        elif self._ficha and self._ficha.pos:
            fx, fy = self._ficha.pos
            # Monitor donde está la ficha
            ancho_ficha = self._ficha.ancho
            mx, my, mw, mh = area_del_monitor(fx + ancho_ficha // 2, fy + ALTO_FICHA // 2)
            # Alineado con el borde derecho de la píldora; debajo si está arriba, encima si está abajo
            x = fx + ancho_ficha - ANCHO
            y = fy + ALTO_FICHA + 8 if fy + ALTO_FICHA / 2 < my + mh / 2 else fy - alto - 8
        else:
            mx, my, mw, mh = area_del_monitor(0, 0)
            x, y = mx + mw - ANCHO - 12, my + mh - alto - 12
        # Que no se salga de ese monitor
        x = min(max(int(x), mx), mx + max(mw - ANCHO, 0))
        y = min(max(int(y), my), my + max(mh - alto, 0))
        self._pos = [x, y]
        if not self._ventana:
            return
        try:
            self._ventana.move(x, y)
        except Exception as ex:  # noqa: BLE001
            log.warning("No se pudo colocar el panel: %s", ex)

    def mostrar(self) -> None:
        """Coloca el panel junto a la píldora, lo enseña y repinta con los datos actuales."""
        if not self._ventana:
            log.warning("mostrar(): el panel aún no existe")
            return
        self._visible = True
        self._colocar()
        try:
            self._ventana.show()
            log.info("Panel mostrado en %s", self._pos)
        except Exception as ex:  # noqa: BLE001
            log.warning("Error al mostrar el panel: %s", ex)
        self._repintar()

    def alternar(self) -> None:
        with self._lock:
            log.info("Abrir/cerrar panel (visible=%s)", self._visible)
            if self._visible:
                self.ocultar()
            elif time.time() - self._oculto_en < 0.4:
                # El mismo clic que ha quitado el foco al panel (y lo ha cerrado): no reabrir
                log.info("Recién cerrado por el mismo clic: no se reabre")
            else:
                self.mostrar()


# ---------------------------------------------------------------------------
# Puente con el JavaScript de la píldora (ui/pill/ficha.html)
# ---------------------------------------------------------------------------


class ApiFicha:
    """Puente con el JavaScript de la píldora (ui/pill/ficha.html): datos mínimos, clic y arrastre."""

    def __init__(self, estado: Estado, panel: Api, pos: list[int]) -> None:
        """`pos` es la posición inicial en pantalla (la guardada o la de por defecto)."""
        self._estado = estado
        self._panel = panel
        self._ventana: webview.Window | None = None
        self.pos = pos
        self.anclaje: tuple[int, int] | None = None  # (hwnd ficha, hwnd escritorio) si está anclada al escritorio
        self.ancho = ANCHO_FICHA  # ancho en píxeles de la página; lo ajusta la propia página
        self._hwnd: int | None = None  # se conoce al mostrarse la ventana (al_mostrar_ficha)
        self._ancho_aplicado: int | None = None
        self._vista: float | None = None  # ancho que ve la página al medir (para la escala real)
        self._guardar_tm: threading.Timer | None = None

    def mini(self) -> dict:
        """Lo poco que pinta la píldora: temperatura, icono, máx/mín, lluvia y si hay aviso."""
        t = self._estado.datos["secciones"].get("tiempo") or {}
        hoy = (t.get("dias") or [{}])[0]
        lista_avisos = self._estado.datos["secciones"].get("avisos") or []
        return {
            "temp": t.get("temp"),
            "icono": t.get("icono"),
            "texto": tiempo.texto(t.get("codigo")) if t else None,
            "codigo": t.get("codigo"),
            "es_dia": t.get("es_dia", True),
            "max": hoy.get("max"),
            "min": hoy.get("min"),
            "lluvia": t.get("lluvia_12h"),
            "lugar": t.get("lugar"),
            "aviso": lista_avisos[0]["nivel"] if lista_avisos else None,
            "idioma": i18n.idioma(),
            "apariencia": apariencia(self._panel._cfg),
        }

    def textos(self) -> dict:
        return self._panel.textos()

    def clic(self) -> bool:
        log.info("Clic en la ficha")
        try:
            self._panel.alternar()
        except Exception as ex:  # noqa: BLE001
            log.exception("Error al abrir el panel desde la ficha: %s", ex)
        return True

    def ajustar_ancho(self, ancho: float, vista: float | None = None) -> bool:
        """La página mide lo que ocupa su contenido y la ficha se ajusta a ese ancho.

        Con un ancho fijo sobraba espacio a los lados cuando el texto es corto (p. ej. sin lluvia).
        El borde derecho se queda donde estaba, que es donde se alinea el panel. `vista` es el ancho
        que ve la página: con zoom no coincide con los píxeles de la ventana (cortaba el «0%»).
        """
        self.ancho = min(max(round(ancho), ANCHO_FICHA_MIN), ANCHO_FICHA_MAX)
        self._vista = vista
        log.info("Ficha: el contenido pide %s px de página; la página ve %s px", self.ancho, vista)
        return self.aplicar_ancho()

    def aplicar_ancho(self) -> bool:
        """Lleva `ancho` a la ventana (si ya existe y ha cambiado)."""
        if not self._hwnd or self._ancho_aplicado == self.ancho:
            return True
        try:
            padre = self.anclaje[1] if self.anclaje else None
            x = cambiar_ancho(self._hwnd, self.ancho, ALTO_FICHA, padre, self._vista)
        except Exception as ex:  # noqa: BLE001
            log.warning("No se pudo ajustar el ancho de la ficha: %s", ex)
            return False
        if x is not None:
            self.pos = [x, self.pos[1]]
        self._ancho_aplicado = self.ancho
        return True

    def mover_rel(self, dx: float, dy: float) -> bool:
        """Arrastre: mueve la ficha dx, dy desde donde está y guarda la posición."""
        return self._mover_a(self.pos[0] + int(dx), self.pos[1] + int(dy), iman=False)

    def soltar(self) -> bool:
        """Fin del arrastre: si ha quedado cerca de un borde, el imán la pone justo al margen."""
        return self._mover_a(self.pos[0], self.pos[1], iman=True)

    def _mover_a(self, x: int, y: int, iman: bool) -> bool:
        """Mueve la ficha a x, y dentro del área de trabajo de su monitor (con margen) y guarda la posición."""
        # El límite va con el tamaño real: con zoom, la ventana es más ancha que `ancho` (px de página)
        ancho, alto = tamano_ventana(self._hwnd) or (self.ancho, ALTO_FICHA)
        nueva = posicion_de_ficha(x, y, ancho, alto, iman)
        if nueva == self.pos:
            return True
        try:
            if self.anclaje:  # hija del escritorio: la movemos con Win32 directamente
                mover_hija(self.anclaje[0], self.anclaje[1], nueva)
            elif self._ventana:
                self._ventana.move(nueva[0], nueva[1])
            self.pos = nueva  # solo si el movimiento ha funcionado
        except Exception as ex:  # noqa: BLE001
            log.warning("Error al mover la ficha: %s", ex)
            return False
        if self._guardar_tm:
            self._guardar_tm.cancel()
        self._guardar_tm = threading.Timer(1.0, self._guardar_pos)
        self._guardar_tm.daemon = True
        self._guardar_tm.start()
        return True

    def _guardar_pos(self) -> None:
        try:
            POSICION.write_text(json.dumps({"x": self.pos[0], "y": self.pos[1]}), encoding="utf-8")
        except Exception as ex:  # noqa: BLE001
            log.info("No se pudo guardar la posición de la ficha: %s", ex)


def posicion_inicial_ficha() -> list[int]:
    """Posición guardada de la píldora si sigue dentro de algún monitor; si no, arriba a la derecha."""
    vx, vy, vw, vh = escritorio_virtual()
    try:
        p = json.loads(POSICION.read_text(encoding="utf-8"))
        x, y = int(p["x"]), int(p["y"])
        # Vale en cualquier monitor; si ya no existe (p. ej. desconectas una pantalla), vuelve al principal.
        # Una guardada antes de 6.2.2 puede estar pegada al borde: se le da el margen.
        if vx <= x <= vx + vw - 40 and vy <= y <= vy + vh - 20:
            return posicion_de_ficha(x, y, ANCHO_FICHA, ALTO_FICHA)
    except Exception:  # noqa: BLE001, S110  sin posición válida, la de defecto
        pass
    # Arriba a la derecha del monitor principal, con el mismo margen que al arrastrarla
    mx, my, mw, mh = area_del_monitor(0, 0)
    return colocar_en_area(mx + mw, my, ANCHO_FICHA, ALTO_FICHA, (mx, my, mw, mh))


# ---------------------------------------------------------------------------
# Bucle de actualización y arranque
# ---------------------------------------------------------------------------


def paso_actualizacion(estado: Estado, cfg: dict) -> bool:
    """Pide las secciones cuyo intervalo ha vencido; True si ha pedido alguna."""
    toca = vencidas(estado, cfg, comun.ahora_local())
    if toca:
        actualizar(estado, cfg, ids=toca)
    return bool(toca)


def argumento(nombre: str) -> str | None:
    """El valor que sigue a `nombre` en la línea de órdenes ("--idioma es"), o None."""
    try:
        return sys.argv[sys.argv.index(nombre) + 1]
    except (ValueError, IndexError):
        return None


def bucle_actualizacion(estado: Estado, cfg: dict, api: Api, icono_ref: dict, ficha: ApiFicha | None) -> None:
    # Despierta cada minuto: cada sección tiene su intervalo (el general o el suyo). Lee cfg en cada
    # vuelta, así un cambio de intervalo en Ajustes vale sin reiniciar.
    primera = True  # al arrancar se repinta todo aunque no venza nada: icono y ficha, desde la caché
    while True:
        if paso_actualizacion(estado, cfg) or primera:
            primera = False
            refrescar_icono(estado, icono_ref)
            api._recargar()
            refrescar_ficha(ficha)
            estado.guardar()
        time.sleep(60)


def refrescar_ficha(ficha: ApiFicha | None) -> None:
    if ficha and ficha._ventana:
        try:
            ficha._ventana.evaluate_js("window.pintar && window.pintar()")
        except Exception:  # noqa: BLE001, S110  la ficha se repinta en la vuelta siguiente
            pass


def registrar_atajo(cfg: dict, api: Api, anterior: Any = None) -> Any:
    """Registra el atajo de config.json; si había otro (`anterior`, lo que devolvió la vez
    anterior), antes lo quita: así un cambio en Ajustes vale sin reiniciar. Devuelve el nuevo."""
    try:
        import keyboard
    except ImportError:
        return None
    if anterior is not None:
        try:
            keyboard.remove_hotkey(anterior)
        except (KeyError, ValueError):
            pass
    atajo = cfg.get("atajo_teclado")
    if not atajo:
        return None
    try:
        registrado = keyboard.add_hotkey(atajo, api.alternar)
        log.info("Atajo %s registrado", atajo)
        return registrado
    except Exception as ex:  # noqa: BLE001
        log.warning("No se pudo registrar el atajo %s: %s", atajo, ex)
        return None


def hwnd_de(ventana: webview.Window) -> int | None:
    """Identificador de Windows de una ventana de pywebview (su formulario WinForms).

    Mejor que buscarla por título: con dos copias abiertas (p. ej. --demo y la normal), el título
    no distingue cuál es cuál.
    """
    nativa = getattr(ventana, "native", None)  # el formulario de WinForms (None hasta que se crea)
    try:
        return int(nativa.Handle.ToInt64()) if nativa is not None else None
    except Exception:  # noqa: BLE001  (otro motor de pywebview: sin Handle)
        return None


def aplicar_ficha(ficha: ApiFicha | None, antes: dict, ahora: dict) -> None:
    """Cambios de la ficha hechos en Ajustes, sin reiniciar: mostrarla u ocultarla y pasarla del
    escritorio (detrás de las ventanas) a «siempre encima» o al revés."""
    if not ficha or not ficha._ventana:
        return
    activa, modo = bool(ahora.get("activa", True)), ahora.get("modo", "escritorio")
    ventana = ficha._ventana
    try:
        if not activa:
            ventana.hide()
            ficha._panel._ficha = None
            return
        if modo != antes.get("modo", "escritorio") and ficha._hwnd:
            if modo == "encima" and ficha.anclaje:
                desanclar_del_escritorio(ficha._hwnd, ficha.pos)
                ficha.anclaje = None
                ventana.on_top = True
            elif modo == "escritorio":
                ventana.on_top = False
                ficha.anclaje = anclar_al_escritorio(ficha._hwnd, ficha.pos)
        ficha._panel._ficha = ficha
        if not antes.get("activa", True):
            ventana.show()  # al mostrarse por primera vez se ancla según el modo (al_mostrar_ficha)
    except Exception as ex:  # noqa: BLE001  (Win32 o pywebview: la ficha se queda como estaba)
        log.warning("No se pudo aplicar el cambio de la ficha: %s", ex)


def main() -> None:
    """Arranca el panel: config, estado, las tres ventanas, la bandeja, el atajo y el bucle de actualización."""
    demo = "--demo" in sys.argv
    configurar_log("--consola" in sys.argv or demo)
    log.info("Arrancando Panel Diario %s (pywebview %s)", VERSION, getattr(webview, "__version__", "?"))
    if not demo and ya_en_marcha():
        log.info("El panel ya está en marcha; se cierra esta segunda copia.")
        return
    # La primera vez (sin config.json) se arranca con la plantilla y se abre Ajustes en modo guiado
    primera_vez = not CONFIG.exists()
    try:
        cfg = cargar_config(EJEMPLO, escribir_migracion=False) if primera_vez else cargar_config(CONFIG)
        aplicar_zona_horaria(cfg)
    except ConfigError as ex:
        log.error("%s", ex)
        avisar_error(str(ex))
        return
    # Idioma: el de config.json; la primera vez (sin «idioma»), el de Windows o inglés.
    # --idioma xx lo cambia solo en esta sesión (capturas de la demo en cada idioma).
    i18n.cambiar(argumento("--idioma") or i18n.idioma_de(cfg))
    log.info("Idioma: %s", i18n.idioma())
    cfg_ficha = cfg.get("ficha_escritorio") or {}
    estado = Estado(con_cache=not demo)  # la demo no lee la caché real (su «sin configurar» ocultaba secciones)
    borrar_ficheros_obsoletos(DATOS_DIR)

    if demo:
        datos_demo = demo_datos.cargar(comun.ahora_local())
        # Las pestañas de la demo sustituyen a las de config.json solo en memoria: así la
        # demostración (y sus capturas) no depende de la configuración personal.
        cfg["pestanas"] = datos_demo.pop("pestanas")
        estado.datos.update(datos_demo)

    icono_ref: dict = {}
    api = Api(estado, cfg, icono_ref, demo=demo)
    sw, sh = tamano_pantalla()
    api._alto = min(860, sh - 90)

    # Panel desplegado (oculto hasta que se pulsa la ficha)
    ventana = webview.create_window(
        TITULO_PANEL,
        url=str(PAQUETE / "ui" / "panel" / "index.html") + "#app",  # #app: dentro de la aplicación (panel.js)
        js_api=api,
        width=ANCHO,
        height=api._alto,
        x=sw - ANCHO - 12,
        y=24,
        frameless=True,
        on_top=True,
        resizable=False,
        hidden=True,
        background_color="#0f1419",
        easy_drag=False,
    )
    if ventana is None:
        raise RuntimeError("pywebview no ha podido crear la ventana del panel")
    api._ventana = ventana

    def al_cerrar() -> bool:
        api.ocultar()
        return False  # nunca se cierra: se oculta (para salir, usa el menú del icono junto al reloj)

    ventana.events.closing += al_cerrar
    logo = PAQUETE / "ui" / "common" / "logo.ico"
    ventana.events.shown += lambda: poner_icono(hwnd_de(ventana), logo)

    def aplicar_idioma(nuevo: str) -> None:
        """Cambio de idioma sin reiniciar: la bandeja, ahora; el panel y la píldora piden
        sus textos nuevos al repintarse (ven que ha cambiado "idioma")."""
        if nuevo == i18n.idioma():
            return
        i18n.cambiar(nuevo)
        log.info("Idioma: %s", nuevo)
        if ventana_ajustes:
            ventana_ajustes.set_title(i18n.t("ajustes.titulo_ventana"))
        rehacer_menu(estado, icono_ref)
        api._recargar()
        refrescar_ficha(api._ficha)

    atajo_ref: dict = {}  # el atajo registrado, para cambiarlo desde Ajustes
    ficha_ref: dict = {}  # la píldora, cuando existe (para aplicar su modo desde Ajustes)

    def al_guardar(nueva: dict) -> None:
        """Ajustes ha validado la config: se guarda (con copia .bak) y se aplica sin reiniciar.
        En la demo solo se aplica en memoria: config.json no se toca."""
        if es_de_version_futura(cfg):
            log.warning("config.json es de una versión más nueva: no se sobrescribe")
            return
        aplicar_zona_horaria(nueva)  # antes de guardar: si la zona no existe, no se escribe nada
        if demo:
            log.info("Modo demo: la configuración de Ajustes se aplica sin guardarla")
        else:
            guardar_config(nueva)
        ficha_antes = dict(cfg.get("ficha_escritorio") or {})
        atajo_antes = cfg.get("atajo_teclado")
        apariencia_antes = apariencia(cfg)
        cfg.clear()
        cfg.update(nueva)  # es el mismo dict que usan el panel y el bucle: ven la config nueva
        aplicar_idioma(i18n.idioma_de(cfg))
        if cfg.get("atajo_teclado") != atajo_antes and not demo:
            atajo_ref["atajo"] = registrar_atajo(cfg, api, atajo_ref.get("atajo"))
        aplicar_ficha(ficha_ref.get("ficha"), ficha_antes, cfg.get("ficha_escritorio") or {})
        if apariencia(cfg) != apariencia_antes:  # tema, acento o densidad: repintar ya
            api._recargar()
            refrescar_ficha(api._ficha)
        api.refrescar()

    # Ajustes (oculto salvo la primera vez o con --asistente, que lo abren en modo guiado)
    guiado = primera_vez or "--asistente" in sys.argv
    # En demo parte de la plantilla pública: así sus capturas nunca enseñan datos personales
    api_ajustes = ApiAjustes(
        cargar_config(EJEMPLO, escribir_migracion=False) if demo else cfg,
        al_guardar,
        modo="guiat" if guiado else "ajustes",
    )
    ventana_ajustes = webview.create_window(
        i18n.t("ajustes.titulo_ventana"),
        url=str(PAQUETE / "ui" / "settings" / "ajustes.html"),
        js_api=api_ajustes,
        width=820,
        height=720,
        min_size=(620, 520),
        hidden=not guiado,
        background_color="#0f1419",
    )
    if ventana_ajustes is None:
        raise RuntimeError("pywebview no ha podido crear la ventana de Ajustes")
    api_ajustes._ventana = ventana_ajustes
    api._abrir_ajustes = lambda grupo: api_ajustes._mostrar("ajustes", grupo)

    def al_cerrar_ajustes() -> bool:
        api_ajustes._pedir_cierre()  # la página pregunta si hay cambios sin guardar
        return False  # se oculta, no se cierra: así se reabre la misma

    ventana_ajustes.events.closing += al_cerrar_ajustes
    ventana_ajustes.events.shown += lambda: poner_icono(hwnd_de(ventana_ajustes), logo)

    # Ficha del escritorio
    # Se crea siempre, oculta si está desactivada: así Ajustes la activa sin reiniciar
    ficha_activa = bool(cfg_ficha.get("activa", True))
    ficha: ApiFicha | None = None
    # "escritorio" = a la altura de los iconos (detrás de las ventanas); "encima" = siempre visible
    modo = cfg_ficha.get("modo", "escritorio")
    nueva_ficha = ApiFicha(estado, api, posicion_inicial_ficha())
    ficha = nueva_ficha
    ficha_ref["ficha"] = nueva_ficha
    if ficha_activa:
        api._ficha = nueva_ficha
    vf = webview.create_window(
        TITULO_FICHA,
        url=str(PAQUETE / "ui" / "pill" / "ficha.html"),
        js_api=ficha,
        width=ANCHO_FICHA,
        height=ALTO_FICHA,
        x=ficha.pos[0],
        y=ficha.pos[1],
        # Sin esto pywebview impone un mínimo de 200x100 px: era el motivo de que la ficha
        # saliera siempre grande (y ovalada al redondearla) hasta la v1.8. Con el mínimo
        # del ajuste, no el inicial: si no, Windows no deja estrecharla (ajustar_ancho).
        min_size=(ANCHO_FICHA_MIN, ALTO_FICHA),
        frameless=True,
        on_top=(modo == "encima"),
        resizable=False,
        hidden=not ficha_activa,
        background_color="#222a35",  # el de ui/pill/pill.css, para que no parpadee al cargar
        easy_drag=False,
    )
    if vf is None:
        raise RuntimeError("pywebview no ha podido crear la ventana de la ficha")
    nueva_ficha._ventana = vf
    vf.events.closing += lambda: False  # la ficha no se cierra con Alt+F4

    def al_mostrar_ficha() -> None:
        """Al aparecer la píldora: fuera de la barra de tareas y anclada al escritorio."""
        ocultar_de_barra_tareas(TITULO_FICHA, reaparecer=True)
        # Buscamos la ventana por su título AHORA: una vez anclada al escritorio deja de ser
        # una ventana "de primer nivel" y FindWindowW ya no la encuentra (fallo de la v1.7).
        hwnd = buscar_ventana(TITULO_FICHA)
        modo_ahora = (cfg.get("ficha_escritorio") or {}).get("modo", "escritorio")  # el de ahora
        if modo_ahora == "escritorio" and hwnd and not nueva_ficha.anclaje:
            nueva_ficha.anclaje = anclar_al_escritorio(hwnd, nueva_ficha.pos)
        # Si la página ya ha medido su contenido antes de que existiera la ventana, se aplica ahora
        nueva_ficha._hwnd = hwnd
        nueva_ficha.aplicar_ancho()

    vf.events.shown += al_mostrar_ficha

    def arranque() -> None:
        iniciar_bandeja(
            estado,
            icono_ref,
            abrir_panel=api.alternar,
            actualizar_ahora=api.refrescar,
            abrir_ajustes=lambda: api_ajustes._mostrar("ajustes"),
        )
        atajo_ref["atajo"] = registrar_atajo(cfg, api)
        # Comprobación del panel real (6.2.1): textos, datos y títulos en la propia página; el
        # resultado va al log y a comprobacion.json, que espera instalar.bat
        threading.Thread(
            target=comprobacion.comprobar,
            args=(ventana.evaluate_js, VERSION, None if demo else DATOS_DIR),
            daemon=True,
        ).start()
        if demo:
            api.mostrar()
        else:
            # Por si Windows lo hubiera mostrado al crearlo: el panel empieza recogido
            time.sleep(1.5)
            if not api._visible:
                api.ocultar()
            threading.Thread(target=bucle_actualizacion, args=(estado, cfg, api, icono_ref, ficha), daemon=True).start()

    webview.start(arranque, private_mode=True)
