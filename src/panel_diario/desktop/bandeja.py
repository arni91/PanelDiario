"""Icono junto al reloj (bandeja del sistema): muestra la temperatura y tiene el menú del panel."""

from __future__ import annotations

import os
import threading
from collections.abc import Callable
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from panel_diario import i18n
from panel_diario.config import CONFIG
from panel_diario.sources import tiempo
from panel_diario.state import Estado


def _fuente(tam: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for nombre in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default(size=tam)


def icono_temperatura(temp: int | None) -> Image.Image:
    """Icono de 64x64 con la temperatura (o «--» si aún no hay datos)."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 63, 63), radius=14, fill=(28, 74, 110, 255))
    texto = "--" if temp is None else f"{temp}°"
    tam = 34 if len(texto) <= 3 else 28
    f = _fuente(tam)
    caja = d.textbbox((0, 0), texto, font=f)
    w, h = caja[2] - caja[0], caja[3] - caja[1]
    d.text(((64 - w) / 2 - caja[0], (64 - h) / 2 - caja[1]), texto, font=f, fill="white")
    return img


def refrescar_icono(estado: Estado, icono_ref: dict) -> None:
    """Pone en el icono y en su texto emergente la temperatura y el tiempo actuales."""
    icono = icono_ref.get("icono")
    if not icono:
        return
    t = estado.datos["secciones"].get("tiempo")
    if t:
        icono.icon = icono_temperatura(t.get("temp"))
        icono.title = f"{t['lugar']}: {t['temp']}° · {tiempo.texto(t.get('codigo'))}"
    else:
        icono.icon = icono_temperatura(None)


def iniciar_bandeja(
    estado: Estado,
    icono_ref: dict,
    abrir_panel: Callable[[], Any],
    actualizar_ahora: Callable[[], Any],
    abrir_asistente: Callable[[], Any],
) -> None:
    """Crea el icono y su menú. Recibe las acciones como funciones para no depender de app.py.

    El icono se crea y se ejecuta en su propio hilo: en Windows, la ventana de
    mensajes del icono pertenece al hilo que la crea y debe seguir vivo."""
    import pystray

    def menu() -> Any:
        """El menú en el idioma actual: se rehace al cambiarlo (rehacer_menu)."""
        return pystray.Menu(
            pystray.MenuItem(i18n.t("bandeja.abrir"), lambda: abrir_panel(), default=True),
            pystray.MenuItem(i18n.t("bandeja.actualizar"), lambda: actualizar_ahora()),
            pystray.MenuItem(i18n.t("bandeja.configurar"), lambda: abrir_asistente()),
            pystray.MenuItem(i18n.t("bandeja.config_json"), lambda: os.startfile(CONFIG)),
            pystray.MenuItem(i18n.t("bandeja.salir"), lambda icono: salir(icono)),
        )

    icono_ref["menu"] = menu

    def hilo() -> None:
        """Crea el menú y el icono y se queda atendiendo sus clics (bloquea este hilo)."""
        icono = pystray.Icon("PanelDiario", icono_temperatura(None), "Panel Diario", menu())
        icono_ref["icono"] = icono
        refrescar_icono(estado, icono_ref)
        icono.run()

    threading.Thread(target=hilo, daemon=True).start()


def rehacer_menu(estado: Estado, icono_ref: dict) -> None:
    """Tras cambiar de idioma: el menú y el texto emergente del icono, en el nuevo (RF-15)."""
    icono, menu = icono_ref.get("icono"), icono_ref.get("menu")
    if icono and menu:
        icono.menu = menu()
        icono.update_menu()
    refrescar_icono(estado, icono_ref)


def salir(icono: Any) -> None:
    try:
        icono.stop()
    finally:
        os._exit(0)
