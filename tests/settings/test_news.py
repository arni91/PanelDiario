"""Tests de las noticias de Ajustes (settings/news.py)."""

import pytest

from panel_diario import i18n
from panel_diario.catalog import outlets
from panel_diario.settings import news

MEDIOS = {"medios": ["Ara", "El País", "Marca"]}


def _ids(cfg: dict) -> list[str]:
    return [p["id"] for p in cfg["pestanas"]]


# --- Caso normal -------------------------------------------------------------------


def test_una_pestana_por_seccion_con_el_feed_de_cada_medio() -> None:
    cfg = news.build(MEDIOS, {"seccions": ["esports", "portades", "politica"]})
    assert _ids(cfg) == ["portades", "politica", "esports"]  # en el orden de SECTIONS
    assert [f["nombre"] for f in cfg["fuentes"]["esports"]] == ["Ara", "El País", "Marca"]
    assert [f["nombre"] for f in cfg["fuentes"]["portades"]] == ["Ara", "El País"]  # Marca no tiene portada
    assert cfg["pestanas"][0] == {"id": "portades"}  # el nombre del catálogo no se guarda


def test_paso_de_secciones_saltado_solo_portades() -> None:
    assert _ids(news.build(MEDIOS, {})) == ["portades"]


def test_ya_no_hay_opcion_de_traducir() -> None:
    assert "traduccio" not in news.build(MEDIOS, {})
    assert "traduir" not in news.current_choices({"traduccio": {"activa": True}})


def test_medios_propios_van_a_portades() -> None:
    propio = {"nombre": "Diari X", "url": "https://diarix.example/feed"}
    cfg = news.build({"medios": [], "propios": [propio]}, {"seccions": ["portades", "cultura"]})
    assert _ids(cfg) == ["portades"] and cfg["fuentes"]["portades"] == [propio]


def test_temas_propios_con_google_noticias() -> None:
    cfg = news.build(MEDIOS, {"temes": ["energia solar"]})
    assert _ids(cfg) == ["portades", "tema1"]
    assert cfg["fuentes"]["tema1"][0]["url"] == (
        "https://news.google.com/rss/search?q=energia%20solar&hl=ca&gl=ES&ceid=ES:ca"
    )
    assert cfg["pestanas"][1]["nombre"] == "Energia solar"


# --- Errores ------------------------------------------------------------------------


def test_secciones_que_ningun_medio_publica_es_un_error() -> None:
    with pytest.raises(ValueError, match="ajustes.error.sin_pestanas"):
        news.build({"medios": ["Marca"]}, {"seccions": ["politica"]})


@pytest.mark.parametrize(
    "respuesta",
    [
        {"medios": ["Diari Inventat"]},
        {"medios": [], "propios": [{"nombre": "X", "url": "http://insegura.example/feed"}]},
        {"medios": [], "propios": [{"nombre": "", "url": "https://x.example/feed"}]},
    ],
)
def test_elecciones_no_validas_se_explican(respuesta: dict) -> None:
    with pytest.raises(ValueError):
        news.build(respuesta, {})


def test_tema_vacio_se_explica() -> None:
    with pytest.raises(ValueError, match="ajustes.error.tema_vacio"):
        news.build(MEDIOS, {"temes": ["  "]})


# --- Opciones y lo que ya hay configurado ----------------------------------------------


def test_grupos_con_todos_los_medios_del_catalogo() -> None:
    grupos = news.outlet_groups()
    assert [g["id"] for g in grupos] == list(outlets.GROUPS)
    assert sum(len(g["medios"]) for g in grupos) == len(outlets.CATALOG)
    ara = next(m for g in grupos for m in g["medios"] if m["nombre"] == "Ara")
    assert ara["idioma"] == "ca" and "portades" in ara["seccions"]


def test_cada_grupo_lleva_su_bloque_y_los_bloques_no_se_mezclan() -> None:
    bloques = [g["bloc"] for g in news.outlet_groups()]
    assert bloques[0] == "actualitat" and bloques[-1] == "temes"
    # Cada bloque sale seguido (Ajustes pone su título una sola vez) y en su orden
    assert [b for i, b in enumerate(bloques) if i == 0 or bloques[i - 1] != b] == list(outlets.BLOCKS)


def test_grupos_y_bloques_con_su_nombre_en_cada_idioma() -> None:
    for idioma in i18n.IDIOMAS:
        assert all(i18n.existe(f"medios.grupo.{g}", idioma) for g in outlets.GROUPS)
        assert all(i18n.existe(f"medios.bloque.{b}", idioma) for b in outlets.BLOCKS)
        assert all(i18n.existe(f"ajustes.lengua.{o.language}", idioma) for o in outlets.CATALOG)


def test_lo_configurado_se_recupera_tal_cual() -> None:
    respuesta = {"medios": ["Ara", "El País"], "propios": [{"nombre": "Diari X", "url": "https://diarix.example/feed"}]}
    secciones = {
        "seccions": ["portades", "cultura"],
        "temes": ["energia solar"],
    }
    elegido = news.current_choices(news.build(respuesta, secciones))
    assert elegido == {**respuesta, **secciones}


def test_config_sin_noticias() -> None:
    assert news.current_choices({}) == {
        "medios": [],
        "propios": [],
        "seccions": ["portades"],
        "temes": [],
    }


def test_pestana_ia_con_filtro_de_periodo() -> None:
    cfg = news.build({"medios": ["Xataka", "OpenAI"]}, {"seccions": ["ia"]})
    assert cfg["pestanas"] == [{"id": "ia", "filtro_periodo": True}]
    assert [f["nombre"] for f in cfg["fuentes"]["ia"]] == ["Xataka", "OpenAI"]


def test_la_etiqueta_oficial_no_se_lee_como_tema_propio() -> None:
    cfg = news.build({"medios": ["Anthropic"]}, {"seccions": ["ia"]})
    elegido = news.current_choices(cfg)
    assert elegido["medios"] == ["Anthropic"] and elegido["temes"] == []
    del cfg["medios_triats"]  # un config.json sin la lista guardada: se deduce de las fuentes
    assert news.current_choices(cfg)["medios"] == ["Anthropic"]
    assert news.current_choices(cfg)["temes"] == []


def test_las_pestanas_nuevas_no_aparecen_sin_elegirlas() -> None:
    # El País y La Vanguardia ganan Salut, Clima y Viatges, pero un config.json que
    # no las tenía, abierto y guardado otra vez en Ajustes, sigue con sus pestañas
    antes = news.build({"medios": ["El País", "La Vanguardia"]}, {"seccions": ["portades", "cultura"]})
    despues = news.build(*_dos_pasos(news.current_choices(antes)))
    assert _ids(despues) == _ids(antes) == ["portades", "cultura"]


def test_una_pestana_nueva_elegida_junta_especializados_y_generalistas() -> None:
    cfg = news.build({"medios": ["La Vanguardia", "Motorpasión", "Ara"]}, {"seccions": ["motor"]})
    assert _ids(cfg) == ["motor"]
    assert [f["nombre"] for f in cfg["fuentes"]["motor"]] == ["La Vanguardia", "Motorpasión"]


def _dos_pasos(elegido: dict) -> tuple[dict, dict]:
    return (
        {"medios": elegido["medios"], "propios": elegido["propios"]},
        {"seccions": elegido["seccions"], "temes": elegido["temes"]},
    )
