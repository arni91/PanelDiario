"""Textos de la interfaz en tres idiomas."""

import re
from pathlib import Path

import pytest

from panel_diario import config, i18n
from panel_diario.catalog import fuel, interests, markets, outlets, sports
from panel_diario.desktop import win32
from panel_diario.sources import aire, tiempo

SECCIONES = Path(__file__).resolve().parents[1] / "src" / "panel_diario" / "sections"
VARIABLE = re.compile(r"\{(\w+)\}")


def test_los_tres_idiomas_tienen_las_mismas_claves_sin_vacios() -> None:
    ca = i18n.textos("ca")
    for idioma in ("es", "en"):
        assert set(i18n.textos(idioma)) == set(ca), idioma
    for idioma in i18n.IDIOMAS:
        assert all(v.strip() for v in i18n.textos(idioma).values()), idioma


@pytest.mark.parametrize("clave", sorted(i18n.textos("ca")))
def test_cada_clave_tiene_las_mismas_variables(clave: str) -> None:
    variables = {idioma: set(VARIABLE.findall(i18n.textos(idioma)[clave])) for idioma in i18n.IDIOMAS}
    assert variables["es"] == variables["ca"] == variables["en"]


def test_plurales_completos() -> None:
    claves = set(i18n.textos("ca"))
    for c in claves:
        if c.endswith("_one"):
            assert c.removesuffix("_one") + "_other" in claves
        if c.endswith("_other"):
            assert c.removesuffix("_other") + "_one" in claves


def test_t_sustituye_variables_y_elige_el_plural() -> None:
    assert i18n.t("pie.por_configurar", n=1) == "1 secció per configurar"
    assert i18n.t("pie.por_configurar", n=3, idioma="es") == "3 secciones por configurar"
    assert i18n.t("fecha.hace_min", n=5, idioma="en") == "5 min ago"
    # Llaves literales que no son variables (como «{ ... }») se quedan
    assert "{ ... }" in i18n.t("config.no_es_objeto")
    assert i18n.t("no.existe") == "no.existe"


def test_cambiar_a_un_idioma_que_no_hay_deja_el_ingles() -> None:
    i18n.cambiar("fr")
    assert i18n.idioma() == "en"


@pytest.mark.parametrize(("windows", "esperado"), [("ca", "ca"), ("es", "es"), ("en", "en"), ("", "en")])
def test_por_defecto_el_de_windows_o_ingles(monkeypatch: pytest.MonkeyPatch, windows: str, esperado: str) -> None:
    monkeypatch.undo()  # sin el «catalán fijo» de conftest.py
    monkeypatch.setattr(win32, "idioma_windows", lambda: windows)
    assert i18n.por_defecto() == esperado
    assert i18n.idioma_de({}) == esperado  # sin «idioma» en config.json (primera vez)
    assert i18n.idioma_de({"idioma": "es"}) == "es"
    assert i18n.idioma_de({"idioma": "fr"}) == esperado


def test_idioma_de_windows_es_uno_conocido_o_ninguno() -> None:
    assert win32.idioma_windows() in ("ca", "es", "en", "")


def test_error_de_config_en_su_idioma(tmp_path: Path) -> None:
    with pytest.raises(config.ConfigError, match="no existe"):
        config.aplicar_zona_horaria({"idioma": "es", "ubicacion": {"zona_horaria": "Europa/Inventada"}})
    with pytest.raises(config.ConfigError, match="does not exist"):
        config.aplicar_zona_horaria({"idioma": "en", "ubicacion": {"zona_horaria": "Europa/Inventada"}})


# --- Cada id de los catálogos y cada error de validación tiene su texto -------------------

