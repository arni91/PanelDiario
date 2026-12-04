"""Borsa: cotización y variación del día de los índices elegidos y listas de valores del día.

Datos de Yahoo Finance (no oficial). Un índice que falla se omite con un aviso en el log; si
fallan todos, se lanza la excepción y state.py conserva el último dato bueno. Datos neutros
(spec 002): la hora en ISO local y las listas del día por su id; los textos, en la interfaz.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime

from panel_diario.catalog import markets
from panel_diario.sources import comun

log = logging.getLogger("panel")

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
MOVERS_COUNT = 5


def _yahoo(url: str, params: dict) -> dict:
    return comun.get(url, headers={"User-Agent": comun.UA_NAVEGADOR}, params=params).json()


def change_pct(price: float, previous: float) -> float:
    """Variación en % respecto al cierre anterior."""
    return (price - previous) / previous * 100 if previous else 0.0


def quote(symbol: str) -> dict:
    """Precio actual y variación del día respecto al cierre de la sesión anterior."""
    # Con range=1d, chartPreviousClose es el cierre de la sesión anterior (con 5d sería el de hace 5 días)
    meta = _yahoo(CHART_URL.format(symbol=symbol), {"range": "1d", "interval": "1d"})["chart"]["result"][0]["meta"]
    price, previous = float(meta["regularMarketPrice"]), float(meta["chartPreviousClose"])
    index = markets.find_index(symbol)
    return {
        "simbol": symbol,
        "nom": index.name if index else meta.get("shortName", symbol),
        "preu": price,
        "canvi_pct": round(change_pct(price, previous), 2),
        "moneda": meta.get("currency", ""),
        "hora": datetime.fromtimestamp(meta["regularMarketTime"], comun.TZ).strftime("%Y-%m-%dT%H:%M"),
    }


def movers(screen: str, count: int = MOVERS_COUNT) -> list[dict]:
    """Los valores de una lista del día (los que más suben, bajan...)."""
    data = _yahoo(SCREENER_URL, {"scrIds": screen, "count": count})
    return [
        {
            "simbol": q["symbol"],
            "nom": (q.get("shortName") or q["symbol"]).strip(),
            "preu": q.get("regularMarketPrice"),
            "canvi_pct": round(float(q.get("regularMarketChangePercent", 0.0)), 2),
        }
        for q in data["finance"]["result"][0]["quotes"][:count]
    ]


def obtener_borsa(cfg: dict) -> dict:
    """Sección de borsa del panel. Sin "borsa" en config.json, {"sin_configurar": True}."""
    b = cfg.get("borsa") or {}
    symbols, screens = b.get("indexs", []), b.get("moviments", [])
    if not symbols and not screens:
        return {"sin_configurar": True}
    indexs, errors = [], []
    for symbol in symbols:
        try:
            indexs.append(quote(symbol))
        except Exception as ex:  # noqa: BLE001  (un índice caído no tapa los demás)
            log.warning("Borsa: %s sin datos (%s)", symbol, type(ex).__name__)
            errors.append(ex)
    if symbols and not indexs:
        raise RuntimeError("Yahoo Finance no respon") from errors[-1]
    moviments = [{"id": s, "valors": movers(s)} for s in screens if s in markets.MOVERS]
    return {"indexs": indexs, "moviments": moviments}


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
