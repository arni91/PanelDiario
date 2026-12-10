"""Tests de la carga de config.json (config.cargar_config): el panel falla pronto y con un mensaje claro.

También comprueba que la plantilla pública config.example.json se puede leer.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from panel_diario import config
from panel_diario import config_migrations as mig
from panel_diario.sources import comun

RAIZ = Path(__file__).resolve().parent.parent
FIXTURE_5X = RAIZ / "tests" / "fixtures" / "config_5x.json"


def test_config_correcta(tmp_path: Path) -> None:
    ruta = tmp_path / "config.json"
    ruta.write_text('{"config_version": 4, "ubicacion": {"nombre": "Girona"}}', encoding="utf-8")
    assert config.cargar_config(ruta) == {"config_version": 4, "ubicacion": {"nombre": "Girona"}}


def test_sin_config_explica_que_hacer(tmp_path: Path) -> None:
    with pytest.raises(config.ConfigError, match="instalar.bat"):
        config.cargar_config(tmp_path / "config.json")


def test_config_mal_escrita_dice_la_linea(tmp_path: Path) -> None:
    ruta = tmp_path / "config.json"
    ruta.write_text('{\n  "a": 1,\n  "b": 2,\n}', encoding="utf-8")  # coma de más al final
    with pytest.raises(config.ConfigError, match="línia 4"):
        config.cargar_config(ruta)


def test_config_que_no_es_un_objeto(tmp_path: Path) -> None:
    ruta = tmp_path / "config.json"
    ruta.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(config.ConfigError, match="objecte"):
        config.cargar_config(ruta)


def test_la_plantilla_publica_se_puede_cargar() -> None:
    antes = config.EJEMPLO.read_bytes()
    cfg = config.cargar_config(RAIZ / "config.example.json")
    # Cargarla nunca la reescribe (aunque haya que migrarla) ni deja copias junto a ella
    assert config.EJEMPLO.read_bytes() == antes
    assert not list(config.EJEMPLO.parent.glob("config.example.json.*"))
    # Cada pestaña tiene sus fuentes, no hay ninguna clave rellenada ni gustos personales
    assert {p["id"] for p in cfg["pestanas"]} == set(cfg["fuentes"])
    assert cfg["agenda"]["ical_urls"] == []
    assert cfg["esports"] == {"equips": [], "f1": False, "motogp": False}


def test_zona_horaria_de_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "TZ", comun.TZ)  # se restaura al acabar el test
    config.aplicar_zona_horaria({"ubicacion": {"zona_horaria": "America/Mexico_City"}})
    assert str(comun.TZ) == "America/Mexico_City"


def test_sin_zona_horaria_se_queda_la_de_por_defecto(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "TZ", comun.TZ)
    config.aplicar_zona_horaria({"ubicacion": {}})
    assert str(comun.TZ) == "Europe/Madrid"


def test_zona_horaria_desconocida_explica_el_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comun, "TZ", comun.TZ)
    with pytest.raises(config.ConfigError, match="Marte/Olimpo"):
        config.aplicar_zona_horaria({"ubicacion": {"zona_horaria": "Marte/Olimpo"}})


# --- Versión de formato y migraciones -------------------------------


def _paso_1_a_2(cfg: dict) -> dict:
    cfg.pop("vieja", None)
    cfg["nueva"] = True
    return cfg


def _paso_2_a_3(cfg: dict) -> dict:
    cfg["tercera"] = cfg["nueva"]
    return cfg


PASOS: dict[int, mig.Migracion] = {1: _paso_1_a_2, 2: _paso_2_a_3}


def test_sin_config_version_es_la_1() -> None:
    assert mig.version_de({}) == 1 and mig.version_de({"config_version": 3}) == 3


@pytest.mark.parametrize("valor", ["2", 0, -1, 1.5, True, None])
def test_config_version_invalida(valor: object) -> None:
    with pytest.raises(mig.VersionInvalida):
        mig.version_de({"config_version": valor})


def test_migra_paso_a_paso_y_conserva_lo_que_no_conoce() -> None:
    original = {"vieja": 1, "desconocida": {"x": [1, 2]}}
    nuevo = mig.migrar(original, hasta=3, migraciones=PASOS)
    assert nuevo == {"desconocida": {"x": [1, 2]}, "nueva": True, "tercera": True, "config_version": 3}
    assert original == {"vieja": 1, "desconocida": {"x": [1, 2]}}  # el original no se toca


def test_migrar_desde_una_version_intermedia() -> None:
    assert mig.migrar({"config_version": 2, "nueva": 5}, hasta=3, migraciones=PASOS)["tercera"] == 5


def test_ya_en_la_version_actual_no_cambia() -> None:
    cfg = {"config_version": 3, "a": 1}
    assert mig.migrar(cfg, hasta=3, migraciones=PASOS) == cfg


def _con_pasos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mig, "MIGRACIONES", PASOS)
    monkeypatch.setattr(mig, "VERSION_FORMATO", 3)


def test_cargar_migra_guarda_copia_y_escribe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _con_pasos(monkeypatch)
    ruta = tmp_path / "config.json"
    ruta.write_text('{"vieja": 1, "propia": "x"}', encoding="utf-8")
    cfg = config.cargar_config(ruta)
    assert cfg["config_version"] == 3 and cfg["propia"] == "x"
    assert (tmp_path / "config.json.v1.bak").read_text(encoding="utf-8") == '{"vieja": 1, "propia": "x"}'
    assert json.loads(ruta.read_text(encoding="utf-8")) == cfg


def test_la_copia_de_la_migracion_no_se_pisa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _con_pasos(monkeypatch)
    ruta = tmp_path / "config.json"
    (tmp_path / "config.json.v1.bak").write_text("primera", encoding="utf-8")
    ruta.write_text('{"vieja": 2}', encoding="utf-8")
    config.cargar_config(ruta)
    assert (tmp_path / "config.json.v1.bak").read_text(encoding="utf-8") == "primera"


def test_la_plantilla_se_migra_solo_en_memoria(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _con_pasos(monkeypatch)
    ruta = tmp_path / "config.example.json"
    ruta.write_text('{"vieja": 1}', encoding="utf-8")
    assert config.cargar_config(ruta, escribir_migracion=False)["config_version"] == 3
    assert ruta.read_text(encoding="utf-8") == '{"vieja": 1}'
    assert list(tmp_path.iterdir()) == [ruta]


def test_version_futura_no_se_modifica(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _con_pasos(monkeypatch)
    ruta = tmp_path / "config.json"
    ruta.write_text('{"config_version": 9, "a": 1}', encoding="utf-8")
    cfg = config.cargar_config(ruta)
    assert cfg == {"config_version": 9, "a": 1} and config.es_de_version_futura(cfg)
    assert ruta.read_text(encoding="utf-8") == '{"config_version": 9, "a": 1}'
    assert list(tmp_path.iterdir()) == [ruta]


def test_config_version_invalida_explica_el_error(tmp_path: Path) -> None:
    ruta = tmp_path / "config.json"
    ruta.write_text('{"config_version": "dos"}', encoding="utf-8")
    with pytest.raises(config.ConfigError, match="config_version"):
        config.cargar_config(ruta)


def test_el_config_5x_migra_a_6_sin_perder_datos(tmp_path: Path) -> None:
    """Con un config.json de 5.x inventado."""
    original = json.loads(FIXTURE_5X.read_text(encoding="utf-8"))
    ruta = tmp_path / "config.json"
    ruta.write_text(FIXTURE_5X.read_text(encoding="utf-8"), encoding="utf-8")
    cfg = config.cargar_config(ruta)
    assert cfg["config_version"] == mig.VERSION_FORMATO == 4
    assert "traduccio" not in cfg and cfg["idioma"] == "ca"  # catalán aunque Windows esté en otro
    # El orden de 5.x, con las listas de mercado de 6.1 en el sitio de «Borsa» y
    # sin las caídas, que desde 6.3 salen dentro de su lista
    i = mig.ORDEN_5X.index("borsa")
    orden = [*mig.ORDEN_5X[:i], *mig.LISTAS_61, *mig.ORDEN_5X[i + 1 :]]
    orden.remove("drawdown")
    assert cfg["secciones"] == {"orden": orden, "ocultas": []}
    # Mercados de 5.x: la lista del día a Acciones y el ETF de las caídas a ETF, seguido con sus niveles
    assert cfg["acciones"]["del_dia"] == original["borsa"]["moviments"]
    dd = original["drawdown"]
    assert cfg["etf"]["valores"] == [{"simbolo": dd["ticker"], "nombre": dd["nombre"]}]
    assert cfg["drawdown"] == {
        "seguidos": [{"simbolo": dd["ticker"], "niveles": dd["niveles"]}],
        "actualizar_minutos": dd["actualizar_minutos"],
        "recalcular_dias": dd["recalcular_dias"],
    }
    assert all("nombre" not in p for p in cfg["pestanas"])  # todas eran del catálogo y sin renombrar
    assert [p["id"] for p in cfg["pestanas"]] == [p["id"] for p in original["pestanas"]]
    # Lo demás, tal cual (también lo que la migración no conoce)
    cambiadas = {"traduccio", "idioma", "secciones", "pestanas", "config_version", "borsa", "drawdown", *mig.LISTAS_61}
    assert {k: v for k, v in cfg.items() if k not in cambiadas} == {
        k: v for k, v in original.items() if k not in cambiadas
    }
    assert json.loads((tmp_path / "config.json.v1.bak").read_text(encoding="utf-8")) == original


@pytest.mark.parametrize("fin_de_linea", [b"\n", b"\r\n"])
def test_la_copia_de_la_migracion_es_identica_byte_a_byte(tmp_path: Path, fin_de_linea: bytes) -> None:
    """Para volver a 5.10.2 se copia config.json.v1.bak sobre config.json: tiene que ser el original
    exacto (en Windows, escribir en modo texto cambiaba los saltos de línea)."""
    original = FIXTURE_5X.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", fin_de_linea)
    ruta = tmp_path / "config.json"
    ruta.write_bytes(original)
    config.cargar_config(ruta)
    assert (tmp_path / "config.json.v1.bak").read_bytes() == original


def test_las_pestanas_renombradas_y_las_propias_conservan_su_nombre() -> None:
    cfg = mig.migrar(
        {
            "pestanas": [
                {"id": "portades", "nombre": "Portades"},
                {"id": "cultura", "nombre": "Cultura i oci"},
                {"id": "tema1", "nombre": "Robòtica"},
                {"id": "ia", "nombre": "IA", "filtro_periodo": True},
            ]
        }
    )
    assert cfg["pestanas"] == [
        {"id": "portades"},
        {"id": "cultura", "nombre": "Cultura i oci"},
        {"id": "tema1", "nombre": "Robòtica"},
        {"id": "ia", "filtro_periodo": True},
    ]


def test_la_migracion_no_pisa_lo_que_ya_estaba() -> None:
    cfg = mig.migrar({"idioma": "es", "secciones": {"orden": ["noticias"], "ocultas": ["borsa"]}}, hasta=2)
    assert cfg["idioma"] == "es" and cfg["secciones"] == {"orden": ["noticias"], "ocultas": ["borsa"]}


def test_la_plantilla_ya_es_de_6_y_sin_idioma() -> None:
    """Si la plantilla se migrara, tendría «ca» y la primera vez no saldría el idioma de Windows."""
    plantilla = json.loads(config.EJEMPLO.read_text(encoding="utf-8"))
    assert plantilla["config_version"] == mig.VERSION_FORMATO and "idioma" not in plantilla


# --- Valores por defecto --------------------------------------------------------------


def test_valor_usa_el_de_config_o_el_de_por_defecto() -> None:
    cfg = {"actualizar_minutos": 45, "ficha_escritorio": {"activa": False}}
    assert config.valor(cfg, "actualizar_minutos") == 45
    assert config.valor(cfg, "ficha_escritorio.activa") is False
    assert config.valor(cfg, "ficha_escritorio.modo") == "escritorio"
    assert config.valor({}, "atajo_teclado") == "ctrl+alt+n"
    assert config.valor({}, "no.existe") is None


def test_defaults_es_una_copia() -> None:
    config.defaults()["ficha_escritorio"]["modo"] = "otro"
    assert config.valor({}, "ficha_escritorio.modo") == "escritorio"


# --- Ficheros del traductor ------------------------------------------------


def test_borra_los_ficheros_del_traductor(tmp_path: Path) -> None:
    for nombre in config.OBSOLETOS:
        (tmp_path / nombre).write_text("{}", encoding="utf-8")
    (tmp_path / "cache.json").write_text("{}", encoding="utf-8")
    config.borrar_ficheros_obsoletos(tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == ["cache.json"]


def test_sin_ficheros_del_traductor_no_pasa_nada(tmp_path: Path) -> None:
    config.borrar_ficheros_obsoletos(tmp_path)


def test_si_no_se_pueden_borrar_sigue_sin_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "traduccions.json").write_text("{}", encoding="utf-8")

    def bloqueado(self: Path, missing_ok: bool = False) -> None:
        raise PermissionError("en uso por otro proceso")

    monkeypatch.setattr(Path, "unlink", bloqueado)
    config.borrar_ficheros_obsoletos(tmp_path)  # no lanza


# --- Migración 2 -> 3 (6.1) ----------------------------------------------------

CONFIG_60 = {
    "config_version": 2,
    "borsa": {"indexs": ["^IBEX", "BTC-USD", "GC=F"], "moviments": ["day_gainers", "most_actives"]},
    "drawdown": {
        "ticker": "VWCE.DE",
        "nombre": "El meu ETF",
        "niveles": [{"caida": -15, "extra_pct": 80}],
        "actualizar_minutos": 45,
        "recalcular_dias": 3,
    },
    "secciones": {"orden": ["avisos", "borsa", "drawdown", "noticias"], "ocultas": []},
    "propia": {"x": 1},
}


def test_borsa_se_reparte_en_las_listas_de_mercado() -> None:
    cfg = mig.migrar(CONFIG_60, hasta=3)
    assert cfg["config_version"] == 3 and "borsa" not in cfg
    assert cfg["indices"] == {"valores": [{"simbolo": "^IBEX"}, {"simbolo": "GC=F"}]}
    assert cfg["cripto"] == {"valores": [{"simbolo": "BTC-USD"}]}  # mismo símbolo: mismo precio en USD
    assert cfg["acciones"] == {"valores": [], "del_dia": ["day_gainers", "most_actives"]}
    assert cfg["etf"] == {"valores": [{"simbolo": "VWCE.DE", "nombre": "El meu ETF"}], "del_dia": []}
    assert cfg["drawdown"] == {
        "seguidos": [{"simbolo": "VWCE.DE", "niveles": [{"caida": -15, "extra_pct": 80}]}],
        "actualizar_minutos": 45,
        "recalcular_dias": 3,
    }
    assert cfg["secciones"]["orden"] == ["avisos", "indices", "acciones", "etf", "cripto", "drawdown", "noticias"]
    assert cfg["propia"] == {"x": 1}


def test_borsa_oculta_deja_ocultas_las_cuatro_listas() -> None:
    cfg = mig.migrar({**CONFIG_60, "secciones": {"orden": ["borsa"], "ocultas": ["borsa", "llum"]}}, hasta=3)
    assert cfg["secciones"]["ocultas"] == ["llum", "indices", "acciones", "etf", "cripto"]


def test_sin_etf_ni_borsa_las_listas_quedan_vacias() -> None:
    cfg = mig.migrar({"config_version": 2, "drawdown": {"ticker": "", "nombre": ""}})
    assert cfg["etf"]["valores"] == [] and cfg["cripto"]["valores"] == [] and cfg["indices"]["valores"] == []
    assert cfg["drawdown"] == {"seguidos": []}
    # Sin niveles propios, el seguido usa los de por defecto
    cfg = mig.migrar({"config_version": 2, "drawdown": {"ticker": "EUNL.DE"}})
    assert cfg["drawdown"]["seguidos"] == [{"simbolo": "EUNL.DE"}]


def test_cripto_gana_listas_del_dia_vacias_sin_migrar() -> None:
    # Clave nueva con valor por defecto; un config.json sin ella sigue valiendo
    assert config.defaults()["cripto"]["del_dia"] == []
    assert config.valor({"cripto": {"valores": []}}, "cripto.del_dia") == []


# --- Migración 3 -> 4 (6.3) ----------------------------------------------------

CONFIG_62: dict[str, Any] = {
    "config_version": 3,
    "etf": {"valores": [{"simbolo": "VWCE.DE"}], "del_dia": []},
    "drawdown": {"seguidos": [{"simbolo": "VWCE.DE", "niveles": [{"caida": -15, "extra_pct": 80}]}],
                 "actualizar_minutos": 45, "recalcular_dias": 3},
    "secciones": {"orden": ["avisos", "etf", "drawdown", "noticias"], "ocultas": ["drawdown", "llum"]},
    "propia": {"x": 1},
}  # fmt: skip


def test_las_caidas_salen_del_orden_y_de_las_ocultas() -> None:
    cfg = mig.migrar(CONFIG_62)
    assert cfg["config_version"] == 4
    assert cfg["secciones"] == {"orden": ["avisos", "etf", "noticias"], "ocultas": ["llum"]}
    assert {k: v for k, v in cfg.items() if k not in ("secciones", "config_version")} == {
        k: v for k, v in CONFIG_62.items() if k not in ("secciones", "config_version")
    }  # los seguidos, sus niveles y los intervalos, igual


def test_sin_caidas_en_el_orden_solo_sube_el_formato() -> None:
    sin = {**CONFIG_62, "secciones": {"orden": ["avisos"], "ocultas": []}}
    assert mig.migrar(sin) == {**sin, "config_version": 4}
    assert mig.migrar({"config_version": 3}) == {"config_version": 4}


def test_de_6_0_a_6_3_en_cadena() -> None:
    cfg = mig.migrar(CONFIG_60)
    assert cfg["config_version"] == 4
    assert cfg["secciones"]["orden"] == ["avisos", "indices", "acciones", "etf", "cripto", "noticias"]
    assert cfg["drawdown"]["seguidos"] == [{"simbolo": "VWCE.DE", "niveles": [{"caida": -15, "extra_pct": 80}]}]


def test_un_config_3_se_abre_como_4_con_copia(tmp_path: Path) -> None:
    ruta = tmp_path / "config.json"
    ruta.write_text(json.dumps(CONFIG_62), encoding="utf-8")
    cfg = config.cargar_config(ruta)
    assert cfg["config_version"] == 4 and "drawdown" not in cfg["secciones"]["orden"]
    assert cfg["drawdown"]["seguidos"] == CONFIG_62["drawdown"]["seguidos"]
    copias = list(tmp_path.glob("config.json.v3*.bak"))
    assert len(copias) == 1 and json.loads(copias[0].read_text(encoding="utf-8")) == CONFIG_62
