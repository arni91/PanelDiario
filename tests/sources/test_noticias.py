"""Tests de las noticias (datos.py): antigüedad por fuente, límite por pestaña y tema de Cultura.

Los feeds RSS se sustituyen por XML inventado (mock): no se usa internet.
"""

import time
import types
from collections.abc import Sequence
from email.utils import formatdate

import pytest
import requests

from panel_diario.sources import comun, noticias


def rss(titulares: Sequence[tuple[str, float]]) -> bytes:
    """Feed RSS mínimo. titulares = [(título, horas desde que se publicó)]."""
    ahora = time.time()
    items = "".join(
        f"<item><title>{t}</title><link>https://x/{i}</link><pubDate>{formatdate(ahora - h * 3600)}</pubDate></item>"
        for i, (t, h) in enumerate(titulares)
    )
    return f"<rss><channel>{items}</channel></rss>".encode()


def preparar(monkeypatch: pytest.MonkeyPatch, feeds: dict[str, bytes]) -> None:
    monkeypatch.setattr(comun, "get", lambda url, **k: types.SimpleNamespace(content=feeds[url]))


def test_cultura_mira_un_mes_y_las_noticias_36_horas(monkeypatch: pytest.MonkeyPatch) -> None:
    titulares = [("Concierto techno en la sala", 10 * 24), ("Exposición nueva en el museo", 2)]
    preparar(monkeypatch, {"cult": rss(titulares), "mundo": rss(titulares)})
    cfg = {
        "noticias_horas_max": 36,
        "fuentes": {
            "cultura": [{"nombre": "G", "url": "cult", "horas_max": 720, "tema": "Espais"}],
            "mundo": [{"nombre": "M", "url": "mundo"}],
        },
    }
    salida, errores = noticias.obtener_noticias(cfg)
    assert errores == []
    assert len(salida["cultura"]) == 2  # la de hace 10 días entra en Cultura
    assert len(salida["mundo"]) == 1  # pero no en Mundo (más de 36 h)
    assert all(n["tema"] == "Espais" for n in salida["cultura"])


def test_limite_de_titulares_por_pestana(monkeypatch: pytest.MonkeyPatch) -> None:
    # Titulares sin palabras en común: si comparten 2 o más, el panel los agrupa como la misma noticia
    titulares = [
        (t, 1)
        for t in [
            "Elecciones anticipadas en Portugal",
            "Terremoto sacude Japón",
            "Aprobada vacuna contra dengue",
            "Lanzan satélite meteorológico europeo",
            "Huelga ferroviaria paraliza Francia",
            "Inflación baja ligeramente en octubre",
            "Incendio forestal arrasa Galicia",
            "Cumbre climática termina sin acuerdo",
            "Museo Picasso amplía horario",
            "Estadio Olímpico reabre puertas",
            "Volcán islandés entra erupción",
            "Puerto Valencia bate récord",
        ]
    ]
    preparar(monkeypatch, {"a": rss(titulares), "b": rss(titulares)})
    cfg = {
        "titulares_por_pestana": 5,
        "titulares_por_categoria": {"cultura": 10},
        "fuentes": {"mundo": [{"nombre": "M", "url": "a"}], "cultura": [{"nombre": "C", "url": "b"}]},
    }
    salida, _ = noticias.obtener_noticias(cfg)
    assert len(salida["mundo"]) == 5
    assert len(salida["cultura"]) == 10


def test_filtre_exclou_infantil_i_exigeix_paraules() -> None:
    items = [
        {"titulo": "Taller de titelles per a nens al barri", "resumen": ""},
        {"titulo": "Festa major al parc", "resumen": ""},
        {"titulo": "Concierto en Madrid", "resumen": ""},
        {"titulo": "Concierto en Girona", "resumen": ""},
    ]
    # Exclou el que és infantil (sense accents ni majúscules)
    assert [i["titulo"] for i in noticias.filtrar_paraules(items, None, ["nens", "titelles"])] == [
        "Festa major al parc",
        "Concierto en Madrid",
        "Concierto en Girona",
    ]
    # Exigeix que parli de Girona
    assert [i["titulo"] for i in noticias.filtrar_paraules(items, ["girona"], None)] == ["Concierto en Girona"]


