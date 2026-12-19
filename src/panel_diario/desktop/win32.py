"""Llamadas a la API de Windows con ctypes: monitores, anclar la píldora al
escritorio, quitar ventanas de la barra de tareas, mensajes de error e idioma.

Trampa conocida: usar siempre _user32() (copia propia de user32). Declarar tipos en
ctypes.windll.user32 rompe pywebview, que comparte ese objeto.
"""

from __future__ import annotations

import ctypes
import logging
import os
from pathlib import Path

import webview

log = logging.getLogger("panel")


def avisar_error(texto: str) -> None:
    """Ventana de error de Windows: el panel corre con pythonw, sin consola donde leer el log."""
    if os.name == "nt":
        MB_ICONERROR = 0x10
        _user32().MessageBoxW(None, texto, "Panel Diario", MB_ICONERROR)


# Idioma principal de un LANGID de Windows (sus 10 bits bajos) -> código de los textos del panel
_IDIOMAS_WINDOWS = {0x03: "ca", 0x0A: "es", 0x09: "en"}


def idioma_windows() -> str:
    """Idioma de la interfaz de Windows si el panel lo tiene ("ca", "es", "en"); si no, "".

    kernel32 con copia propia, como _user32(): no se tocan los objetos que comparte pywebview.
    """
    if os.name != "nt":
        return ""
    try:
        k = ctypes.WinDLL("kernel32")
        k.GetUserDefaultUILanguage.restype = ctypes.c_ushort
        langid = int(k.GetUserDefaultUILanguage())
    except (OSError, AttributeError):
        return ""
    return _IDIOMAS_WINDOWS.get(langid & 0x3FF, "")


def tamano_pantalla() -> tuple[int, int]:
    """Tamaño del monitor principal."""
    try:
        p = webview.screens[0]
        return int(p.width), int(p.height)
    except Exception:  # noqa: BLE001
        return 1920, 1080


def escritorio_virtual() -> tuple[int, int, int, int]:
    """(x, y, ancho, alto) del escritorio completo, con TODOS los monitores.

    Con dos pantallas, el escritorio de Windows es un único rectángulo que las incluye a las dos;
    un monitor a la izquierda del principal tiene coordenadas x negativas.
    """
    if os.name == "nt":
        try:
            u = _user32()
            # SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN
            x, y, w, h = (u.GetSystemMetrics(i) for i in (76, 77, 78, 79))
            if w > 0 and h > 0:
                return x, y, w, h
        except Exception:  # noqa: BLE001, S110  si la API falla, medida de reserva
            pass
    sw, sh = tamano_pantalla()
    return 0, 0, sw, sh


def area_del_monitor(x: int, y: int) -> tuple[int, int, int, int]:
    """(x, y, ancho, alto) útil (sin barra de tareas) del monitor que contiene el punto x, y."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class MONITORINFO(ctypes.Structure):
                """Estructura de Win32 que devuelve GetMonitorInfoW (rcWork = área sin barra de tareas)."""

                _fields_ = [
                    ("cbSize", wintypes.DWORD),
                    ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD),
                ]

            u = _user32()
            MONITOR_DEFAULTTONEAREST = 2
            monitor = u.MonitorFromPoint(wintypes.POINT(int(x), int(y)), MONITOR_DEFAULTTONEAREST)
            info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
            if monitor and u.GetMonitorInfoW(monitor, ctypes.byref(info)):
                r = info.rcWork
                return r.left, r.top, r.right - r.left, r.bottom - r.top
        except Exception:  # noqa: BLE001, S110  si la API falla, medida de reserva
            pass
    sw, sh = tamano_pantalla()
    return 0, 0, sw, sh - 40


def area_del_monitor_secundario() -> tuple[int, int, int, int] | None:
    """(x, y, ancho, alto) útil del primer monitor que no es el principal, o None si solo hay uno
    (o si la API falla). Con un portátil y una pantalla externa, es la que no tiene la barra principal."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class MONITORINFO(ctypes.Structure):
            """Estructura de Win32 que devuelve GetMonitorInfoW (rcWork = área sin barra de tareas)."""

            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        u = _user32()
        encontrados: list[tuple[int, int, int, int]] = []
        MONITORINFOF_PRIMARY = 1
        callback_t = ctypes.WINFUNCTYPE(
            wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
        )

        def por_monitor(monitor: int, _dc: int, _rect: object, _datos: int) -> bool:
            info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
            if u.GetMonitorInfoW(monitor, ctypes.byref(info)) and not info.dwFlags & MONITORINFOF_PRIMARY:
                r = info.rcWork
                encontrados.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
            return True

        u.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, callback_t, wintypes.LPARAM]
        u.EnumDisplayMonitors.restype = wintypes.BOOL
        u.EnumDisplayMonitors(None, None, callback_t(por_monitor), 0)
        return encontrados[0] if encontrados else None
    except Exception:  # noqa: BLE001, S110  si la API falla, el monitor de siempre
        return None


