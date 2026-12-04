"""Utilidades que comparten todas las fuentes de datos: peticiones HTTP, zona horaria y textos.

Las fuentes llaman a estas funciones como comun.get(...), comun.TZ...: así los tests pueden
sustituir comun.get por una respuesta falsa en un solo sitio y ninguna fuente sale a internet.
"""

from __future__ import annotations

import logging
import math
import ssl
import threading
import time
import unicodedata
from contextvars import ContextVar
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import requests
from requests.adapters import HTTPAdapter

log = logging.getLogger("panel")

# Zona horaria de las fechas que se muestran (la fija config.py al arrancar, desde config.json).
# En Windows, zoneinfo necesita el paquete tzdata: es una dependencia fijada en pyproject.toml.
TZ = ZoneInfo("Europe/Madrid")

UA = "PanelDiario/1.0 (widget de escritorio)"
UA_NAVEGADOR = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)
TIMEOUT = 15

# Días de la semana abreviados en catalán (datetime.weekday(): 0 = lunes)
DIAS = ["dl", "dt", "dc", "dj", "dv", "ds", "dg"]


def ahora_local() -> datetime:
    return datetime.now(TZ)


def dia_curt(d: date) -> str:
    """Día corto en catalán: "dg 22/11"."""
    return f"{DIAS[d.weekday()]} {d.day}/{d.month}"


# ---------------------------------------------------------------------------
# TLS compatible: algunos servidores públicos (el de precios de carburantes del Ministerio) cortan
# la negociación cuando Python (OpenSSL 3.5) propone el intercambio de claves ECDHE, y aceptan
# TLS 1.2 con intercambio RSA, que es lo que acaba usando curl con el TLS de Windows. Solo se usa
# como segundo intento y para datos públicos: el intercambio RSA no tiene secreto hacia delante.
# ---------------------------------------------------------------------------
CIFRADOS_COMPATIBLES = "AES256-GCM-SHA384:AES128-GCM-SHA256"


class _AdaptadorTlsCompatible(HTTPAdapter):
    def init_poolmanager(self, *args: Any, **kwargs: Any) -> None:
        ctx = ssl.create_default_context()  # sigue verificando el certificado y el nombre del servidor
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        ctx.set_ciphers(CIFRADOS_COMPATIBLES)
        kwargs["ssl_context"] = ctx
        super().init_poolmanager(*args, **kwargs)


# ---------------------------------------------------------------------------
# Sesiones y reintentos. Una sesión por hilo (requests.Session no es segura entre hilos) reutiliza
# las conexiones con cada servidor. Los reintentos son propios y no de urllib3: urllib3 escribe la
# URL en sus avisos de reintento, y la de la agenda es secreta; aquí solo se registra el servidor.
# ---------------------------------------------------------------------------
INTENTOS = 3
ESPERAS = (1.0, 2.0)  # antes del 2.º y del 3.er intento
ESPERA_MAX_SIN_RONDA = 10.0  # Retry-After máximo que se acepta fuera de una ronda de actualización

# Instante (time.monotonic) en que acaba la ronda de actualización en curso; None fuera de una ronda.
# Lo fija state.actualizar en cada hilo: ningún reintento ni espera pasa de ahí.
PLAZO: ContextVar[float | None] = ContextVar("PLAZO", default=None)

_hilo = threading.local()
_dormir = time.sleep  # los tests lo sustituyen
_reloj = time.monotonic


def _sesion(compatible: bool = False) -> requests.Session:
    """La sesión de este hilo (la normal o la de TLS compatible), creada la primera vez."""
    nombre = "compatible" if compatible else "normal"
    s: requests.Session | None = getattr(_hilo, nombre, None)
    if s is None:
        s = requests.Session()
        if compatible:
            s.mount("https://", _AdaptadorTlsCompatible())
        setattr(_hilo, nombre, s)
    return s


def _servidor(url: str) -> str:
    """Solo el servidor de la URL, para el log: la ruta y la consulta pueden llevar secretos."""
    return urlsplit(url).hostname or "?"


def _retry_after(r: requests.Response) -> float | None:
    """Segundos que pide esperar el servidor (Retry-After en segundos o como fecha HTTP), o None."""
    valor = r.headers.get("Retry-After") if r.headers else None
    if not valor:
        return None
    try:
        return max(0.0, float(valor))
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(valor).timestamp() - time.time())
    except (TypeError, ValueError, OverflowError):
        return None


def _restante() -> float | None:
    plazo = PLAZO.get()
    return None if plazo is None else plazo - _reloj()


def _cabe(espera: float) -> bool:
    """¿Se puede esperar `espera` segundos y aún hacer otra petición dentro del plazo?"""
    restante = _restante()
    if restante is None:
        return espera <= ESPERA_MAX_SIN_RONDA
    return espera < restante


def _pedir(
    url: str, h: dict[str, str], params: dict[str, Any] | None, timeout: float, tls_compatible: bool
) -> requests.Response:
    try:
        return _sesion().get(url, headers=h, params=params, timeout=timeout)
    # Según la versión de OpenSSL, el corte llega como SSLError o como conexión reiniciada
    # (ConnectionError, de la que SSLError es un caso particular): se reintenta en los dos casos.
    except requests.exceptions.ConnectionError:
        if not tls_compatible:
            raise
        log.info("Conexión cortada en la negociación TLS con %s; segundo intento con TLS compatible", _servidor(url))
        return _sesion(compatible=True).get(url, headers=h, params=params, timeout=timeout)


def get(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    params: dict[str, Any] | None = None,
    timeout: float = TIMEOUT,
    tls_compatible: bool = False,
) -> requests.Response:
    """GET con nuestro User-Agent; lanza excepción si la respuesta no es 2xx.

    Hasta INTENTOS intentos ante 429, 5xx o error de conexión, con esperas crecientes o lo que pida
    el servidor (Retry-After), sin pasar del plazo de la ronda (PLAZO). Otros 4xx no se repiten.
    `tls_compatible`: si la negociación TLS falla, un segundo intento con TLS 1.2 e intercambio RSA.
    """
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    for intento in range(INTENTOS):
        ultimo = intento == INTENTOS - 1
        restante = _restante()
        espera_t = timeout if restante is None else max(1.0, min(timeout, restante))
        try:
            r = _pedir(url, h, params, espera_t, tls_compatible)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as ex:
            espera = ESPERAS[min(intento, len(ESPERAS) - 1)]
            if ultimo or not _cabe(espera):
                raise
            motivo = type(ex).__name__  # nunca str(ex): lleva la URL completa
        else:
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                return r
            pedida = _retry_after(r)
            espera = ESPERAS[min(intento, len(ESPERAS) - 1)] if pedida is None else pedida
            if ultimo or not _cabe(espera):
                r.raise_for_status()
            motivo = f"HTTP {r.status_code}"
        log.info("%s en %s; intento %d de %d dentro de %.0f s", motivo, _servidor(url), intento + 2, INTENTOS, espera)
        _dormir(espera)
    raise AssertionError("inalcanzable")  # el último intento devuelve o lanza


def distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia en línea recta (fórmula del haversine) en km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def numero(texto: object) -> float | None:
    """ "1,744" o "41.47" -> número; vacío o no numérico -> None (las APIs públicas usan coma o punto)."""
    try:
        return float(str(texto).replace(",", "."))
    except ValueError:
        return None


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos: para comparar textos ("Catalunya" = "catalunya", "Gràcia" = "gracia")."""
    t = unicodedata.normalize("NFKD", texto.lower())
    return "".join(ch for ch in t if not unicodedata.combining(ch))
