"""Listas de mercado (spec 003): Índices, Acciones, ETF y Cripto, con precio, variación del día y
minigráfico de la última semana, y las listas del día de Yahoo.

Datos de Yahoo Finance (no oficial), pedidos en bloque. Un valor que falla se omite con un aviso en
el log; si fallan todos los de una lista, se lanza la excepción y state.py conserva el último dato
bueno. Datos neutros (spec 002): la hora en ISO local y las listas del día por su id; los textos, en
la interfaz.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime

from panel_diario.catalog import markets
from panel_diario.sources import comun

log = logging.getLogger("panel")

SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"


def _yahoo(url: str, params: dict) -> dict:
    return comun.get(url, headers={"User-Agent": comun.UA_NAVEGADOR}, params=params).json()


def change_pct(price: float, previous: float) -> float:
    """Variación en % respecto al cierre anterior."""
    return (price - previous) / previous * 100 if previous else 0.0


# --- 6.1: listas de mercado (spec 003) ---------------------------------------------------------
# Todo en bloque: hasta LOTE valores por petición a spark, con la última semana por horas, que trae
# el precio, el cierre anterior (el mismo que da el chart de un día) y el minigráfico.

SPARK_URL = "https://query1.finance.yahoo.com/v7/finance/spark"
SEARCH_URL = "https://query1.finance.yahoo.com/v1/finance/search"
LOTE = 20  # Yahoo responde 400 con más de 20 símbolos
PUNTOS_SERIE = 60  # el minigráfico no necesita más; así cache.json no engorda
DEL_DIA_VALORES = 5
VIDA_RONDA = 120  # s: las cuatro listas de una ronda comparten la misma petición

# Tipos de la búsqueda de Yahoo que acepta cada lista (en Índices, también el oro o el euro/dólar)
TIPOS = {
    "indices": ("INDEX", "FUTURE", "CURRENCY"),
    "acciones": ("EQUITY",),
    "etf": ("ETF",),
    "cripto": ("CRYPTOCURRENCY",),
}

_ronda_lock = threading.Lock()
_ronda: dict = {"t": 0.0, "simbolos": frozenset(), "datos": {}}


def _reducir(serie: list[float], puntos: int = PUNTOS_SERIE) -> list[float]:
    """Como mucho `puntos` valores repartidos a lo largo de la serie, con el primero y el último."""
    if len(serie) <= puntos:
        return serie
    paso = (len(serie) - 1) / (puntos - 1)
    return [serie[round(i * paso)] for i in range(puntos)]


def _de_spark(item: dict) -> dict | None:
    """Un valor de la respuesta de spark -> datos neutros; None si no trae precio."""
    resp = (item.get("response") or [None])[0]
    if not resp:
        return None
    meta = resp.get("meta") or {}
    precio = meta.get("regularMarketPrice")
    if precio is None:
        return None
    cierres = ((resp.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    anterior = meta.get("previousClose")
    hora = meta.get("regularMarketTime")
    return {
        "precio": float(precio),
        "moneda": meta.get("currency", ""),
        "cambio_pct": round(change_pct(float(precio), float(anterior)), 2) if anterior else None,
        "hora": datetime.fromtimestamp(hora, comun.TZ).strftime("%Y-%m-%dT%H:%M") if hora else None,
        "serie": _reducir([round(float(c), 6) for c in cierres if c is not None]),
        "nombre_fuente": (meta.get("shortName") or meta.get("longName") or "").strip(),
    }


def cotizaciones(simbolos: list[str]) -> dict[str, dict]:
    """Precio, variación del día y minigráfico de la última semana de cada símbolo, en lotes.

    Los que Yahoo no devuelve (no existen, sin datos) no salen. Si falla un lote, lanza.
    """
    unicos = list(dict.fromkeys(s for s in simbolos if s))
    datos: dict[str, dict] = {}
    for i in range(0, len(unicos), LOTE):
        lote = unicos[i : i + LOTE]
        r = _yahoo(SPARK_URL, {"symbols": ",".join(lote), "range": "7d", "interval": "1h"})
        for item in (r.get("spark") or {}).get("result") or []:
            valor = _de_spark(item)
            if valor is not None:
                datos[item["symbol"]] = valor
    return datos


def cotizaciones_de_la_ronda(simbolos: set[str], ahora: float | None = None) -> dict[str, dict]:
    """cotizaciones() compartidas entre las listas que se actualizan a la vez (spec 003, RF-6).

    La primera lista que llega pide todos los símbolos de todas (los recibe en `simbolos`); las
    demás, mientras el resultado tenga menos de VIDA_RONDA segundos, lo reutilizan.
    """
    t = time.monotonic() if ahora is None else ahora
    with _ronda_lock:
        if t - _ronda["t"] < VIDA_RONDA and simbolos <= _ronda["simbolos"]:
            return _ronda["datos"]
        datos = cotizaciones(sorted(simbolos))
        _ronda.update(t=t, simbolos=frozenset(simbolos), datos=datos)
        return datos


def del_dia(lista: str, n: int = DEL_DIA_VALORES) -> list[dict]:
    """Los valores de una lista del día de Yahoo: [{simbolo, nombre_fuente}] (el precio, en bloque)."""
    data = _yahoo(SCREENER_URL, {"scrIds": lista, "count": n})
    return [
        {"simbolo": q["symbol"], "nombre_fuente": (q.get("shortName") or q.get("longName") or q["symbol"]).strip()}
        for q in data["finance"]["result"][0]["quotes"][:n]
    ]


def buscar(texto: str, lista: str) -> list[dict]:
    """Valores de Yahoo que coinciden con `texto` y son del tipo de `lista` (spec 003, RF-16).

    En cripto se ofrece el par en EUR (RF-13): si la búsqueda solo da el de USD, se comprueba si
    existe el de EUR y, si existe, lo sustituye.
    """
    texto = texto.strip()
    if not texto:
        return []
    data = _yahoo(SEARCH_URL, {"q": texto, "quotesCount": 10, "newsCount": 0, "listsCount": 0})
    tipos = TIPOS.get(lista, ())
    encontrados = [q for q in data.get("quotes") or [] if q.get("quoteType") in tipos and q.get("symbol")]
    if lista == "cripto":
        encontrados = _preferir_eur(encontrados)
    return [
        {
            "simbolo": q["symbol"],
            "nombre": (q.get("shortname") or q.get("longname") or q["symbol"]).strip(),
            "bolsa": q.get("exchDisp") or q.get("exchange") or "",
            "tradingview": markets.tradingview_de(q["symbol"], q.get("exchange") or ""),
        }
        for q in encontrados
    ]


def _preferir_eur(cripto: list[dict]) -> list[dict]:
    simbolos = {q["symbol"] for q in cripto}
    en_usd = [q["symbol"][:-4] for q in cripto if q["symbol"].endswith("-USD")]
    candidatos = [f"{base}-EUR" for base in en_usd if f"{base}-EUR" not in simbolos]
    existen = set(cotizaciones(candidatos)) if candidatos else set()
    salida, vistos = [], set()
    for q in cripto:
        base, _, moneda = q["symbol"].rpartition("-")
        if moneda == "USD" and (f"{base}-EUR" in simbolos or f"{base}-EUR" in existen):
            q = {**q, "symbol": f"{base}-EUR", "shortname": (q.get("shortname") or "").replace(" USD", " EUR")}
        if q["symbol"] not in vistos:
            vistos.add(q["symbol"])
            salida.append(q)
    return salida


def simbolos_de_la_ronda(cfg: dict) -> set[str]:
    """Los símbolos elegidos a mano en las listas que se ven: los que se piden juntos en una ronda."""
    ocultas = set((cfg.get("secciones") or {}).get("ocultas") or [])
    return {
        v["simbolo"]
        for lista in TIPOS
        if lista not in ocultas
        for v in (cfg.get(lista) or {}).get("valores") or []
        if isinstance(v, dict) and v.get("simbolo")
    }


def _valor(conf: dict, cot: dict) -> dict:
    """Un valor elegido, con su cotización: nombre propio > del catálogo > de Yahoo (spec 003, RF-18)."""
    simbolo = conf["simbolo"]
    catalogo = markets.del_catalogo(simbolo)
    propio = str(conf.get("nombre") or "").strip()
    datos = {k: v for k, v in cot.items() if k != "nombre_fuente"}
    return {
        **datos,
        "simbolo": simbolo,
        "nombre": propio or (catalogo.nombre if catalogo else "") or cot.get("nombre_fuente") or simbolo,
        "propio": bool(propio),  # si no, la interfaz traduce los genéricos («Or»: mercados.valor.GC=F)
        "tradingview": str(conf.get("tradingview") or "").strip()
        or (catalogo.tradingview if catalogo else markets.tradingview_de(simbolo)),
    }


def obtener_lista(cfg: dict, lista: str) -> dict:
    """Datos de una lista de mercado: sus valores en su orden y sus listas del día (spec 003).

    Sin valores ni listas del día, {"sin_configurar": True}. Un valor o una lista del día que no
    responde se omite (RF-5, RF-10); si no queda nada que mostrar, lanza.
    """
    conf = cfg.get(lista) or {}
    elegidos = [v for v in conf.get("valores") or [] if isinstance(v, dict) and str(v.get("simbolo") or "").strip()]
    ids = [i for i in conf.get("del_dia") or [] if i in markets.DEL_DIA.get(lista, ())]
    if not elegidos and not ids:
        return {"sin_configurar": True}
    valores, error = [], None
    if elegidos:
        try:
            cot = cotizaciones_de_la_ronda(simbolos_de_la_ronda(cfg) | {v["simbolo"] for v in elegidos})
        except Exception as ex:  # noqa: BLE001  (las listas del día aún pueden responder)
            cot, error = {}, ex
        for v in elegidos:
            if v["simbolo"] in cot:
                valores.append(_valor(v, cot[v["simbolo"]]))
            else:
                log.warning("Mercados: %s sin datos", v["simbolo"])
    listas_dia = []
    for i in ids:
        try:
            filas = del_dia(i)
            cot_dia = cotizaciones([f["simbolo"] for f in filas])
        except Exception as ex:  # noqa: BLE001
            log.warning("Mercados: lista del día %s sin datos (%s)", i, type(ex).__name__)
            error = error or ex
            continue
        filas_con_precio = [
            {**{k: v for k, v in cot_dia[f["simbolo"]].items() if k != "nombre_fuente"}, "simbolo": f["simbolo"],
             "nombre": f["nombre_fuente"], "propio": True, "tradingview": ""}
            for f in filas if f["simbolo"] in cot_dia
        ]  # fmt: skip
        if filas_con_precio:
            listas_dia.append({"id": i, "valores": filas_con_precio})
    if not valores and not listas_dia:
        raise RuntimeError(f"Yahoo Finance no responde ({lista})") from error
    return {"valores": valores, "del_dia": listas_dia}
