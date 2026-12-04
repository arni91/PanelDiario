"""Tests de las utilidades comunes de las fuentes (sources/comun.py)."""

import threading
from datetime import UTC, date, datetime, timedelta
from email.utils import format_datetime

import pytest
import requests

from panel_diario.sources import comun


@pytest.mark.parametrize(
    ("dia", "texto"),
    [(date(2026, 11, 22), "dg 22/11"), (datetime(2026, 1, 5, 21, 0), "dl 5/1")],
)
def test_dia_curt(dia: date, texto: str) -> None:
    assert comun.dia_curt(dia) == texto


def test_normalizar_sin_acentos_ni_mayusculas() -> None:
    assert comun.normalizar("Gràcia") == "gracia"


def test_distancia() -> None:
    assert round(comun.distancia_km(41.3874, 2.1686, 41.9794, 2.8214)) == 85  # Barcelona-Girona en línea recta


@pytest.mark.parametrize(("texto", "valor"), [("1,744", 1.744), ("41.47", 41.47), ("", None), (None, None)])
def test_numero_con_coma_o_punto(texto: object, valor: float | None) -> None:
    assert comun.numero(texto) == valor


# --- Peticiones: sesiones, reintentos y plazo -------------------------------------------


class _Respuesta:
    def __init__(self, status: int = 200, headers: dict[str, str] | None = None) -> None:
        self.status_code = status
        self.headers = headers or {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"{self.status_code} para https://secreto.example/clave-privada")