def test_filtre_respecta_inici_de_paraula() -> None:
    # "nens" no ha d'eliminar "Llenç" ni "antenes"; sí "nenes"? no: només paraules que comencen per "nens"
    items = [{"titulo": "Exposició de llençols i antenes", "resumen": ""}]
    assert noticias.filtrar_paraules(items, None, ["nens"]) == items


def test_maxim_de_noticies_per_font() -> None:
    noticies = [{"titulo": f"t{i}", "tema": "", "medio": "Revista A"} for i in range(6)] + [
        {"titulo": "x", "tema": "Museus i expos", "medio": "Diari B"}
    ]
    sortida = noticias.limitar_per_font(noticies, 4)
    assert [n["titulo"] for n in sortida] == ["t0", "t1", "t2", "t3", "x"]
    assert noticias.limitar_per_font(noticies, None) == noticies


def test_neteja_resums_de_wordpress() -> None:
    assert noticias.netejar_resum("Una expo al museu sobre la nit. [&#8230;]") == "Una expo al museu sobre la nit."
    assert noticias.netejar_resum("Festa al barri [...]") == "Festa al barri"
    text = "Concert a la sala. L'entrada Concert va aparèixer primer a Revista A."
    assert noticias.netejar_resum(text) == "Concert a la sala."
    assert noticias.netejar_resum("Text normal") == "Text normal"


def _error_http(codigo: int) -> requests.HTTPError:
    respuesta = types.SimpleNamespace(status_code=codigo)
    return requests.HTTPError(f"{codigo} Client Error", response=respuesta)  # type: ignore[arg-type]


def test_un_403_se_repite_una_vez_con_la_identificacion_propia(monkeypatch: pytest.MonkeyPatch) -> None:
    """The Guardian da 403 al User-Agent de navegador y 200 al del panel."""
    agentes: list[str] = []

    def get(url: str, headers: dict, **k: object) -> types.SimpleNamespace:
        agentes.append(headers["User-Agent"])
        if headers["User-Agent"] == comun.UA_NAVEGADOR:
            raise _error_http(403)
        return types.SimpleNamespace(content=rss([("Titular", 1)]))

    monkeypatch.setattr(comun, "get", get)
    items, error = noticias._leer_feed({"nombre": "Medi", "url": "https://x/rss"}, "portades", 24)
    assert error is None and [i["titulo"] for i in items] == ["Titular"]
    assert agentes == [comun.UA_NAVEGADOR, comun.UA]


