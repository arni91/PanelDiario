"""Estado del panel: el último dato bueno de cada sección, guardado en disco (caché).

actualizar() pide las fuentes en paralelo (un pool de hilos) con un plazo total por ronda; la que
falla o no acaba a tiempo conserva su dato anterior y su error queda en estado.datos["errores"]
para avisar en el pie del panel. vencidas() dice qué secciones tocan, según el intervalo de cada una:
el bucle de app.py la consulta cada minuto.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, wait
from datetime import datetime, timedelta
from functools import partial
from typing import Any

from panel_diario import VERSION, config
from panel_diario.config import CACHE, DATOS_DIR
from panel_diario.sections import registry
from panel_diario.sections.base import GENERAL, Contexto, Seccion
from panel_diario.sources import comun

log = logging.getLogger("panel")

PLAZO_RONDA = 90.0  # segundos que puede durar una ronda de actualización entera
# Pool compartido entre rondas: sus hilos se reutilizan, y con ellos las sesiones HTTP de comun.
_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="fuente")


class Estado:
    """Guarda los últimos datos buenos de cada sección y los persiste en disco."""

    def __init__(self, con_cache: bool = True) -> None:
        """Arranca con los datos de la caché, si la hay: así el panel muestra algo antes de actualizar.
        La demo arranca sin ella (con_cache=False): no debe depender del estado personal."""
        self.lock = threading.Lock()
        self.datos: dict[str, Any] = {
            "version": VERSION,
            "secciones": {},
            "errores": {},
            "fuentes_caidas": [],
            "actualizado": None,
            "actualizado_en": {},  # id de sección -> fecha ISO de su último dato bueno
            "leidos": [],
        }
        if con_cache:
            self._cargar_cache()
        self.actualizando = False
        # id de sección -> cuándo se pidió por última vez (aunque fallara). Solo en memoria: sirve
        # para no reintentar cada minuto una fuente caída; al arrancar se vuelve a probar.
        self.intentado_en: dict[str, datetime] = {}

    def empezar(self) -> bool:
        """Marca que hay una actualización en curso; False si ya había una (no se lanza otra)."""
        with self.lock:
            if self.actualizando:
                return False
            self.actualizando = True
            return True

    def terminar(self) -> None:
        with self.lock:
            self.actualizando = False

    def _cargar_cache(self) -> None:
        """Los datos de la caché. Si los guardó otra versión, solo lo leído: una sección puede haber
        cambiado de formato y, si su fuente falla al arrancar, el panel no la sabría pintar."""
        if not CACHE.exists():
            return
        try:
            cache = json.loads(CACHE.read_text(encoding="utf-8"))
        except Exception as ex:  # noqa: BLE001
            log.warning("Caché ilegible, se ignora: %s", ex)
            return
        if cache.get("version") == VERSION:
            self.datos.update(cache)
        else:
            log.info("Caché de otra versión (%s): se descartan sus secciones", cache.get("version"))
            self.datos["leidos"] = cache.get("leidos", [])

    def guardar(self) -> None:
        with self.lock:
            CACHE.write_text(json.dumps(self.datos, ensure_ascii=False), encoding="utf-8")

    def instantanea(self) -> dict:
        """Copia de los datos para enviar a JavaScript (sin compartir el dict entre hilos)."""
        with self.lock:
            d = json.loads(json.dumps(self.datos))
            d["actualizando"] = self.actualizando
        d["version"] = VERSION
        return d


def sin_configurar(cfg: dict) -> dict[str, list[str]]:
    """Secciones visibles cuya parte de config.json no es válida: no se piden."""
    return {s.id: errores for s in registry.por_pedir(cfg) if (errores := s.validar(cfg))}


def tareas(cfg: dict, ids: set[str] | None = None) -> dict[str, Callable[[], Any]]:
    """Qué pedir: las secciones visibles y bien configuradas (de entre `ids`, si se da)."""
    ctx = Contexto(datos_dir=DATOS_DIR)
    malas = sin_configurar(cfg)
    return {
        s.id: partial(s.obtener, cfg, ctx)
        for s in registry.por_pedir(cfg)
        if s.id not in malas and (ids is None or s.id in ids)
    }


def minutos(seccion: Seccion, cfg: dict) -> int:
    """Cada cuántos minutos se pide la sección: el intervalo general (10 como mínimo) o el suyo."""
    if seccion.intervalo == GENERAL:
        return max(10, int(config.valor(cfg, "actualizar_minutos")))
    assert callable(seccion.intervalo)  # noqa: S101  solo estrecha el tipo para mypy
    return max(1, int(seccion.intervalo(cfg)))


def vencidas(estado: Estado, cfg: dict, ahora: datetime) -> set[str]:
    """Secciones visibles y bien configuradas cuyo intervalo ha pasado desde su último dato bueno o
    su último intento (las que nunca se han pedido, también)."""
    with estado.lock:
        hechas = dict(estado.datos.get("actualizado_en") or {})
        intentos = dict(estado.intentado_en)
    malas = sin_configurar(cfg)
    salida = set()
    for s in registry.por_pedir(cfg):
        if s.id in malas:
            continue
        marcas = [intentos[s.id]] if s.id in intentos else []
        try:
            marcas.append(datetime.fromisoformat(hechas[s.id]))
        except (KeyError, TypeError, ValueError):
            pass  # sin dato guardado (o ilegible): toca
        if not marcas or ahora - max(marcas) >= timedelta(minutes=minutos(s, cfg)):
            salida.add(s.id)
    return salida


def _con_plazo(fn: Callable[[], Any], plazo: float) -> Callable[[], Any]:
    """La tarea, con el plazo de la ronda fijado en su hilo (comun.get no espera más allá)."""

    def correr() -> Any:
        token = comun.PLAZO.set(plazo)
        try:
            return fn()
        finally:
            comun.PLAZO.reset(token)

    return correr


def actualizar(
    estado: Estado,
    cfg: dict,
    pendientes: dict[str, Callable[[], Any]] | None = None,
    plazo_ronda: float = PLAZO_RONDA,
    ids: set[str] | None = None,
) -> None:
    """Pide las secciones (todas las visibles, o solo `ids`) en paralelo y guarda lo que llega; lo
    que falla o no acaba a tiempo conserva su dato anterior. Si ya hay una ronda en curso, no hace nada."""
    if not estado.empezar():
        log.info("Ya hay una actualización en curso: no se lanza otra")
        return
    log.info("Actualizando…")
    try:
        invalidas = sin_configurar(cfg) if pendientes is None else {}
        pendientes = tareas(cfg, ids) if pendientes is None else pendientes
        inicio = comun.ahora_local()
        plazo = time.monotonic() + plazo_ronda
        futuros: dict[str, Future[Any]] = {n: _POOL.submit(_con_plazo(fn, plazo)) for n, fn in pendientes.items()}
        wait(futuros.values(), timeout=max(0.0, plazo - time.monotonic()))

        resultados: dict[str, Any] = {}
        errores: dict[str, str] = {}
        for nombre, futuro in futuros.items():
            if not futuro.done():
                futuro.cancel()  # si aún no había empezado; si está en marcha, su resultado se ignora
                errores[nombre] = "error.plazo"  # clave de texto: el pie lo muestra en el idioma elegido
                log.warning("Sección %s: no acaba dentro del plazo de la ronda", nombre)
                continue
            ex = futuro.exception()
            if ex is not None:
                errores[nombre] = str(ex)[:200]
                log.warning("Sección %s falla: %s", nombre, ex)
            else:
                resultados[nombre] = futuro.result()

        caidas: list = []
        if "noticias" in resultados:
            titulares, caidas = resultados["noticias"]
            resultados["noticias"] = titulares

        ahora = comun.ahora_local()
        with estado.lock:
            d = estado.datos
            d["secciones"].update(resultados)  # lo que falla conserva el dato anterior
            # Los errores de las secciones de esta ronda se sustituyen; los de las demás se quedan
            d["errores"] = {k: v for k, v in d["errores"].items() if k not in pendientes} | errores
            if "noticias" in pendientes:
                d["fuentes_caidas"] = caidas
            d.setdefault("actualizado_en", {}).update(dict.fromkeys(resultados, ahora.isoformat(timespec="seconds")))
            d["actualizado"] = ahora.strftime("%H:%M")
            d["sin_configurar"] = invalidas
            estado.intentado_en.update(dict.fromkeys(pendientes, inicio))
        estado.guardar()
        log.info("Actualizado. Errores: %s. Fuentes caídas: %d", list(errores), len(caidas))
    finally:
        estado.terminar()


def ultima_actualizacion(estado: Estado, seccion: str) -> datetime | None:
    """Cuándo llegó el último dato bueno de la sección (None si nunca)."""
    with estado.lock:
        valor = estado.datos.get("actualizado_en", {}).get(seccion)
    return datetime.fromisoformat(valor) if valor else None
