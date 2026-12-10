"""Tiempo actual, próximas 12 horas y 6 días (Open-Meteo, sin clave).

Lo usa la píldora del escritorio (temperatura e icono) y la tarjeta de tiempo del panel.
Devuelve datos neutros: códigos WMO, ids de icono y fechas ISO locales; los textos
y los dibujos los pone la interfaz.
"""

from __future__ import annotations

from panel_diario import i18n
from panel_diario.sources import comun

# Dibujo de cada código WMO de Open-Meteo, de día: un id neutro que pinta ui/common/iconos.js
# (datos neutros, constitución punto 3); el texto, en ui/i18n (tiempo.codigo.<n>)
WMO = {
    0: "sol",
    1: "poco_nuboso",
    2: "poco_nuboso",
    3: "nuboso",
    45: "niebla",
    48: "niebla",
    51: "llovizna",
    53: "llovizna",
    55: "llovizna",
    56: "llovizna",
    57: "llovizna",
    61: "lluvia",
    63: "lluvia",
    65: "lluvia",
    66: "lluvia",
    67: "lluvia",
    71: "nieve",
    73: "nieve",
    75: "nieve",
    77: "nieve",
    80: "chubascos",
    81: "chubascos",
    82: "chubascos",
    85: "nieve",
    86: "nieve",
    95: "tormenta",
    96: "tormenta",
    99: "tormenta",
}
NOCHE = {"sol": "luna", "poco_nuboso": "poco_nuboso_noche"}  # de noche, los dibujos con sol pierden el sol
GENERICO = "nuboso"  # un código sin dibujo propio: nube, nunca un hueco
ICONOS = frozenset(WMO.values()) | frozenset(NOCHE.values())


def texto(codigo: int | None) -> str:
    """Descripción de un código WMO en el idioma elegido (la usan la bandeja y la píldora)."""
    clave = f"tiempo.codigo.{int(codigo or 0)}"
    return i18n.t(clave) if i18n.existe(clave) else "-"


def icono(codigo: int | None, es_dia: bool = True) -> str:
    """Id del dibujo de un código WMO; de noche, sin sol (luna si está despejado)."""
    id_ = WMO.get(int(codigo or 0), GENERICO)
    return id_ if es_dia else NOCHE.get(id_, id_)


def es_de_dia(hora: str, salida: str, puesta: str) -> bool:
    """Si una hora ("YYYY-MM-DDTHH:MM", local) es de día: desde la salida del sol (incluida) hasta la
    puesta (excluida). Una hora en punto antes de la salida es de noche aunque el sol salga a y 5."""
    return salida[:16] <= hora[:16] < puesta[:16]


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
    # De día o de noche, con la salida y la puesta de su propio día (las de mañana para la madrugada);
    # si ese día no viniera, lo que diga Open-Meteo de esa hora
    dd = d["daily"]
    sol = {f: (dd["sunrise"][i], dd["sunset"][i]) for i, f in enumerate(dd["time"])}
    for i in range(inicio, min(inicio + 12, len(h["time"]))):
        cod = int(h["weather_code"][i] or 0)
        hora = h["time"][i][:16]
        dia = es_de_dia(hora, *sol[hora[:10]]) if hora[:10] in sol else h["is_day"][i] == 1
        horas.append(
            {
                "hora": hora,
                "temp": round(h["temperature_2m"][i]),
                "lluvia": h["precipitation_probability"][i] or 0,
                "codigo": cod,
                "icono": icono(cod, dia),
                "es_dia": dia,
            }
        )

    dias = []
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
