"""Tests del esquema de Ajustes (settings/esquema.py): un control por clave y validación al guardar."""

import json
from typing import Any

import pytest

from panel_diario import config, i18n
from panel_diario.catalog import interests
from panel_diario.sections import registry
from panel_diario.settings import esquema


def plantilla() -> dict:
    return config.cargar_config(config.EJEMPLO, escribir_migracion=False)


def _rutas(d: Any, prefijo: str = "") -> set[str]:
    """Las claves de un dict aplanadas con puntos; una lista es una hoja."""
    if not isinstance(d, dict) or not d:
        return {prefijo} if prefijo else set()
    return {r for k, v in d.items() for r in _rutas(v, f"{prefijo}.{k}" if prefijo else k)}


def _cubre(rutas_campos: set[str], ruta: str) -> bool:
    return any(ruta == c or ruta.startswith(c + ".") for c in rutas_campos)


# Claves que el usuario puede tener sin valor por defecto ni en la plantilla
SIN_DEFECTO = {"idioma", "secciones.orden", "secciones.ocultas"}


def test_cada_clave_de_config_tiene_su_control_en_ajustes() -> None:
    """Cada clave de los valores por defecto, de la plantilla y de las secciones tiene un
    control; la versión de formato es la única excepción."""
    campos = {r for c in esquema.todos_los_campos() for r in (c.ruta, *c.cubre)}
    claves = (_rutas(config.defaults()) | _rutas(plantilla()) | SIN_DEFECTO) - {"config_version"}
    sin_control = sorted(r for r in claves if not _cubre(campos, r))
    assert sin_control == []


def test_los_grupos_son_los_de_la_spec_y_cada_seccion_va_a_uno() -> None:
    assert esquema.GRUPOS[0] == "general" and esquema.GRUPOS[-1] == "avanzado"
    for s in registry.SECCIONES:
        assert s.grupo_ajustes in esquema.GRUPOS, s.id


def test_cada_campo_tiene_su_texto_en_los_tres_idiomas() -> None:
    for c in esquema.todos_los_campos():
        for idioma in i18n.IDIOMAS:
            assert i18n.existe(f"ajustes.campo.{c.ruta}", idioma), (c.ruta, idioma)
    for g in (*esquema.GRUPOS, *esquema.PASOS_GUIADOS):
        assert all(i18n.existe(f"ajustes.grupo.{g}", i) for i in i18n.IDIOMAS), g


def test_las_opciones_traducibles_tienen_su_texto() -> None:
    for c in esquema.todos_los_campos():
        for o in c.opciones() if c.opciones else []:
            assert "valor" in o and ("texto" in o or i18n.existe(o["clave"])), (c.ruta, o)
            assert i18n.existe(o.get("grupo_clave", "idioma.nombre")), (c.ruta, o)


def test_el_modo_guiado_empieza_por_el_idioma_con_grupos_que_existen() -> None:
    assert esquema.PASOS_GUIADOS[0] == "idioma"
    assert set(esquema.PASOS_GUIADOS[1:]) <= set(esquema.GRUPOS)


def test_el_esquema_se_puede_mandar_a_la_ventana() -> None:
    e = esquema.esquema()
    json.dumps(e)
    assert [g["id"] for g in e["grupos"]] == list(esquema.GRUPOS)
    assert e["campos_por_seccion"]["plans"][0] == "plans.activa"


# --- Validación al guardar ---


def test_la_plantilla_es_valida() -> None:
    cfg, errores = esquema.preparar({**plantilla(), "idioma": "ca"})
    assert errores == {}


@pytest.mark.parametrize(
    ("ruta", "valor", "clave"),
    [
        ("actualizar_minutos", 5, "ajustes.error.rango"),
        ("actualizar_minutos", "30", "ajustes.error.entero"),
        ("plans.radi_km", 1000, "ajustes.error.rango"),
        ("idioma", "fr", "ajustes.error.opcion"),
        ("ficha_escritorio.modo", "flotant", "ajustes.error.opcion"),
        ("agenda.ical_urls", ["http://insegura.example/x.ics"], "ajustes.error.ical_https"),
        ("acciones.valores", [{"simbolo": " "}], "mercados.valor_invalido"),
        ("acciones.del_dia", ["inventada"], "ajustes.error.opcion"),
        ("drawdown.seguidos", [{"simbolo": "^IBEX", "niveles": [{"caida": "x"}]}], "ajustes.error.nivel"),
    ],
)
def test_un_valor_erroneo_se_marca_en_su_campo(ruta: str, valor: Any, clave: str) -> None:
    cfg = {**plantilla(), "idioma": "ca"}
    esquema._poner(cfg, ruta, valor)
    _, errores = esquema.preparar(cfg)
    assert errores[ruta]["clave"] == clave


def test_un_dato_que_falta_no_impide_guardar() -> None:
    """La agenda sin calendario o los carburantes sin provincia quedan «por configurar»."""
    cfg = {**plantilla(), "idioma": "ca"}
    cfg["agenda"]["ical_urls"] = []
    cfg["carburants"] = {"activa": True, "provincia": ""}
    assert esquema.preparar(cfg)[1] == {}


def test_preparar_limpia_y_no_toca_la_original() -> None:
    cfg = {**plantilla(), "idioma": "ca"}
    cfg["agenda"]["ical_urls"] = [" webcal://cal.example.com/a.ics ", ""]
    cfg["etf"] = {"valores": [{"simbolo": " ejemplo.de ", "nombre": ""}], "del_dia": []}
    cfg["drawdown"]["seguidos"] = [{"simbolo": "EJEMPLO.DE"}, {"simbolo": "QUITADO.DE"}]
    cfg["esports"] = {"equips": [{"lliga": "soccer/esp.1", "id": 7, "nom": " Equip "}], "f1": True}
    original = json.dumps(cfg)
    limpia, errores = esquema.preparar(cfg)
    assert errores == {} and json.dumps(cfg) == original
    assert limpia["agenda"]["ical_urls"] == ["https://cal.example.com/a.ics"]
    assert limpia["etf"]["valores"] == [{"simbolo": "EJEMPLO.DE"}]
    assert limpia["drawdown"]["seguidos"] == [{"simbolo": "EJEMPLO.DE"}]  # el quitado de las listas, fuera
    assert limpia["esports"] == {
        "equips": [{"lliga": "soccer/esp.1", "id": "7", "nom": "Equip"}],
        "f1": True,
        "motogp": False,
    }


def test_grupo_de_una_seccion() -> None:
    assert esquema.grupo_de_seccion("carburants") == "casa"
    assert esquema.grupo_de_seccion("noexiste") == "general"


def test_los_intereses_de_planes_salen_agrupados_por_familia() -> None:
    # La rejilla pinta el nombre del grupo cada vez que cambia
    campo = next(c for c in esquema.todos_los_campos() if c.ruta == "plans.interessos")
    assert campo.opciones
    grupos = [o["grupo_clave"] for o in campo.opciones()]
    assert list(dict.fromkeys(grupos)) == [f"plans.familia.{f}" for f in interests.FAMILIES]
