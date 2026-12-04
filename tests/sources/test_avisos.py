"""Tests de los avisos meteorológicos (sources/avisos.py): resumen Atom + detalle CAP, datos neutros.

El Atom y el CAP imitan los de MeteoAlarm (comprobados el 2026-12-04) con zonas y textos inventados.
"""

import types
from datetime import UTC, datetime, timedelta

import pytest
import requests

from panel_diario.sources import avisos, comun

AHORA = datetime.now(UTC).replace(second=0, microsecond=0)


def _iso(horas: float) -> str:
    return (AHORA + timedelta(hours=horas)).isoformat()


def _entrada(zona: str, evento: str, severidad: str, inicio: float, fin: float, cap: str) -> str:
    return f"""
  <entry>
    <cap:areaDesc>{zona}</cap:areaDesc>
    <cap:event>{evento}</cap:event>
    <cap:onset>{_iso(inicio)}</cap:onset>
    <cap:expires>{_iso(fin)}</cap:expires>
    <cap:severity>{severidad}</cap:severity>
    <link type="application/cap+xml" href="https://feeds.example/cap/{cap}"/>
    <title>{evento} - {zona}</title>
    <id>https://feeds.example/cap/{cap}</id>
    <updated>{_iso(0)}</updated>
  </entry>"""


def _atom(*entradas: str) -> bytes:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:cap="urn:oasis:names:tc:emergency:cap:1.2">
  <title>Avisos de ejemplo</title>{"".join(entradas)}
</feed>""".encode()


def _cap(tipo: str, infos: list[tuple[str, str, str]]) -> bytes:
    bloques = "".join(
        f"""
  <info>
    <language>{idioma}</language>
    <event>{evento}</event>
    <description>{descripcion}</description>
    <parameter><valueName>awareness_level</valueName><value>2; yellow; Moderate</value></parameter>
    <parameter><valueName>awareness_type</valueName><value>{tipo}</value></parameter>
  </info>"""
        for idioma, evento, descripcion in infos
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>x</identifier>{bloques}
</alert>""".encode()


CAP_NIEBLA = _cap(
    "4; Fog",
    [
        ("es-ES", "Aviso de nieblas de nivel amarillo", "Visibilidad: 100 m."),
        ("en-GB", "Moderate fog warning", "Visibility: 100 m."),
    ],
)
CFG = {"avisos_meteo": {"feed": "https://feeds.example/atom", "zonas": ["Zona Inventada"], "zonas_excluir": []}}


def _red(monkeypatch: pytest.MonkeyPatch, respuestas: dict[str, bytes | Exception]) -> list[str]:
    pedidas: list[str] = []

    def get(url: str, **k: object) -> object:
        pedidas.append(url)
        r = respuestas[url.rsplit("/", 1)[-1]]
        if isinstance(r, Exception):
            raise r
        return types.SimpleNamespace(content=r)

    monkeypatch.setattr(comun, "get", get)
    return pedidas


def test_aviso_con_detalle_trae_tipo_y_textos_por_idioma(monkeypatch: pytest.MonkeyPatch) -> None:
    _red(
        monkeypatch,
        {
            "atom": _atom(_entrada("Zona Inventada Nord", "Moderate fog warning", "Moderate", -2, 6, "c1")),
            "c1": CAP_NIEBLA,
        },
    )
    [a] = avisos.obtener_avisos(CFG)
    assert (a["nivel"], a["tipo"], a["zona"], a["futuro"]) == ("amarillo", 4, "Zona Inventada Nord", False)
    assert a["evento"] == {"es": "Aviso de nieblas de nivel amarillo", "en": "Moderate fog warning"}
    assert a["descripcion"] == {"es": "Visibilidad: 100 m.", "en": "Visibility: 100 m."}
    # Fechas ISO en la zona del panel (con desfase): la interfaz lee el día y la hora locales
    assert datetime.fromisoformat(a["fin"]) == AHORA + timedelta(hours=6)
    fin_local = (AHORA + timedelta(hours=6)).astimezone(comun.TZ)
    assert datetime.fromisoformat(a["fin"]).utcoffset() == fin_local.utcoffset()


def test_sin_detalle_queda_el_evento_en_ingles_sin_descripcion(monkeypatch: pytest.MonkeyPatch) -> None:
    caido = requests.exceptions.HTTPError("404 para https://feeds.example/cap/c2")
    _red(
        monkeypatch,
        {"atom": _atom(_entrada("Zona Inventada Sud", "Severe wind warning", "Severe", 3, 20, "c2")), "c2": caido},
    )
    [a] = avisos.obtener_avisos(CFG)
    assert (a["nivel"], a["tipo"], a["futuro"]) == ("naranja", None, True)
    assert a["evento"] == {"en": "Severe wind warning"} and a["descripcion"] == {}


def test_filtra_zonas_y_ordena_por_gravedad_y_pide_como_mucho_4_detalles(monkeypatch: pytest.MonkeyPatch) -> None:
    entradas = [_entrada(f"Zona Inventada {i}", "Moderate fog warning", "Moderate", -1, 5, f"m{i}") for i in range(5)]
    entradas += [
        _entrada("Zona Inventada R", "Extreme rain warning", "Extreme", -1, 5, "r"),
        _entrada("Altra Zona", "x", "Extreme", -1, 5, "z"),
    ]
    respuestas: dict[str, bytes | Exception] = {"atom": _atom(*entradas), "r": CAP_NIEBLA}
    respuestas |= {f"m{i}": CAP_NIEBLA for i in range(5)}
    pedidas = _red(monkeypatch, respuestas)
    lista = avisos.obtener_avisos(CFG)
    assert len(lista) == 4 and lista[0]["nivel"] == "rojo"
    assert all("Altra" not in a["zona"] for a in lista)
    assert len(pedidas) == 1 + 4  # el resumen y un detalle por aviso mostrado


def test_avisos_caducados_o_lejanos_no_salen(monkeypatch: pytest.MonkeyPatch) -> None:
    viejo = _entrada("Zona Inventada A", "Old", "Moderate", -10, -1, "a")
    lejano = _entrada("Zona Inventada B", "Later", "Moderate", 40, 50, "b")
    _red(monkeypatch, {"atom": _atom(viejo, lejano)})
    assert avisos.obtener_avisos(CFG) == []


def test_desactivados(monkeypatch: pytest.MonkeyPatch) -> None:
    assert avisos.obtener_avisos({"avisos_meteo": {"activo": False}}) == []


def test_leer_cap_tipo_desconocido_o_sin_numero() -> None:
    assert avisos.leer_cap(_cap("11; Unknown", [("es-ES", "Aviso", "")]))["tipo"] == 11
    assert avisos.leer_cap(_cap("raro", [("en-GB", "Warning", "Text")])) == {
        "tipo": None,
        "evento": {"en": "Warning"},
        "descripcion": {"en": "Text"},
    }


@pytest.mark.parametrize(
    "href",
    ["http://feeds.example/cap/c1", "https://otro.example/cap/c1", "https://127.0.0.1/cap/c1", "file:///c:/x"],
)
def test_solo_pide_detalles_https_del_servidor_del_feed(monkeypatch: pytest.MonkeyPatch, href: str) -> None:
    entrada = _entrada("Zona Inventada Nord", "Moderate fog warning", "Moderate", -2, 6, "c1")
    entrada = entrada.replace("https://feeds.example/cap/c1", href, 1)
    pedidas = _red(monkeypatch, {"atom": _atom(entrada), "c1": CAP_NIEBLA})
    [a] = avisos.obtener_avisos(CFG)
    assert pedidas == ["https://feeds.example/atom"] and a["tipo"] is None