_U32 = None


def _user32() -> ctypes.WinDLL:
    """Copia PROPIA de la librería user32 de Windows.

    Importante: no usar ctypes.windll.user32 para declarar tipos, porque es un objeto
    compartido con pywebview; cambiarle los tipos rompió su función de mover ventanas (v1.5).
    """
    global _U32
    if _U32 is None:
        import ctypes
        from ctypes import wintypes

        u = ctypes.WinDLL("user32", use_last_error=True)
        u.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowW.restype = wintypes.HWND
        u.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowExW.restype = wintypes.HWND
        u.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
        u.SetParent.restype = wintypes.HWND
        u.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        u.SetWindowPos.restype = wintypes.BOOL
        u.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
        u.GetSystemMetrics.argtypes = [ctypes.c_int]
        u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
        u.MonitorFromPoint.restype = wintypes.HANDLE
        u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_uint]
        u.LoadImageW.argtypes = [
            wintypes.HINSTANCE,
            wintypes.LPCWSTR,
            ctypes.c_uint,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        u.LoadImageW.restype = wintypes.HANDLE
        u.SendMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
        _U32 = u
    return _U32


def ancho_en_pixeles_reales(
    ancho_css: float, real_actual: int, alto_real: int, alto_css: int, vista_css: float | None
) -> int:
    """Pasa un ancho en píxeles de la página a píxeles reales de la ventana.

    Con `vista_css` (lo que la página ve de ancho ahora mismo) la proporción sale de la propia
    ventana y vale con escalado de Windows y con zoom de WebView2. Sin ella, la de alto real /
    alto_css, que falla con zoom: la página ve menos píxeles que la ventana y el texto se cortaba.
    """
    escala = real_actual / vista_css if vista_css else alto_real / alto_css
    return max(1, round(ancho_css * escala))


def x_con_borde_derecho(derecha: int, ancho: int, monitor_x: int, monitor_ancho: int, margen: int = 0) -> int:
    """x de la ventana para que su borde derecho siga en `derecha` sin salirse del monitor.

    La ficha se crea con el ancho inicial en la posición guardada (la del ancho anterior), así que
    al principio su borde derecho puede quedar fuera de la pantalla: se pega al margen del monitor.
    """
    derecha = min(derecha, monitor_x + monitor_ancho - margen)
    return max(derecha - ancho, monitor_x + margen)


def cambiar_ancho(
    hwnd: int, ancho_css: int, alto_css: int, padre: int | None = None, vista_css: float | None = None
) -> int | None:
    """Cambia el ancho de la ventana manteniendo fijo su borde derecho; devuelve su nueva x en pantalla.

    El ancho llega en píxeles de la página y se pasa a reales (ancho_en_pixeles_reales).
    `padre` = escritorio si la ventana está anclada a él (hija).
    """
    if os.name != "nt" or not hwnd:
        return None
    from ctypes import wintypes

    user32 = _user32()
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    alto = r.bottom - r.top
    nuevo = ancho_en_pixeles_reales(ancho_css, r.right - r.left, alto, alto_css, vista_css)
    mx, _, mw, _ = area_del_monitor((r.left + r.right) // 2, (r.top + r.bottom) // 2)
    x = x_con_borde_derecho(r.right, nuevo, mx, mw, MARGEN_FICHA)
    # Una ventana hija se coloca en coordenadas de su padre, no de pantalla
    punto = wintypes.POINT(x, r.top)
    if padre:
        user32.ScreenToClient(padre, ctypes.byref(punto))
    SWP_NOZORDER, SWP_NOACTIVATE = 0x4, 0x10
    if not user32.SetWindowPos(hwnd, None, punto.x, punto.y, nuevo, alto, SWP_NOZORDER | SWP_NOACTIVATE):
        raise OSError(f"SetWindowPos falló (error {ctypes.get_last_error()})")
    return x


def tamano_ventana(hwnd: int | None) -> tuple[int, int] | None:
    """(ancho, alto) reales de la ventana en píxeles de pantalla, o None si no se sabe.

    Con zoom en WebView2 no coinciden con los px de la página (ver docs/trampas.md).
    """
    if os.name != "nt" or not hwnd:
        return None
    from ctypes import wintypes

    r = wintypes.RECT()
    if not _user32().GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return r.right - r.left, r.bottom - r.top


# Píldora: el mismo margen en los cuatro lados del área de trabajo (sin barra de tareas) y, al
# soltarla a menos de IMAN_FICHA px de ese margen, se coloca justo en él (esquinas iguales).
MARGEN_FICHA = 16
IMAN_FICHA = 40


def colocar_en_area(
    x: int, y: int, ancho: int, alto: int, area: tuple[int, int, int, int], margen: int = MARGEN_FICHA, iman: int = 0
) -> list[int]:
    """Posición dentro de `area` (x, y, ancho, alto) dejando `margen`; con `iman`, pegada al margen si está cerca."""
    ax, ay, aw, ah = area
    izq, arr = ax + margen, ay + margen
    der, aba = max(ax + aw - margen - ancho, izq), max(ay + ah - margen - alto, arr)
    x, y = min(max(x, izq), der), min(max(y, arr), aba)
    if iman:
        x = izq if x - izq < iman else der if der - x < iman else x
        y = arr if y - arr < iman else aba if aba - y < iman else y
    return [x, y]


def posicion_de_ficha(x: int, y: int, ancho: int, alto: int, iman: bool = False) -> list[int]:
    """Posición de la píldora limitada al área de trabajo del monitor donde queda su centro.

    Con el escritorio entero (todos los monitores) quedaba pegada a los bordes y podía meterse
    debajo de la barra de tareas. `iman` al soltarla, no mientras se arrastra.
    """
    area = area_del_monitor(x + ancho // 2, y + alto // 2)
    return colocar_en_area(x, y, ancho, alto, area, iman=IMAN_FICHA if iman else 0)


def dentro_de_pantalla(x: int, y: int, ancho: int, alto: int) -> list[int]:
    """Limita una posición para que la ventana no se salga del escritorio (todos los monitores)."""
    vx, vy, vw, vh = escritorio_virtual()
    return [min(max(x, vx), vx + max(vw - ancho, 0)), min(max(y, vy), vy + max(vh - min(alto, 120), 0))]


_YA_SIN_BARRA: set[str] = set()


def ocultar_de_barra_tareas(titulo: str, reaparecer: bool) -> None:
    """Quita la ventana de la barra de tareas y de Alt+Tab (es un widget, no una app).

    Solo se hace una vez por ventana. `reaparecer` = la ventana debe quedar visible
    (la ficha). El panel NUNCA se muestra desde aquí: eso lo decide la app.
    """
    if os.name != "nt" or titulo in _YA_SIN_BARRA:
        return
    _YA_SIN_BARRA.add(titulo)
    try:
        user32 = _user32()
        hwnd = user32.FindWindowW(None, titulo)
        if not hwnd:
            return
        GWL_EXSTYLE, WS_EX_TOOLWINDOW, WS_EX_APPWINDOW = -20, 0x80, 0x40000
        estilo = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (estilo | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)
        if reaparecer and user32.IsWindowVisible(hwnd):
            user32.ShowWindow(hwnd, 0)  # SW_HIDE
            user32.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE (para que Windows aplique el cambio)
    except Exception as ex:  # noqa: BLE001
        log.info("No se pudo ocultar %s de la barra de tareas: %s", titulo, ex)


def _ventana_de_iconos_del_escritorio() -> int | None:
    """Devuelve la ventana de Windows que contiene los iconos del escritorio.

    Los iconos viven en una ventana "SHELLDLL_DefView" cuyo padre es "Progman" o un
    "WorkerW" (depende de la versión de Windows). Si la ficha se hace hija de ese padre,
    se comporta como un icono más: queda por debajo de todas las ventanas y sigue
    visible con Win+D ("mostrar escritorio").
    """
    import ctypes
    from ctypes import wintypes

    user32 = _user32()
    encontrada = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def buscar(hwnd: int, _: int) -> bool:
        if user32.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None):
            encontrada.append(hwnd)
            return False  # parar la búsqueda
        return True

    user32.EnumWindows(WNDENUMPROC(buscar), 0)
    return encontrada[0] if encontrada else user32.FindWindowW("Progman", None)


def mover_hija(hwnd: int, padre: int, pos: list[int]) -> None:
    """Coloca una ventana hija del escritorio en `pos` (coordenadas de pantalla)."""
    import ctypes
    from ctypes import wintypes

    user32 = _user32()
    # Las coordenadas de una ventana hija son relativas a su padre: convertimos desde pantalla
    punto = wintypes.POINT(pos[0], pos[1])
    user32.ScreenToClient(padre, ctypes.byref(punto))
    SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 0x1, 0x4, 0x10
    if not user32.SetWindowPos(hwnd, None, punto.x, punto.y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE):
        raise OSError(f"SetWindowPos falló (error {ctypes.get_last_error()})")


def anclar_al_escritorio(hwnd: int, pos: list[int]) -> tuple[int, int] | None:
    """Convierte la ficha en parte del escritorio (a la altura de los iconos).
    Devuelve (hwnd ficha, hwnd escritorio) o None si no se ha podido."""
    if os.name != "nt":
        return None
    try:
        user32 = _user32()
        padre = _ventana_de_iconos_del_escritorio()
        if not hwnd or not padre:
            log.warning("Escritorio: no se encontró la ficha (%s) o el escritorio (%s)", hwnd, padre)
            return None
        user32.SetParent(hwnd, padre)
        mover_hija(hwnd, padre, pos)
        SWP_NOMOVE, SWP_NOSIZE, SWP_NOACTIVATE, SWP_SHOWWINDOW = 0x2, 0x1, 0x10, 0x40
        # HWND_TOP (0): por encima de los iconos dentro del escritorio, no por encima de las ventanas
        user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)
        log.info("Ficha anclada al escritorio (padre %s)", padre)
        return (hwnd, padre)
    except Exception as ex:  # noqa: BLE001
        log.warning("No se pudo anclar la ficha al escritorio: %s", ex)
        return None


def desanclar_del_escritorio(hwnd: int, pos: list[int]) -> bool:
    """Lo contrario de anclar_al_escritorio: la ficha vuelve a ser una ventana normal en `pos`
    (coordenadas de pantalla). Al cambiar el modo de la ficha en Ajustes, sin reiniciar."""
    if os.name != "nt" or not hwnd:
        return False
    try:
        user32 = _user32()
        user32.SetParent(hwnd, None)
        SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 0x1, 0x4, 0x10
        user32.SetWindowPos(hwnd, None, pos[0], pos[1], 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
        log.info("Ficha desanclada del escritorio")
        return True
    except Exception as ex:  # noqa: BLE001
        log.warning("No se pudo desanclar la ficha del escritorio: %s", ex)
        return False


def poner_icono(hwnd: int | None, ico: Path) -> None:
    """Pone el logo en la barra de título y la barra de tareas (pywebview no lo permite en Windows)."""
    if not hwnd or not ico.exists():
        return
    u = _user32()
    for tipo, lado in ((1, 32), (0, 16)):  # ICON_BIG (barra de tareas, Alt+Tab) e ICON_SMALL (título)
        hicon = u.LoadImageW(None, str(ico), 1, lado, lado, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
        if hicon:
            u.SendMessageW(hwnd, 0x80, tipo, hicon)  # WM_SETICON


def buscar_ventana(titulo: str) -> int | None:
    """hwnd de la ventana de primer nivel con ese título (None si no existe o no es Windows)."""
    if os.name != "nt":
        return None
    return _user32().FindWindowW(None, titulo) or None


def ya_en_marcha() -> bool:
    """Evita dos copias si se arranca el panel otra vez estando ya abierto."""
    if os.name != "nt":
        return False
    import ctypes

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW(None, False, "PanelDiario_unica_instancia")
    return kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS
