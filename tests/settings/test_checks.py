"""Tests de las búsquedas y comprobaciones de Ajustes (settings/checks.py).

Las APIs (Open-Meteo, Yahoo, RSS, iCal) se sustituyen por respuestas inventadas: sin internet.
"""

import types
from typing import Any

import pytest

from panel_diario import i18n
from panel_diario.settings import checks
from panel_diario.settings.checks import Invalido
from panel_diario.sources import agenda, comun

GIRONA = {
    "name": "Girona",
    "latitude": 41.98311,
    "longitude": 2.82493,
    "country_code": "ES",
    "country": "Espanya",
    "admin1": "Catalunya",
    "admin2": "Província de Girona",
    "timezone": "Europe/Madrid",
}
LUGAR = {
    "nombre": "Girona",
    "provincia": "Girona",
    "region": "Catalunya",
    "pais": "Espanya",
    "codigo_pais": "ES",
    "lat": 41.9831,
    "lon": 2.8249,
    "zona_horaria": "Europe/Madrid",
}


def red_falsa(monkeypatch: pytest.MonkeyPatch, respuesta: Any) -> list[tuple[str, Any]]:
    """Sustituye comun.get: devuelve siempre `respuesta` y apunta (url, kwargs) de cada petición."""
    pedidos: list[tuple[str, Any]] = []

    def get(url: str, **kw: Any) -> types.SimpleNamespace:
        pedidos.append((url, kw))
        return types.SimpleNamespace(json=lambda: respuesta)

    monkeypatch.setattr(comun, "get", get)
    return pedidos


def test_buscar_lugar_resume_las_coincidencias_en_el_idioma_pedido(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos = red_falsa(monkeypatch, {"results": [GIRONA]})
    assert checks.buscar_lugar("  Girona ", "es") == [LUGAR]
    assert pedidos[0][1]["params"]["name"] == "Girona" and pedidos[0][1]["params"]["language"] == "es"


def test_buscar_lugar_sin_resultados_o_vacio(monkeypatch: pytest.MonkeyPatch) -> None:
    red_falsa(monkeypatch, {})  # Open-Meteo no incluye "results" si no encuentra nada
    assert checks.buscar_lugar("Xyzzy") == []
    with pytest.raises(Invalido) as ex:
        checks.buscar_lugar("  ")
    assert ex.value.clave == "ajustes.error.ciudad_vacia"


def test_elegir_ciudad_de_espana_activa_meteoalarm_y_carburantes_de_su_provincia() -> None:
    cambios = checks.cambios_de_lugar(LUGAR, {"zonas_excluir": ["Litoral"]})
    assert cambios["ubicacion"] == {"nombre": "Girona", "lat": 41.9831, "lon": 2.8249, "zona_horaria": "Europe/Madrid"}
    avisos = cambios["avisos_meteo"]
    assert avisos["activo"] is True and avisos["feed"].endswith("-spain") and avisos["zonas"] == ["Girona"]
    assert avisos["zonas_excluir"] == ["Litoral"]  # se conservan
    assert cambios["carburants.provincia"] == "17"


def test_pais_sin_meteoalarm_desactiva_los_avisos_y_no_toca_los_carburantes() -> None:
    lejos = {**LUGAR, "codigo_pais": "JP", "provincia": "", "region": "Tokyo"}
    cambios = checks.cambios_de_lugar(lejos)
    assert cambios["avisos_meteo"]["activo"] is False
    assert "carburants.provincia" not in cambios


def test_catalogo_de_mercados_para_ajustes() -> None:
    cat = checks.catalogo_mercados_ajustes()
    assert set(cat) == {"indices", "acciones", "etf", "cripto"}
    oro = next(v for v in cat["indices"] if v["simbolo"] == "GC=F")
    assert oro["clave"] == "mercados.valor.GC=F" and oro["tradingview"]  # genérico: su nombre, traducido
    ibex = next(v for v in cat["indices"] if v["simbolo"] == "^IBEX")
    assert ibex["clave"] == "" and ibex["nombre"] == "IBEX 35"
    assert all(i18n.existe(v["grupo_clave"]) for valores in cat.values() for v in valores)


def test_buscar_valor_vacio_o_de_lista_desconocida() -> None:
    with pytest.raises(Invalido, match="ajustes.error.valor_vacio"):
        checks.buscar_valor("  ", "acciones")
    with pytest.raises(Invalido, match="mercados.lista_desconocida"):
        checks.buscar_valor("santander", "bonos")


def test_buscar_valor_pide_a_yahoo_los_de_su_tipo(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[tuple[str, str]] = []

    def buscar(texto: str, lista: str) -> list[dict]:
        pedidos.append((texto, lista))
        return []

    monkeypatch.setattr(checks.mercados, "buscar", buscar)
    assert checks.buscar_valor("santander", "acciones") == [] and pedidos == [("santander", "acciones")]


def test_valores_sin_datos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checks.mercados, "cotizaciones", lambda simbolos: {"SAN.MC": {}})
    assert checks.valores_sin_datos(["SAN.MC", "FUSIONADA.MC", "SAN.MC"]) == ["FUSIONADA.MC"]


def test_valores_limpios_sin_repetidos_ni_claves_vacias() -> None:
    sucios = [
        {"simbolo": " san.mc ", "nombre": " ", "tradingview": ""},
        {"simbolo": "SAN.MC", "nombre": "Otro"},
        {"simbolo": "nvda", "nombre": " Nvidia ", "tradingview": "NASDAQ:NVDA"},
    ]
    assert checks.valores(sucios) == [
        {"simbolo": "SAN.MC"},
        {"simbolo": "NVDA", "nombre": "Nvidia", "tradingview": "NASDAQ:NVDA"},
    ]


@pytest.mark.parametrize("malo", [[{"simbolo": " "}], ["SAN.MC"], {"simbolo": "SAN.MC"}])
def test_valores_que_no_sirven(malo: Any) -> None:
    with pytest.raises(Invalido, match="mercados.valor_invalido"):
        checks.valores(malo)


def test_seguidos_solo_los_que_siguen_en_alguna_lista() -> None:
    niveles = [{"caida": 20, "extra_pct": 100}, {"caida": -10, "extra_pct": 50}]
    seguidos = [{"simbolo": "vwce.de", "niveles": niveles}, {"simbolo": "BTC-EUR"}, {"simbolo": "VWCE.DE"}]
    assert checks.seguidos(seguidos, {"VWCE.DE"}) == [
        {"simbolo": "VWCE.DE", "niveles": [{"caida": -10, "extra_pct": 50}, {"caida": -20, "extra_pct": 100}]}
    ]


def test_verificar_rss(monkeypatch: pytest.MonkeyPatch) -> None:
    rss = b"<rss><channel><item><title>Titular de prova</title><link>https://x/1</link></item></channel></rss>"
    monkeypatch.setattr(comun, "get", lambda url, **k: types.SimpleNamespace(content=rss))
    assert checks.verificar_rss("https://ejemplo.com/feed") == {"titulares": 1, "ejemplo": "Titular de prova"}
    with pytest.raises(Invalido) as ex:
        checks.verificar_rss("ftp://ejemplo.com/feed")
    assert ex.value.clave == "ajustes.error.rss_https"


def test_rss_vacio_no_se_acepta(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "get", lambda url, **k: types.SimpleNamespace(content=b"<html>no es rss</html>"))
    with pytest.raises(Invalido) as ex:
        checks.verificar_rss("https://ejemplo.com/")
    assert ex.value.clave == "ajustes.error.rss_vacio"


@pytest.mark.parametrize("url", ["http://no-es-segura.com/x.ics", "calendar.example.com/x.ics", "ftp://x/y.ics"])
def test_ical_rechaza_direcciones_que_no_son_https_ni_webcal(url: str) -> None:
    with pytest.raises(Invalido) as ex:
        checks.https_ical(url)
    assert ex.value.clave == "ajustes.error.ical_https"


def test_ical_acepta_webcal_de_icloud_como_https() -> None:
    assert checks.https_ical(" webcal://p01-caldav.example.com/pub/1 ") == "https://p01-caldav.example.com/pub/1"


def test_verificar_ical_cuenta_los_eventos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(agenda, "comprobar_ical", lambda url: 3 if url.startswith("https://") else -1)
    assert checks.verificar_ical("webcal://cal.example.com/x") == {"eventos": 3}


def test_direccion_publica_de_google_explica_que_hace_falta_la_secreta(monkeypatch: pytest.MonkeyPatch) -> None:
    """El caso real: se pega la dirección pública (/public/basic.ics) y Google responde 404."""
    pedidas: list[str] = []

    def comprobar(url: str) -> int:
        pedidas.append(url)
        return 0

    monkeypatch.setattr(agenda, "comprobar_ical", comprobar)
    publica = "https://calendar.google.com/calendar/ical/usuario%40example.com/public/basic.ics"
    with pytest.raises(Invalido) as ex:
        checks.verificar_ical(publica)
    assert ex.value.clave == "ajustes.error.ical_publica"
    assert pedidas == []  # ni se intenta: no funcionaría


def test_verificar_ical_que_falla_explica_sin_la_direccion(monkeypatch: pytest.MonkeyPatch) -> None:
    def falla(url: str) -> int:
        raise agenda.ErrorAgenda("calendari 1: HTTP 404")

    monkeypatch.setattr(agenda, "comprobar_ical", falla)
    with pytest.raises(Invalido) as ex:
        checks.verificar_ical("https://cal.example.com/secret-xyz.ics")
    assert ex.value.vars == {"motivo": "HTTP 404"}
    assert "secret-xyz" not in str(ex.value.como_dict())


def test_niveles_negativos_enteros_y_ordenados() -> None:
    niveles: list[dict] = [
        {"caida": 20, "extra_pct": "100"},
        {"caida": -10.0, "extra_pct": 50},
        {"caida": -40, "toda_la_reserva": True},
    ]
    assert checks.niveles(niveles) == [
        {"caida": -10, "extra_pct": 50},
        {"caida": -20, "extra_pct": 100},
        {"caida": -40, "toda_la_reserva": True},
    ]


@pytest.mark.parametrize("malo", [{"caida": "x", "extra_pct": 1}, {"caida": 0, "extra_pct": 1}, {"caida": -10}])
def test_niveles_que_no_sirven(malo: dict) -> None:
    with pytest.raises(Invalido) as ex:
        checks.niveles([malo])
    assert ex.value.clave == "ajustes.error.nivel"


def test_ciudades_de_un_clic_tienen_nombre_en_cada_idioma() -> None:
    # El chip muestra (y busca) el nombre del idioma de la ventana: Zaragoza en castellano
    for idioma in i18n.IDIOMAS:
        textos = i18n.textos(idioma)
        assert all(f"ajustes.ciudad.lugar.{c}" in textos for c in checks.CIUDADES), idioma
    assert i18n.t("ajustes.ciudad.lugar.zaragoza", "es") == "Zaragoza"
