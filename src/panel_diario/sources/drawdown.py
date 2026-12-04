"""Caída de los valores seguidos desde su máximo histórico y nivel de aportación extra (Yahoo
Finance, no oficial; spec 003: varios valores, con cierres diarios).

Datos neutros (spec 002): fechas ISO ("2026-02-14") y hora ISO local ("2026-12-04T17:35").
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime
from pathlib import Path

from panel_diario.catalog import markets
from panel_diario.sources import comun

log = logging.getLogger("panel")


# Caída % = (precio actual − máximo histórico) / máximo histórico × 100.
# El máximo es el del propio ETF con TODOS sus cierres desde que cotiza. Como descargar el
# histórico entero es lento, se guarda en caché y en cada refresco solo se pide el precio actual
# (si lo supera, pasa a ser el nuevo máximo). Una vez a la semana se recalcula entero por si Yahoo
# corrige algún dato erróneo que, colado como "máximo", falsearía la caída para siempre.
# Se usa el cierre tal cual: es exacto en un ETF de acumulación; en uno de distribución, cada
# reparto de dividendos baja el precio y la caída sale algo exagerada.


def calcular_caida(precio: float, maximo: float) -> float:
    """Caída en % desde el máximo (0 o negativa)."""
    return (precio - maximo) / maximo * 100


def nivel_alcanzado(caida: float, umbrales: list[float]) -> int:
    """Cuántos umbrales se han alcanzado. Ej.: umbrales [-20, -30, -40] y caída -32 % → 2."""
    return sum(1 for u in sorted(umbrales, reverse=True) if caida <= u)


def _yahoo_chart(ticker: str, rango: str) -> dict:
    """Cierres diarios de Yahoo Finance: los últimos 5 días ("5d") o todo el histórico ("max").

    Todo el histórico se pide por fechas: con range=max, Yahoo devuelve cierres semanales o
    mensuales y el máximo sale más bajo que el real (spec 003, RF-21).
    """
    if rango == "max":
        params: dict = {"period1": 0, "period2": int(time.time()), "interval": "1d"}
    else:
        params = {"range": rango, "interval": "1d"}
    ultimo_error = None
    for host in ("query1", "query2"):
        try:
            r = comun.get(
                f"https://{host}.finance.yahoo.com/v8/finance/chart/{ticker}",
                headers={"User-Agent": comun.UA_NAVEGADOR},
                params=params,
            )
            return r.json()["chart"]["result"][0]
        except Exception as ex:  # noqa: BLE001
            ultimo_error = ex
    raise RuntimeError(f"Yahoo no responde para {ticker}: {type(ultimo_error).__name__}")


def maximo_de_cierres(res: dict) -> tuple[float, str, str]:
    """(máximo cierre, fecha del máximo, fecha del primer dato) de una respuesta de Yahoo."""
    pares = [
        # strict=False: si Yahoo devolviera listas de distinta longitud, se usan los pares completos
        (ts, c)
        for ts, c in zip(res.get("timestamp") or [], res["indicators"]["quote"][0]["close"], strict=False)
        if c is not None
    ]
    if not pares:
        raise RuntimeError("Yahoo no ha devuelto cierres")
    ts_max, maximo = max(pares, key=lambda p: p[1])
    return maximo, _fecha(ts_max), _fecha(pares[0][0])


def _fecha(ts: float) -> str:
    return datetime.fromtimestamp(ts, comun.TZ).strftime("%Y-%m-%d")


def _hora(ts: float) -> str:
    return datetime.fromtimestamp(ts, comun.TZ).strftime("%Y-%m-%dT%H:%M")


# Regla de compras extra: a partir de cada caída, cuánto añadir a la aportación habitual, en %
# (+100 % = aportar el doble ese mes). Va en % y no en euros para que el widget no guarde
# importes: cada uno aplica el % a su propia aportación. El último nivel puede ser "toda la reserva".
NIVELES_POR_DEFECTO = [
    {"caida": -10, "extra_pct": 50},
    {"caida": -20, "extra_pct": 100},
    {"caida": -30, "extra_pct": 200},
    {"caida": -40, "toda_la_reserva": True},
]


FORMATO_CACHE = 2  # 6.1: un apartado por símbolo; la caché de 6.0 (un solo ticker) se descarta


def _leer_cache(ruta: Path) -> dict:
    """Caché por símbolo. La de 6.0 o antes se descarta: así el máximo se recalcula con cierres
    diarios (spec 003, RF-21)."""
    try:
        cache = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001  (no hay caché todavía o está dañada)
        return {}
    if not isinstance(cache, dict) or cache.get("formato") != FORMATO_CACHE:
        return {}
    return cache.get("valores") or {}


def _nombre(cfg: dict, simbolo: str, cache: dict) -> str:
    """El nombre del valor seguido: el propio de su lista, el del catálogo o el de Yahoo."""
    for lista in ("indices", "acciones", "etf", "cripto"):
        for v in (cfg.get(lista) or {}).get("valores") or []:
            if isinstance(v, dict) and v.get("simbolo") == simbolo and str(v.get("nombre") or "").strip():
                return str(v["nombre"]).strip()
    catalogo = markets.del_catalogo(simbolo)
    return catalogo.nombre if catalogo else cache.get("nombre_fuente") or simbolo


def _actualizar(simbolo: str, cache: dict, dd: dict, ahora: float) -> tuple[bool, str | None]:
    """Pide a Yahoo lo que haga falta para un valor y actualiza su apartado de la caché.

    Devuelve (desactualizado, error). Sin ningún dato guardado y con Yahoo caído, lanza.
    """
    if ahora - cache.get("precio_ts_consulta", 0) < float(dd.get("actualizar_minutos", 30)) * 60:
        return False, None
    try:
        completo = ahora - cache.get("historico_ts", 0) > float(dd.get("recalcular_dias", 7)) * 86400
        res = _yahoo_chart(simbolo, "max" if completo or "maximo" not in cache else "5d")
        if completo or "maximo" not in cache:
            cache["maximo"], cache["fecha_maximo"], cache["primer_dato"] = maximo_de_cierres(res)
            cache["historico_ts"] = ahora
        meta = res["meta"]
        cierres = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
        precio = meta.get("regularMarketPrice") or cierres[-1]
        t = meta.get("regularMarketTime") or res["timestamp"][-1]
        cache.update(
            precio=float(precio),
            moneda=meta.get("currency", "EUR"),
            hora=_hora(t),
            precio_ts_consulta=ahora,
            nombre_fuente=(meta.get("shortName") or meta.get("longName") or "").strip(),
        )
        if cache["precio"] > cache["maximo"]:  # nuevo máximo histórico
            cache["maximo"] = cache["precio"]
            cache["fecha_maximo"] = _fecha(t)
        return False, None
    except Exception as ex:  # noqa: BLE001
        if "precio" not in cache:
            raise  # sin ningún dato guardado no hay nada que mostrar
        log.warning("Caídas: %s, uso el último dato guardado (%s): %s", simbolo, cache.get("hora"), type(ex).__name__)
        return True, type(ex).__name__


def _resultado(
    simbolo: str, nombre: str, cache: dict, niveles_cfg: list | None, desactualizado: bool, error: str | None
) -> dict:
    niveles = sorted(niveles_cfg or NIVELES_POR_DEFECTO, key=lambda n: n["caida"], reverse=True)
    caida = calcular_caida(cache["precio"], cache["maximo"])
    nivel = nivel_alcanzado(caida, [n["caida"] for n in niveles])
    return {
        "nombre": nombre,
        "ticker": simbolo,
        "moneda": cache.get("moneda", "EUR"),
        "precio": round(cache["precio"], 2),
        "hora": cache.get("hora", ""),
        "maximo": round(cache["maximo"], 2),
        "fecha_maximo": cache.get("fecha_maximo", ""),
        "primer_dato": cache.get("primer_dato", ""),
        "caida": round(caida, 2),
        "nivel": nivel,
        "niveles": [
            {
                "umbral": n["caida"],
                "extra_pct": n.get("extra_pct"),
                "toda_la_reserva": bool(n.get("toda_la_reserva")),
                "alcanzado": i < nivel,
            }
            for i, n in enumerate(niveles)
        ],
        "desactualizado": desactualizado,
        "error": error,
    }


def obtener_drawdown(cfg: dict, cache_path: Path) -> dict:
    """Caída desde el máximo y nivel alcanzado de cada valor seguido, en su orden (spec 003, RF-20).

    Sin seguidos, {"sin_configurar": True}. Un valor que falla sin dato guardado se omite; si fallan
    todos, lanza (state.py conserva el último dato bueno).
    """
    dd = cfg.get("drawdown") or {}
    seguidos = [s for s in dd.get("seguidos") or [] if isinstance(s, dict) and str(s.get("simbolo") or "").strip()]
    if not seguidos:
        return {"sin_configurar": True}
    cache = _leer_cache(cache_path)
    ahora = time.time()
    valores, ultimo_error = [], None
    for s in seguidos:
        simbolo = str(s["simbolo"]).strip()
        apartado = cache.setdefault(simbolo, {})
        try:
            desactualizado, error = _actualizar(simbolo, apartado, dd, ahora)
        except Exception as ex:  # noqa: BLE001  (un valor caído no tapa los demás)
            log.warning("Caídas: %s sin datos (%s)", simbolo, type(ex).__name__)
            cache.pop(simbolo, None)
            ultimo_error = ex
            continue
        valores.append(
            _resultado(simbolo, _nombre(cfg, simbolo, apartado), apartado, s.get("niveles"), desactualizado, error)
        )
    vigentes = {str(s["simbolo"]).strip() for s in seguidos}  # los que ya no se siguen, fuera de la caché
    cache_path.write_text(
        json.dumps({"formato": FORMATO_CACHE, "valores": {k: v for k, v in cache.items() if k in vigentes}}),
        encoding="utf-8",
    )
    if not valores:
        raise RuntimeError("Yahoo Finance no responde (caídas)") from ultimo_error
    return {"valores": valores}
