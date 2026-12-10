"""Esquema de la ventana de Ajustes: grupos, campos y validación al guardar.

Los campos de cada sección salen de su definición (sections/, `campos`); aquí solo los de los
grupos que no son de ninguna sección (General, Secciones y Avanzado). Ninguna otra parte enumera
claves de config.json para Ajustes.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

from panel_diario import config, i18n
from panel_diario.sections import registry
from panel_diario.sections.base import Campo
from panel_diario.settings import checks, sports
from panel_diario.settings.checks import Invalido

# Grupos del menú lateral, en su orden (sus nombres, en ui/i18n: ajustes.grupo.<id>)
GRUPOS = ("general", "secciones", "noticias", "agenda", "plans", "deportes", "mercados", "casa", "avisos", "avanzado")

# Modo guiado: las mismas pantallas, paso a paso; primero el idioma (solo su campo)
PASOS_GUIADOS = ("idioma", "general", "agenda", "casa", "plans", "deportes", "mercados", "noticias", "secciones")

# Listas de mercado: sus valores se limpian antes que los seguidos, que dependen de ellos
LISTAS_MERCADO = ("indices", "acciones", "etf", "cripto")


def _idiomas() -> list[dict]:
    # Cada idioma con su propio nombre (idioma.nombre de su fichero): se reconoce sin entenderlo
    return [{"valor": i, "texto": i18n.t("idioma.nombre", idioma=i)} for i in i18n.IDIOMAS]


def _modos_ficha() -> list[dict]:
    return [{"valor": m, "clave": f"ajustes.opcion.ficha.{m}"} for m in ("escritorio", "encima")]


def _apariencia(clave: str) -> Callable[[], list[dict]]:
    """Opciones de tema, acento o densidad. Las del acento llevan `muestra`: la ventana
    las pinta como muestras de color en vez de un desplegable."""

    def opciones() -> list[dict]:
        return [
            {"valor": v, "clave": f"ajustes.opcion.{clave}.{v}", **({"muestra": v} if clave == "acento" else {})}
            for v in config.APARIENCIA[clave]
        ]

    return opciones


CAMPOS_GENERALES: dict[str, tuple[Campo, ...]] = {
    "general": (
        Campo("idioma", "opcion", opciones=_idiomas),
        Campo("ubicacion", "widget:ciudad"),
        Campo("atajo_teclado", "texto"),
        Campo("ficha_escritorio.activa", "bool"),
        Campo("ficha_escritorio.modo", "opcion", opciones=_modos_ficha),
        Campo("actualizar_minutos", "entero", min=10, max=1440),
        Campo("tema", "opcion", opciones=_apariencia("tema")),
        Campo("acento", "opcion", opciones=_apariencia("acento")),
        Campo("densidad", "opcion", opciones=_apariencia("densidad")),
    ),
    "secciones": (Campo("secciones", "widget:orden", cubre=("secciones.orden", "secciones.ocultas")),),
    "avanzado": (),  # solo el botón «Obre config.json»
}


def campos_de(grupo: str) -> list[Campo]:
    """Los campos de un grupo: los generales y los de sus secciones, en el orden del registro."""
    propios = list(CAMPOS_GENERALES.get(grupo, ()))
    return propios + [c for s in registry.SECCIONES if s.grupo_ajustes == grupo for c in s.campos]


def todos_los_campos() -> list[Campo]:
    return [c for g in GRUPOS for c in campos_de(g)]


def _campo_json(c: Campo) -> dict:
    d: dict[str, Any] = {"ruta": c.ruta, "tipo": c.tipo}
    if c.min is not None:
        d["min"] = c.min
    if c.max is not None:
        d["max"] = c.max
    if c.opciones:
        d["opciones"] = c.opciones()
    return d


def esquema() -> dict:
    """Lo que necesita la ventana para pintarse: grupos con sus campos, pasos guiados y secciones."""
    return {
        "grupos": [{"id": g, "campos": [_campo_json(c) for c in campos_de(g)]} for g in GRUPOS],
        "pasos": list(PASOS_GUIADOS),
        "secciones": [{"id": s.id, "grupo": s.grupo_ajustes, "tarjeta": s.tarjeta} for s in registry.SECCIONES],
        "campos_por_seccion": {s.id: [c.ruta for c in s.campos] for s in registry.SECCIONES},
    }


# ---------------------------------------------------------------------------
# Validación al guardar
# ---------------------------------------------------------------------------


def _poner(cfg: dict, ruta: str, v: Any) -> None:
    *padres, ultima = ruta.split(".")
    d = cfg
    for p in padres:
        d = d.setdefault(p, {})
    d[ultima] = v


def _limpiar_ical(cfg: dict) -> None:
    urls = config.valor(cfg, "agenda.ical_urls") or []
    _poner(cfg, "agenda.ical_urls", [checks.https_ical(u) for u in urls if u and u.strip()])


def _limpiar_valores(lista: str) -> Callable[[dict], None]:
    def limpiar(cfg: dict) -> None:
        if isinstance(cfg.get(lista), dict) and "valores" in cfg[lista]:
            _poner(cfg, f"{lista}.valores", checks.valores(cfg[lista]["valores"]))

    return limpiar


def _limpiar_seguidos(cfg: dict) -> None:
    # Después de las listas: un valor que se ha quitado de todas deja de seguirse
    if "seguidos" in (cfg.get("drawdown") or {}):
        en_listas = {
            v["simbolo"].strip().upper()
            for lista in LISTAS_MERCADO
            for v in config.valor(cfg, f"{lista}.valores") or []
            if isinstance(v, dict) and isinstance(v.get("simbolo"), str)
        }
        _poner(cfg, "drawdown.seguidos", checks.seguidos(cfg["drawdown"]["seguidos"], en_listas))


def _limpiar_equipos(cfg: dict) -> None:
    if "esports" in cfg:
        cfg["esports"] = sports.build(cfg["esports"])["esports"]


def _limpiar_atajo(cfg: dict) -> None:
    atajo = str(cfg.get("atajo_teclado") or "").strip()
    cfg["atajo_teclado"] = atajo
    if not atajo:
        return
    try:
        import keyboard

        keyboard.parse_hotkey(atajo)
    except ImportError:
        return  # sin la librería no se puede comprobar: lo dirá el registro del atajo
    except Exception:  # noqa: BLE001  (keyboard lanza ValueError con teclas que no conoce)
        raise Invalido("ajustes.error.atajo") from None


# Claves que se limpian (y comprueban) antes de guardar; el error se marca en su campo
LIMPIEZAS: dict[str, Callable[[dict], None]] = {
    "atajo_teclado": _limpiar_atajo,
    "agenda.ical_urls": _limpiar_ical,
    **{f"{lista}.valores": _limpiar_valores(lista) for lista in LISTAS_MERCADO},
    "drawdown.seguidos": _limpiar_seguidos,
    "esports.equips": _limpiar_equipos,
}


def _rango(c: Campo, cfg: dict) -> dict | None:
    v = config.valor(cfg, c.ruta)
    if c.tipo == "entero":
        if isinstance(v, bool) or not isinstance(v, int):
            return {"clave": "ajustes.error.entero", "vars": {}}
        if (c.min is not None and v < c.min) or (c.max is not None and v > c.max):
            return {"clave": "ajustes.error.rango", "vars": {"min": c.min, "max": c.max}}
    if c.tipo == "opcion" and c.opciones and v not in {o["valor"] for o in c.opciones()}:
        if not (c.ruta == "carburants.provincia" and v == ""):  # sin provincia: «por configurar»
            return {"clave": "ajustes.error.opcion", "vars": {}}
    if c.tipo == "lista" and c.opciones and any(x not in {o["valor"] for o in c.opciones()} for x in v or []):
        return {"clave": "ajustes.error.opcion", "vars": {}}
    return None


def preparar(nueva: dict) -> tuple[dict, dict[str, dict]]:
    """(config limpia, errores {ruta: {"clave", "vars"}}). Con errores no se guarda nada.

    Errores: los rangos y opciones de los campos, las limpiezas y el `validar` de cada sección
    (solo los de valor erróneo: los «.sin_<algo>» dejan la sección por configurar, sin bloquear).
    """
    cfg = copy.deepcopy(nueva)
    errores: dict[str, dict] = {}
    for ruta, limpiar in LIMPIEZAS.items():
        try:
            limpiar(cfg)
        except Invalido as ex:
            errores[ruta] = ex.como_dict()
    for c in todos_los_campos():
        if c.ruta not in errores and (e := _rango(c, cfg)):
            errores[c.ruta] = e
    for s in registry.SECCIONES:
        malas = [k for k in s.validar(cfg) if ".sin_" not in k]
        if malas and s.campos and s.campos[0].ruta not in errores:
            errores[s.campos[0].ruta] = {"clave": malas[0], "vars": {}}
    return cfg, errores


def grupo_de_seccion(id_seccion: str) -> str:
    """El grupo de Ajustes de una sección (para el aviso «N per configurar» del panel)."""
    s = registry.por_id().get(id_seccion)
    return s.grupo_ajustes if s and s.grupo_ajustes in GRUPOS else "general"