def test_otros_errores_no_se_repiten(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[str] = []

    def get(url: str, headers: dict, **k: object) -> types.SimpleNamespace:
        pedidos.append(url)
        raise _error_http(404)

    monkeypatch.setattr(comun, "get", get)
    items, error = noticias._leer_feed({"nombre": "Medi", "url": "https://x/rss"}, "portades", 24)
    assert items == [] and error and len(pedidos) == 1


def _feed(*items: str) -> bytes:
    return f"<rss><channel>{''.join(items)}</channel></rss>".encode()


def _item(titulo: str, enlace: str = "https://x/a", extra: str = "") -> str:
    return f"<item><title>{titulo}</title><link>{enlace}</link>{extra}</item>"


def test_un_feed_vacio_o_que_no_es_rss_es_un_error_y_no_noticias(monkeypatch: pytest.MonkeyPatch) -> None:
    for contenido in (_feed(), b"<html><body>Mantenimiento</body></html>", b""):
        preparar(monkeypatch, {"u": contenido})
        items, error = noticias._leer_feed({"nombre": "Medi", "url": "u"}, "mundo", 36)
        assert items == []
        assert error == "feed vacío o no es RSS"


def test_una_fuente_caida_no_tumba_las_demas_y_se_avisa(monkeypatch: pytest.MonkeyPatch) -> None:
    def get(url: str, **k: object) -> types.SimpleNamespace:
        if url == "caida":
            raise requests.ConnectionError("sin conexión")
        return types.SimpleNamespace(content=rss([("Aprobada vacuna contra dengue", 1)]))

    monkeypatch.setattr(comun, "get", get)
    cfg = {"fuentes": {"mundo": [{"nombre": "Buena", "url": "ok"}, {"nombre": "Rota", "url": "caida"}]}}
    salida, errores = noticias.obtener_noticias(cfg)
    assert [n["titulo"] for n in salida["mundo"]] == ["Aprobada vacuna contra dengue"]
    assert errores == [{"fuente": "Rota", "categoria": "mundo", "error": "sin conexión"}]


def test_todas_las_fuentes_caidas_dan_pestanas_sin_noticias_y_un_error_por_fuente(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    preparar(monkeypatch, {"a": _feed(), "b": b"no es xml"})
    cfg = {"fuentes": {"mundo": [{"nombre": "A", "url": "a"}, {"nombre": "B", "url": "b"}]}}
    salida, errores = noticias.obtener_noticias(cfg)
    assert not salida.get("mundo")
    assert sorted(e["fuente"] for e in errores) == ["A", "B"]


def test_las_fuentes_desactivadas_no_se_piden(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidas: list[str] = []

    def get(url: str, **k: object) -> types.SimpleNamespace:
        pedidas.append(url)
        return types.SimpleNamespace(content=rss([("Aprobada vacuna contra dengue", 1)]))

    monkeypatch.setattr(comun, "get", get)
    cfg = {"fuentes": {"mundo": [{"nombre": "A", "url": "a"}, {"nombre": "B", "url": "b", "activa": False}]}}
    noticias.obtener_noticias(cfg)
    assert pedidas == ["a"]


def test_entradas_sin_titulo_o_sin_enlace_se_descartan(monkeypatch: pytest.MonkeyPatch) -> None:
    contenido = _feed(
        _item("", "https://x/1"),
        "<item><title>Sin enlace en esta noticia</title></item>",
        _item("Titular completo y válido", "https://x/3"),
    )
    preparar(monkeypatch, {"u": contenido})
    items, error = noticias._leer_feed({"nombre": "Medi", "url": "u"}, "mundo", 36)
    assert error is None
    assert [i["titulo"] for i in items] == ["Titular completo y válido"]


def test_una_noticia_sin_fecha_se_conserva(monkeypatch: pytest.MonkeyPatch) -> None:
    preparar(monkeypatch, {"u": _feed(_item("Titular sin fecha publicada"))})
    items, _ = noticias._leer_feed({"nombre": "Medi", "url": "u"}, "mundo", 36)
    assert len(items) == 1
    assert items[0]["ts"] is None


def test_agregador_separa_el_medio_del_titular(monkeypatch: pytest.MonkeyPatch) -> None:
    contenido = _feed(
        # con <source>: manda el medio declarado, no el sufijo
        _item("Cierra el museo por obras - Sufijo", "https://x/1", "<source>Diario Uno</source>"),
        # sin <source>: el medio es el sufijo tras el último " - "
        _item("Plan - de futuro del puerto - Diario Dos", "https://x/2"),
        # sin sufijo y sin <source>: se queda con el nombre de la fuente
        _item("Titular sin sufijo alguno", "https://x/3"),
    )
    preparar(monkeypatch, {"u": contenido})
    items, _ = noticias._leer_feed({"nombre": "Google", "url": "u", "agregador": True}, "mundo", 36)
    por_enlace = {i["enlace"]: i for i in items}
    assert por_enlace["https://x/1"]["titulo"] == "Cierra el museo por obras"
    assert por_enlace["https://x/1"]["medio"] == "Diario Uno"
    assert por_enlace["https://x/2"]["titulo"] == "Plan - de futuro del puerto"
    assert por_enlace["https://x/2"]["medio"] == "Diario Dos"
    assert por_enlace["https://x/3"]["medio"] == "Google"


def test_agregador_sin_sufijo_usa_el_medio_declarado(monkeypatch: pytest.MonkeyPatch) -> None:
    preparar(monkeypatch, {"u": _feed(_item("Titular sin sufijo alguno", extra="<source>Diario Uno</source>"))})
    items, _ = noticias._leer_feed({"nombre": "Google", "url": "u", "agregador": True}, "mundo", 36)
    assert items[0]["medio"] == "Diario Uno"


def test_el_resumen_se_limpia_y_se_descarta_si_repite_el_titular_o_es_agregador(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    contenido = _feed(
        _item(
            "Obras en la avenida principal",
            "https://x/1",
            "<description>&lt;p&gt;Cortes de tráfico &amp;amp; desvíos&lt;/p&gt;</description>",
        ),
        _item(
            "Titular repetido en el resumen",
            "https://x/2",
            "<description>Titular repetido en el resumen y más</description>",
        ),
    )
    preparar(monkeypatch, {"u": contenido})
    items, _ = noticias._leer_feed({"nombre": "Medi", "url": "u"}, "mundo", 36)
    por_enlace = {i["enlace"]: i for i in items}
    assert por_enlace["https://x/1"]["resumen"] == "Cortes de tráfico & desvíos"
    assert por_enlace["https://x/2"]["resumen"] == ""
    agregado, _ = noticias._leer_feed({"nombre": "G", "url": "u", "agregador": True}, "mundo", 36)
    assert all(i["resumen"] == "" for i in agregado)


def test_los_medios_excluidos_no_salen_aunque_vengan_de_un_agregador(monkeypatch: pytest.MonkeyPatch) -> None:
    contenido = _feed(
        _item("Cierra el museo por obras - Diario Malo", "https://x/1"),
        _item("Reabre la biblioteca central - Diario Bueno", "https://x/2"),
    )
    preparar(monkeypatch, {"u": contenido})
    cfg = {"medios_excluidos": ["diario malo"], "fuentes": {"mundo": [{"nombre": "G", "url": "u", "agregador": True}]}}
    salida, _ = noticias.obtener_noticias(cfg)
    assert [n["medio"] for n in salida["mundo"]] == ["Diario Bueno"]


def test_la_misma_noticia_de_varios_medios_se_agrupa_y_gana_el_medio_prioritario(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    contenido_a = _feed(_item("Cierre del aeropuerto central por niebla", "https://a/1"))
    contenido_b = _feed(_item("Niebla provoca cierre del aeropuerto central", "https://b/1"))
    preparar(monkeypatch, {"a": contenido_a, "b": contenido_b})
    cfg = {
        "prioridad_medios": ["Medio Neutro"],
        "fuentes": {"mundo": [{"nombre": "Medio Ruidoso", "url": "a"}, {"nombre": "Medio Neutro", "url": "b"}]},
    }
    salida, _ = noticias.obtener_noticias(cfg)
    assert len(salida["mundo"]) == 1
    nota = salida["mundo"][0]
    assert nota["medio"] == "Medio Neutro"
    assert nota["otros_medios"] == ["Medio Ruidoso"]
    assert len(nota["enlaces"]) == 2


def test_titulares_sin_palabras_significativas_no_forman_noticia() -> None:
    # Todas las palabras son cortas o de relleno: no hay con qué comparar
    items = [{"titulo": "Es la de el", "ts": 1.0, "medio": "A", "portada": False, "categoria": "mundo"}]
    assert noticias.agrupar(items) == []


def test_titulares_distintos_no_se_agrupan() -> None:
    base = {"ts": 1.0, "portada": False, "categoria": "mundo"}
    items = [
        {**base, "titulo": "Terremoto sacude Japón", "medio": "A"},
        {**base, "titulo": "Huelga ferroviaria paraliza Francia", "medio": "B"},
    ]
    assert len(noticias.agrupar(items)) == 2
