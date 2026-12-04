"""Calidad del aire y polen en la ubicación del panel.

Datos de la API pública de calidad del aire de Open-Meteo (sin clave), la misma fuente que el
tiempo. La calidad del aire es el índice europeo (EAQI); el polen solo existe en Europa y en
temporada: fuera de ella llega vacío y no se muestra. Datos neutros (spec 002): tramos numéricos
e ids de polen; los nombres los pone la interfaz.
"""

from __future__ import annotations

import math

from panel_diario.sources import comun

API = "https://air-quality-api.open-meteo.com/v1/air-quality"

# Índice europeo de calidad del aire: límite superior de cada tramo (escala de la AEMA). El tramo 0
# es «bona» y el 5, «extremadament dolenta»: los nombres, en la interfaz.
AQI_LEVELS: tuple[float, ...] = (20, 40, 60, 80, 100, math.inf)

# Pólenes de Open-Meteo (sus ids; los nombres, en la interfaz)
POLLENS: tuple[str, ...] = (
    "grass_pollen",
    "olive_pollen",
    "birch_pollen",
    "alder_pollen",
    "mugwort_pollen",
    "ragweed_pollen",
)

# Granos/m³: por debajo del primero (tramo 0) no se muestra; 1 bajo, 2 moderado, 3 alto.
# Tramos orientativos, iguales para todos los pólenes
POLLEN_LEVELS: tuple[float, ...] = (1, 10, 50, math.inf)


def level_of(value: float, levels: tuple[float, ...]) -> int:
    """Número del primer tramo cuyo límite supera el valor."""
    return next(i for i, limit in enumerate(levels) if value < limit)


def pollen_today(hourly: dict) -> list[dict]:
    """Cada polen presente hoy (su máximo de las horas del día), de más a menos."""
    out = []
    for key in POLLENS:
        values = [v for v in hourly.get(key) or [] if v is not None]
        peak = max(values, default=0.0)
        tier = level_of(peak, POLLEN_LEVELS)
        if tier > 0:
            out.append({"id": key, "valor": round(peak, 1), "nivell": tier})
    return sorted(out, key=lambda p: p["valor"], reverse=True)


def obtener_aire(cfg: dict) -> dict:
    """Sección de aire y polen. Sin "aire.activa" en config.json, {"sin_configurar": True}."""
    if not (cfg.get("aire") or {}).get("activa"):
        return {"sin_configurar": True}
    u = cfg["ubicacion"]
    params = {
        "latitude": u["lat"],
        "longitude": u["lon"],
        "current": "european_aqi",
        "hourly": ",".join(POLLENS),
        "forecast_days": 1,
        "timezone": u.get("zona_horaria", "auto"),
    }
    data = comun.get(API, params=params).json()
    aqi = data["current"]["european_aqi"]
    return {"ica": round(aqi), "nivell": level_of(aqi, AQI_LEVELS), "pollen": pollen_today(data.get("hourly", {}))}
