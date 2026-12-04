"""Tiempo actual, próximas 12 horas y 6 días (Open-Meteo, sin clave).

Lo usa la píldora del escritorio (temperatura e icono) y la tarjeta de tiempo del panel.
Devuelve datos neutros (spec 002): códigos WMO y fechas ISO locales; los textos los pone la interfaz.
"""

from __future__ import annotations

from panel_diario import i18n
from panel_diario.sources import comun

WMO = {  # icono de cada código WMO de Open-Meteo; el texto, en ui/i18n (tiempo.codigo.<n>)
    0: "☀️",
    1: "🌤️",
    2: "⛅",
    3: "☁️",
    45: "🌫️",
    48: "🌫️",
    51: "🌦️",
    53: "🌦️",
    55: "🌧️",
    56: "🌧️",
    57: "🌧️",
    61: "🌦️",
    63: "🌧️",
    65: "🌧️",
    66: "🌧️",
    67: "🌧️",
    71: "🌨️",
    73: "🌨️",
    75: "❄️",
    77: "🌨️",
    80: "🌦️",
    81: "🌧️",
    82: "⛈️",
    85: "🌨️",
    86: "❄️",
    95: "⛈️",
    96: "⛈️",
    99: "⛈️",
}
# De noche, cada icono con sol pasa a su versión sin sol: luna si está despejado, nube o lluvia si no
NOCHE = {0: "🌙", 1: "🌙", 2: "☁️", 51: "🌧️", 53: "🌧️", 61: "🌧️", 80: "🌧️"}


def texto(codigo: int | None) -> str:
    """Descripción de un código WMO en el idioma elegido (la usan la bandeja y la píldora)."""
    clave = f"tiempo.codigo.{int(codigo or 0)}"
    return i18n.t(clave) if i18n.existe(clave) else "—"


def icono(codigo: int | None, es_dia: bool = True) -> str:
    """Icono (emoji) de un código WMO; de noche, sin sol (luna si está despejado)."""
    c = int(codigo or 0)
    return NOCHE[c] if not es_dia and c in NOCHE else WMO.get(c, "🌡️")


def obtener_tiempo(cfg: dict) -> dict:
    """Tiempo actual, las próximas 12 horas y 6 días de la ubicación de config.json."""
    u = cfg["ubicacion"]
    params = {
        "latitude": u["lat"],
        "longitude": u["lon"],
        "timezone": "auto",  # horas en la zona de la ubicación (la calcula Open-Meteo)
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,"
        "precipitation,relative_humidity_2m,is_day",
        "hourly": "temperature_2m,precipitation_probability,weather_code,is_day",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset",
        "forecast_days": 6,
        "wind_speed_unit": "kmh",
    }
    d = comun.get("https://api.open-meteo.com/v1/forecast", params=params).json()
    c = d["current"]
    es_dia = c.get("is_day", 1) == 1
    codigo = int(c.get("weather_code") or 0)

    # Próximas 12 horas desde la hora actual (las horas de Open-Meteo ya son locales: "YYYY-MM-DDTHH:MM")
    horas = []
    h = d["hourly"]
    hora_actual = c["time"][:13]  # "YYYY-MM-DDTHH"
    inicio = next((i for i, t in enumerate(h["time"]) if t[:13] >= hora_actual), 0)
    for i in range(inicio, min(inicio + 12, len(h["time"]))):
        cod = int(h["weather_code"][i] or 0)
        horas.append(
            {
                "hora": h["time"][i][:16],
                "temp": round(h["temperature_2m"][i]),
                "lluvia": h["precipitation_probability"][i] or 0,
                "codigo": cod,
                "icono": icono(cod, h["is_day"][i] == 1),
            }
        )

    dias = []
    dd = d["daily"]
    for i, fecha in enumerate(dd["time"]):
        cod = int(dd["weather_code"][i] or 0)
        dias.append(
            {
                "fecha": fecha,
                "codigo": cod,
                "icono": icono(cod),
                "max": round(dd["temperature_2m_max"][i]),
                "min": round(dd["temperature_2m_min"][i]),
                "lluvia": dd["precipitation_probability_max"][i] or 0,
            }
        )

    lluvia_hoy = max((x["lluvia"] for x in horas), default=0)
    return {
        "lugar": u["nombre"],
        "temp": round(c["temperature_2m"]),
        "sensacion": round(c["apparent_temperature"]),
        "viento": round(c["wind_speed_10m"]),
        "humedad": c.get("relative_humidity_2m"),
        "codigo": codigo,  # código WMO: la ficha elige su color con él y la interfaz, el texto
        "icono": icono(codigo, es_dia),
        "es_dia": es_dia,
        "lluvia_12h": lluvia_hoy,
        "salida_sol": dd["sunrise"][0][:16],
        "puesta_sol": dd["sunset"][0][:16],
        "horas": horas,
        "dias": dias[:6],
    }
