"""Migraciones de config.json: cada una pasa de la versión de formato N a la N+1.

Son funciones puras: reciben una copia y solo cambian lo suyo; las claves que no conocen se
conservan. Un config.json sin "config_version" es de 5.x: versión 1.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping

Migracion = Callable[[dict], dict]

CLAVE_VERSION = "config_version"

# --- 1 -> 2 (6.0) ---------------------------------------------------
# Lo de 5.x va escrito aquí, no leído del registro ni de ui/i18n: una migración no cambia aunque
# cambien después las secciones o los textos.

# Orden de las secciones en el panel de 5.x
ORDEN_5X = (
    "avisos",
    "tiempo",
    "aire",
    "agenda",
    "plans",
    "llum",
    "carburants",
    "borsa",
    "drawdown",
    "esports",
    "noticias",
)
# Nombre que 5.x guardaba en cada pestaña del catálogo (siempre en catalán)
PESTANAS_5X = {
    "portades": "Portades",
    "politica": "Política",
    "economia": "Economia",
    "internacional": "Internacional",
    "cultura": "Cultura",
    "tecnologia": "Tecnologia",
    "ia": "IA",
    "ciencia": "Ciència",
    "esports": "Esports",
}


def _v1_a_v2(cfg: dict) -> dict:
    """5.x -> 6.0: sin traducción; en catalán (el que ya ve el usuario, aunque Windows esté en otro);
    las pestañas del catálogo sin su nombre (sale en el idioma elegido) salvo las renombradas; y el
    orden y la visibilidad de las secciones, los de 5.x (todas, en su orden)."""
    cfg.pop("traduccio", None)
    cfg.setdefault("idioma", "ca")
    for p in cfg.get("pestanas") or []:
        if isinstance(p, dict) and str(p.get("nombre", "")).strip() == PESTANAS_5X.get(str(p.get("id"))):
            del p["nombre"]
    cfg.setdefault("secciones", {"orden": list(ORDEN_5X), "ocultas": []})
    return cfg


# --- 2 -> 3 (6.1) ------------------------------------------------------------
# «Borsa» se reparte en las listas de mercado y el seguimiento de caídas pasa a varios valores.

LISTAS_61 = ("indices", "acciones", "etf", "cripto")


def _es_cripto_60(simbolo: str) -> bool:
    """En el catálogo de 6.0, la única cripto de los índices era BTC-USD; a mano, cualquier par así."""
    return simbolo.endswith(("-USD", "-EUR"))


def _v2_a_v3(cfg: dict) -> dict:
    """6.0 -> 6.1: los índices de «Borsa» a Índices (y las cripto, con el mismo símbolo, a Cripto),
    sus listas del día a Acciones, el ETF de las caídas a ETF (primero y seguido, con sus niveles)
    y, en el orden y la visibilidad, las cuatro listas en el sitio de «Borsa»."""
    borsa = cfg.pop("borsa", None) or {}
    simbolos = [s for s in borsa.get("indexs") or [] if isinstance(s, str) and s.strip()]
    nuevas: dict[str, dict] = {
        "indices": {"valores": [{"simbolo": s} for s in simbolos if not _es_cripto_60(s)]},
        "acciones": {"valores": [], "del_dia": [m for m in borsa.get("moviments") or [] if isinstance(m, str)]},
        "etf": {"valores": [], "del_dia": []},
        "cripto": {"valores": [{"simbolo": s} for s in simbolos if _es_cripto_60(s)]},
    }
    dd = cfg.get("drawdown")
    if isinstance(dd, dict):
        ticker = str(dd.pop("ticker", "") or "").strip()
        nombre = str(dd.pop("nombre", "") or "").strip()
        niveles = dd.pop("niveles", None)
        dd.setdefault("seguidos", [])
        if ticker:
            nuevas["etf"]["valores"].insert(0, {"simbolo": ticker, **({"nombre": nombre} if nombre else {})})
            dd["seguidos"].insert(0, {"simbolo": ticker, **({"niveles": niveles} if niveles else {})})
    for lista in LISTAS_61:
        cfg.setdefault(lista, nuevas[lista])
    secciones = cfg.get("secciones")
    if isinstance(secciones, dict):
        orden = list(secciones.get("orden") or [])
        if "borsa" in orden:
            i = orden.index("borsa")
            orden[i : i + 1] = [x for x in LISTAS_61 if x not in orden]
            secciones["orden"] = orden
        ocultas = list(secciones.get("ocultas") or [])
        if "borsa" in ocultas:
            ocultas.remove("borsa")
            ocultas += [x for x in LISTAS_61 if x not in ocultas]
            secciones["ocultas"] = ocultas
    return cfg


# --- 3 -> 4 (6.3) ------------------------------------------------------------
# Las caídas ya no tienen tarjeta propia: salen dentro de su lista de mercado.


def _v3_a_v4(cfg: dict) -> dict:
    """6.2 -> 6.3: «drawdown» fuera del orden y de las secciones ocultas; nada más (los valores
    seguidos, sus niveles y los intervalos, igual)."""
    secciones = cfg.get("secciones")
    if isinstance(secciones, dict):
        for clave in ("orden", "ocultas"):
            if isinstance(secciones.get(clave), list):
                secciones[clave] = [x for x in secciones[clave] if x != "drawdown"]
    return cfg


# Versión N -> función que pasa de N a N+1
MIGRACIONES: dict[int, Migracion] = {1: _v1_a_v2, 2: _v2_a_v3, 3: _v3_a_v4}

VERSION_FORMATO = 1 + len(MIGRACIONES)  # versión que escribe y entiende esta aplicación


class VersionInvalida(ValueError):
    """config_version no es un entero positivo."""


def version_de(cfg: dict) -> int:
    """Versión de formato de un config.json (1 si no la lleva)."""
    v = cfg.get(CLAVE_VERSION, 1)
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise VersionInvalida(repr(v))
    return v


def migrar(cfg: dict, hasta: int | None = None, migraciones: Mapping[int, Migracion] | None = None) -> dict:
    """Copia de cfg migrada paso a paso hasta la versión `hasta` (por defecto, VERSION_FORMATO);
    si ya está ahí o más arriba, igual."""
    pasos = MIGRACIONES if migraciones is None else migraciones
    hasta = VERSION_FORMATO if hasta is None else hasta
    nuevo = copy.deepcopy(cfg)
    v = version_de(nuevo)
    while v < hasta:
        nuevo = pasos[v](copy.deepcopy(nuevo))
        v += 1
        nuevo[CLAVE_VERSION] = v
    return nuevo