class _Sesion:
    """Sesión falsa: devuelve (o lanza) las respuestas de la lista, por orden."""

    def __init__(self, respuestas: list[object]) -> None:
        self.respuestas = respuestas
        self.peticiones: list[dict] = []

    def get(self, url: str, **k: object) -> object:
        self.peticiones.append({"url": url, **k})
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def esperas(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Sustituye la espera entre intentos por una lista donde se apunta lo que se habría esperado."""
    hechas: list[float] = []
    monkeypatch.setattr(comun, "_dormir", hechas.append)
    return hechas


def _con_sesiones(monkeypatch: pytest.MonkeyPatch, normal: _Sesion, compat: _Sesion | None = None) -> None:
    monkeypatch.setattr(comun, "_sesion", lambda compatible=False: compat if compatible else normal)


def test_la_sesion_se_reutiliza_en_el_mismo_hilo_y_no_entre_hilos() -> None:
    s1, s2 = comun._sesion(), comun._sesion()
    otra: list[object] = []
    h = threading.Thread(target=lambda: otra.append(comun._sesion()))
    h.start()
    h.join()
    assert s1 is s2 and otra[0] is not s1
    assert comun._sesion(compatible=True) is not s1


@pytest.mark.parametrize(
    "fallo", [_Respuesta(429), _Respuesta(500), _Respuesta(503), requests.exceptions.ConnectionError("x")]
)
def test_reintenta_429_5xx_y_errores_de_conexion(
    monkeypatch: pytest.MonkeyPatch, esperas: list[float], fallo: object
) -> None:
    sesion = _Sesion([fallo, fallo, _Respuesta(200)])
    _con_sesiones(monkeypatch, sesion)
    assert comun.get("https://api.example/datos").status_code == 200
    assert len(sesion.peticiones) == 3 and esperas == [1.0, 2.0]


def test_reintenta_timeout(monkeypatch: pytest.MonkeyPatch, esperas: list[float]) -> None:
    sesion = _Sesion([requests.exceptions.ReadTimeout("x"), _Respuesta(200)])
    _con_sesiones(monkeypatch, sesion)
    assert comun.get("https://api.example/datos").status_code == 200
    assert esperas == [1.0]


def test_tras_tres_intentos_lanza_el_error(monkeypatch: pytest.MonkeyPatch, esperas: list[float]) -> None:
    sesion = _Sesion([_Respuesta(429), _Respuesta(429), _Respuesta(429)])
    _con_sesiones(monkeypatch, sesion)
    with pytest.raises(requests.exceptions.HTTPError):
        comun.get("https://api.example/datos")
    assert len(sesion.peticiones) == 3


@pytest.mark.parametrize("status", [400, 401, 403, 404])
def test_otros_4xx_no_se_repiten(monkeypatch: pytest.MonkeyPatch, esperas: list[float], status: int) -> None:
    sesion = _Sesion([_Respuesta(status)])
    _con_sesiones(monkeypatch, sesion)
    with pytest.raises(requests.exceptions.HTTPError):
        comun.get("https://api.example/datos")
    assert len(sesion.peticiones) == 1 and esperas == []


def test_respeta_retry_after_en_segundos(monkeypatch: pytest.MonkeyPatch, esperas: list[float]) -> None:
    sesion = _Sesion([_Respuesta(429, {"Retry-After": "5"}), _Respuesta(200)])
    _con_sesiones(monkeypatch, sesion)
    comun.get("https://api.example/datos")
    assert esperas == [5.0]


def test_retry_after_como_fecha_http(monkeypatch: pytest.MonkeyPatch) -> None:
    fecha = format_datetime(datetime.now(UTC) + timedelta(seconds=30), usegmt=True)
    espera = comun._retry_after(_Respuesta(503, {"Retry-After": fecha}))  # type: ignore[arg-type]
    assert espera is not None and 25 <= espera <= 30


def test_sin_ronda_no_espera_un_retry_after_largo(monkeypatch: pytest.MonkeyPatch, esperas: list[float]) -> None:
    sesion = _Sesion([_Respuesta(429, {"Retry-After": "3600"})])
    _con_sesiones(monkeypatch, sesion)
    with pytest.raises(requests.exceptions.HTTPError):
        comun.get("https://api.example/datos")
    assert esperas == []


def test_dentro_de_la_ronda_no_espera_mas_que_el_plazo(monkeypatch: pytest.MonkeyPatch, esperas: list[float]) -> None:
    monkeypatch.setattr(comun, "_reloj", lambda: 100.0)
    sesion = _Sesion([_Respuesta(503, {"Retry-After": "20"})])
    _con_sesiones(monkeypatch, sesion)
    token = comun.PLAZO.set(110.0)  # quedan 10 s
    try:
        with pytest.raises(requests.exceptions.HTTPError):
            comun.get("https://api.example/datos")
    finally:
        comun.PLAZO.reset(token)
    assert esperas == [] and len(sesion.peticiones) == 1


def test_dentro_de_la_ronda_espera_si_cabe_y_acorta_el_timeout(
    monkeypatch: pytest.MonkeyPatch, esperas: list[float]
) -> None:
    monkeypatch.setattr(comun, "_reloj", lambda: 100.0)
    sesion = _Sesion([_Respuesta(503, {"Retry-After": "20"}), _Respuesta(200)])
    _con_sesiones(monkeypatch, sesion)
    token = comun.PLAZO.set(160.0)  # quedan 60 s
    try:
        comun.get("https://api.example/datos", timeout=15)
    finally:
        comun.PLAZO.reset(token)
    assert esperas == [20.0]
    monkeypatch.setattr(comun, "_reloj", lambda: 155.0)
    sesion2 = _Sesion([_Respuesta(200)])
    _con_sesiones(monkeypatch, sesion2)
    token = comun.PLAZO.set(160.0)  # quedan 5 s: el timeout no pasa de ahí
    try:
        comun.get("https://api.example/datos", timeout=15)
    finally:
        comun.PLAZO.reset(token)
    assert sesion2.peticiones[0]["timeout"] == 5.0


def test_el_log_de_reintento_no_lleva_la_url(
    monkeypatch: pytest.MonkeyPatch, esperas: list[float], caplog: pytest.LogCaptureFixture
) -> None:
    sesion = _Sesion(
        [requests.exceptions.ConnectionError("https://cal.example/privado/clave-secreta.ics"), _Respuesta(200)]
    )
    _con_sesiones(monkeypatch, sesion)
    with caplog.at_level("INFO", logger="panel"):
        comun.get("https://cal.example/privado/clave-secreta.ics")
    assert caplog.text and "clave-secreta" not in caplog.text and "cal.example" in caplog.text


# --- Segundo intento TLS (servidores que cortan la negociación con ECDHE) ---------------


# El corte llega como error TLS (OpenSSL 3.5, Python de uv) o como conexión reiniciada (OpenSSL 3.0, python.org)
@pytest.mark.parametrize(
    "error",
    [
        requests.exceptions.SSLError("EOF occurred in violation of protocol"),
        requests.exceptions.ConnectionError("Connection aborted.", ConnectionResetError(10054, "reset")),
    ],
)
def test_si_la_negociacion_tls_falla_reintenta_con_tls_compatible(
    monkeypatch: pytest.MonkeyPatch, esperas: list[float], error: Exception
) -> None:
    normal, compatible = _Sesion([error]), _Sesion([_Respuesta(200)])
    _con_sesiones(monkeypatch, normal, compatible)
    assert comun.get("https://ministerio.example/", tls_compatible=True).status_code == 200
    assert len(compatible.peticiones) == 1 and esperas == []


def test_la_sesion_compatible_usa_el_adaptador_tls() -> None:
    assert isinstance(comun._sesion(compatible=True).get_adapter("https://x.example/"), comun._AdaptadorTlsCompatible)


def test_sin_tls_compatible_el_error_tls_se_reintenta_y_se_lanza(
    monkeypatch: pytest.MonkeyPatch, esperas: list[float]
) -> None:
    error = requests.exceptions.SSLError("EOF occurred in violation of protocol")
    sesion = _Sesion([error, error, error])
    _con_sesiones(monkeypatch, sesion)
    with pytest.raises(requests.exceptions.SSLError):
        comun.get("https://otra.example/")
    assert len(sesion.peticiones) == 3