CLAVES_DE_CATALOGO = [
    *(f"pestanas.{s}" for s in outlets.SECTIONS),
    *(f"mercados.del_dia.{i}" for ids in markets.DEL_DIA.values() for i in ids),
    *(f"mercados.grupo.{v.grupo}" for valores in markets.CATALOGO.values() for v in valores),
    *(f"mercados.titulo.{lista}" for lista in markets.CATALOGO),
    *(f"esports.deporte.{s}" for s in sports.SPORTS),
    *(f"plans.interes.{i}" for i in interests.INTERESTS),
    *(f"plans.familia.{f}" for f in interests.FAMILIES),
    *(f"carburants.producto.{p.id}" for p in fuel.PRODUCTS),
    *(f"aire.tipo.{p}" for p in aire.POLLENS),
    *(f"aire.nivel.{n}" for n in range(len(aire.AQI_LEVELS))),
    *(f"aire.pollen_nivel.{n}" for n in range(1, len(aire.POLLEN_LEVELS))),
    *(f"tiempo.codigo.{c}" for c in tiempo.WMO),
    *(f"avisos.tipo.{n}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13)),  # los de MeteoAlarm (sin el 11)
    *(f"avisos.nivel.{n}" for n in ("amarillo", "naranja", "rojo")),
    *(f"fecha.dia.{n}" for n in range(7)),
]


@pytest.mark.parametrize("clave", CLAVES_DE_CATALOGO)
def test_catalogo_con_texto(clave: str) -> None:
    assert i18n.existe(clave)


def test_errores_de_validacion_con_texto() -> None:
    claves = re.findall(
        r'(?:\[|append\()"([a-z_]+\.[a-z_]+)"', "".join(p.read_text(encoding="utf-8") for p in SECCIONES.glob("*.py"))
    )
    assert len(claves) >= 11
    assert [c for c in claves if not i18n.existe(c)] == []


def test_texto_del_tiempo_en_el_idioma_elegido() -> None:
    i18n.cambiar("es")
    assert tiempo.texto(61) == "Lluvia débil"
    i18n.cambiar("en")
    assert tiempo.texto(0) == "Clear sky"


def test_cada_seccion_tiene_su_nombre_para_el_pie() -> None:
    from panel_diario.sections import registry

    assert [s.id for s in registry.SECCIONES if not i18n.existe(f"seccion.{s.id}")] == []


# --- Cambio de idioma sin reiniciar ------------------------------------------------------


class IconoFalso:
    def __init__(self) -> None:
        self.menu: object = None
        self.actualizado = 0
        self.title = ""
        self.icon: object = None

    def update_menu(self) -> None:
        self.actualizado += 1


def test_el_menu_de_la_bandeja_se_rehace_en_el_idioma_nuevo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from panel_diario import state
    from panel_diario.desktop import bandeja

    monkeypatch.setattr(state, "CACHE", tmp_path / "cache.json")
    estado = state.Estado()
    estado.datos["secciones"]["tiempo"] = {"lugar": "Lloc", "temp": 12, "codigo": 61}
    icono = IconoFalso()
    ref = {"icono": icono, "menu": lambda: [i18n.t("bandeja.abrir"), i18n.t("bandeja.salir")]}
    i18n.cambiar("en")
    bandeja.rehacer_menu(estado, ref)
    assert icono.menu == ["Open the panel", "Quit"] and icono.actualizado == 1
    assert icono.title == "Lloc: 12° · Light rain"


def test_panel_y_ficha_saben_el_idioma_y_piden_sus_textos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from panel_diario import app, state

    monkeypatch.setattr(state, "CACHE", tmp_path / "cache.json")
    api = app.Api(state.Estado(), {}, {})
    ficha = app.ApiFicha(api._estado, api, [0, 0])
    i18n.cambiar("es")
    assert api.obtener()["idioma"] == "es" and ficha.mini()["idioma"] == "es"
    textos = ficha.textos()
    assert textos["idioma"] == "es" and textos["textos"]["pie.todo_en_orden"] == "Todo en orden"


UI_DIR = Path(i18n.__file__).resolve().parent / "ui"


def test_las_claves_fijas_de_la_interfaz_y_de_ajustes_existen() -> None:
    """t("clave") con la clave escrita entera, data-t / data-t-title del HTML e Invalido("clave") de
    Ajustes: todas en los tres idiomas (las que se componen, p. ej. "seccion." + id, tienen su test)."""
    js = "".join(p.read_text(encoding="utf-8") for p in UI_DIR.rglob("*.js"))
    html = "".join(p.read_text(encoding="utf-8") for p in UI_DIR.rglob("*.html"))
    py = "".join(p.read_text(encoding="utf-8") for p in (UI_DIR.parent / "settings").glob("*.py"))
    claves = set(re.findall(r'\bt\(\s*"([a-z_]+(?:\.[a-z_0-9]+)+)"', js))
    claves |= set(re.findall(r'data-t(?:-title)?="([a-z_.0-9]+)"', html))
    claves |= set(re.findall(r'Invalido\(\s*"([a-z_.]+)"', py))
    assert len(claves) > 100
    for idioma in i18n.IDIOMAS:
        faltan = [k for k in claves if not (i18n.existe(k, idioma) or i18n.existe(k + "_one", idioma))]
        assert sorted(faltan) == [], idioma
