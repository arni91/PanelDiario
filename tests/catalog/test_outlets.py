"""Tests del catálogo de medios (catalog/outlets.py)."""

import json
from pathlib import Path

from panel_diario.catalog import outlets

RAIZ = Path(__file__).resolve().parents[2]


def test_cada_medio_tiene_grupo_secciones_e_idioma_validos() -> None:
    for o in outlets.CATALOG:
        assert o.group in outlets.GROUPS, o.name
        assert o.feeds and set(o.feeds) <= set(outlets.SECTIONS), o.name
        assert all(url.startswith("https://") for url in o.feeds.values()), o.name
        assert o.language in ("ca", "es", "en", "fr"), o.name


def test_cada_grupo_es_de_un_bloque() -> None:
    assert all(g.block in outlets.BLOCKS for g in outlets.GROUPS.values())


def test_los_medios_de_un_tema_publican_ese_tema() -> None:
    """En «Per temes», Marca va a Esports y Xataka a Tecnologia: el grupo es la sección que publican."""
    for o in outlets.CATALOG:
        if outlets.GROUPS[o.group].block == "temes" and o.group != "cultura":
            assert o.group in o.feeds, o.name


def test_nombres_y_feeds_sin_repetir() -> None:
    nombres = [o.name for o in outlets.CATALOG]
    assert len(nombres) == len(set(nombres))
    urls = [url for o in outlets.CATALOG for url in o.feeds.values()]
    assert len(urls) == len(set(urls))


# Pestañas de tema de 6.3: de 3 a 5 medios cada una, contando las secciones de los
# generalistas (La Vanguardia, El País...); sus grupos propios pueden tener solo dos
TEMAS_6_3 = ("salut", "clima", "motor", "videojocs", "cinema", "musica", "viatges")


def test_variedad_en_cada_grupo_y_cada_seccion() -> None:
    for group in outlets.GROUPS:
        assert sum(o.group == group for o in outlets.CATALOG) >= (2 if group in TEMAS_6_3 else 4), group
    for section in outlets.SECTIONS:
        n = sum(section in o.feeds for o in outlets.CATALOG)
        assert 3 <= n <= 5 if section in TEMAS_6_3 else n >= 8, (section, n)


def test_las_pestanas_de_6_3_van_al_final_y_tienen_su_grupo() -> None:
    assert outlets.SECTIONS[-len(TEMAS_6_3) :] == TEMAS_6_3
    assert all(outlets.GROUPS[t].block == "temes" for t in TEMAS_6_3)


def test_un_medio_de_google_noticias_de_actualidad() -> None:
    # AP News no tiene RSS propio
    (fuente,) = outlets.sources_for("portades", ["AP News"])
    assert fuente["agregador"] is True and "site%3Aapnews.com" in fuente["url"]


def test_fuentes_de_una_seccion_en_el_orden_del_catalogo_y_con_idioma() -> None:
    fuentes = outlets.sources_for("esports", ["Marca", "Ara"])
    assert fuentes == [
        {"nombre": "Ara", "url": "https://www.ara.cat/rss/esports/", "idioma": "ca"},
        {"nombre": "Marca", "url": "https://e00-marca.uecdn.es/rss/portada.xml", "idioma": "es"},
    ]


def test_medio_sin_rss_se_lee_por_google_noticias_como_agregador() -> None:
    (fuente,) = outlets.sources_for("cultura", ["Time Out Barcelona"])
    assert fuente["agregador"] is True
    assert fuente["url"].startswith("https://news.google.com/rss/search?q=site%3Atimeout.cat")


def test_medio_sin_esa_seccion_o_seccion_desconocida() -> None:
    assert outlets.sources_for("esports", ["Politico Europe"]) == []
    assert outlets.sources_for("no-existe", ["Ara"]) == []


def test_buscar_un_medio_por_su_nombre() -> None:
    ara = outlets.find("Ara")
    assert ara is not None and ara.language == "ca"
    assert outlets.find("Arabia") is None


def test_la_plantilla_publica_solo_usa_feeds_del_catalogo() -> None:
    plantilla = json.loads((RAIZ / "config.example.json").read_text(encoding="utf-8"))
    urls = {url for o in outlets.CATALOG for url in o.feeds.values()}
    for tab, fuentes in plantilla["fuentes"].items():
        for fuente in fuentes:
            assert fuente.get("agregador") or fuente["url"] in urls, (tab, fuente["nombre"])


def test_seccion_ia_mira_un_mes_atras_y_marca_lo_oficial() -> None:
    """Los laboratorios publican pocas veces al mes: la sección IA lee hasta 30 días y sus anuncios
    llevan la etiqueta «Oficial» (los medios, no)."""
    fuentes = {f["nombre"]: f for f in outlets.sources_for("ia", ["Xataka", "OpenAI", "Anthropic"])}
    assert set(fuentes) == {"Xataka", "OpenAI", "Anthropic"}
    assert all(f["horas_max"] == outlets.PERIOD_HOURS for f in fuentes.values())
    assert fuentes["OpenAI"]["tema"] == fuentes["Anthropic"]["tema"] == "Oficial"
    assert "tema" not in fuentes["Xataka"]
    assert fuentes["Anthropic"]["agregador"] is True


def test_las_demas_secciones_no_cambian() -> None:
    assert outlets.sources_for("tecnologia", ["Xataka"]) == [
        {"nombre": "Xataka", "url": "https://www.xataka.com/feedburner.xml", "idioma": "es"}
    ]
