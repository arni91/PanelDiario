"""Búsquedas y comprobaciones de la ventana de Ajustes (las pide un botón) y sus catálogos fijos.

Las que salen a internet usan comun.get (los tests la sustituyen). Un dato del usuario que no
sirve lanza Invalido con la clave de su texto (ui/i18n): la ventana lo traduce al idioma elegido.
"""

from __future__ import annotations

from typing import Any

from panel_diario.catalog import fuel
from panel_diario.sources import agenda, comun, drawdown, noticias


class Invalido(ValueError):
    """Un valor que el usuario ha escrito no sirve: `clave` es su texto en ui/i18n y `vars`, sus datos."""

    def __init__(self, clave: str, **variables: Any) -> None:
        super().__init__(clave)
        self.clave = clave
        self.vars = variables

    def como_dict(self) -> dict:
        return {"clave": self.clave, "vars": self.vars}


# Países con avisos en MeteoAlarm: código ISO -> nombre en la URL del feed
PAISES_METEOALARM = {
    "ES": "spain",
    "PT": "portugal",
    "FR": "france",
    "IT": "italy",
    "DE": "germany",
    "AT": "austria",
    "BE": "belgium",
    "NL": "netherlands",
    "IE": "ireland",
    "CH": "switzerland",
    "GB": "united-kingdom",
}
FEED_METEOALARM = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-{}"

# ETF UCITS indexados más negociados, con su ticker de Xetra en Yahoo Finance (verificados).
ETF_HABITUALES = [
    {"ticker": "VWCE.DE", "nombre": "Vanguard FTSE All-World"},
    {"ticker": "EUNL.DE", "nombre": "iShares Core MSCI World"},
    {"ticker": "XDWD.DE", "nombre": "Xtrackers MSCI World"},
    {"ticker": "IUSQ.DE", "nombre": "iShares MSCI ACWI"},
    {"ticker": "SPYI.DE", "nombre": "SPDR MSCI ACWI IMI"},
    {"ticker": "SXR8.DE", "nombre": "iShares Core S&P 500"},
    {"ticker": "VUAA.DE", "nombre": "Vanguard S&P 500"},
    {"ticker": "SXRV.DE", "nombre": "iShares Nasdaq 100"},
    {"ticker": "IS3N.DE", "nombre": "iShares Core MSCI EM IMI"},
]

# Ciudades de un clic en Ajustes; su nombre, en cada idioma, en ui/i18n (ajustes.ciudad.lugar.<id>),
# que es también lo que se busca en Open-Meteo (Saragossa en catalán, Zaragoza en castellano)
CIUDADES = [
    "barcelona", "girona", "lleida", "tarragona", "valencia", "palma", "andorra",
    "madrid", "bilbao", "sevilla", "zaragoza", "perpignan",
]  # fmt: skip

# Calendarios con dirección iCal; dónde encontrarla en cada uno, en ui/i18n (ajustes.ical.ayuda.<id>)
CALENDARIOS = [
    {"id": "google", "nombre": "Google Calendar"},
    {"id": "outlook", "nombre": "Outlook / Microsoft 365"},
    {"id": "icloud", "nombre": "iCloud (Apple)"},
    {"id": "altre", "nombre": ""},  # «Un altre…»: su nombre, traducido
]


def _sin_prefijo_provincia(nombre: str) -> str:
    """ "Província de Girona" -> "Girona": así coincide con las zonas de MeteoAlarm ("Litoral de Girona")."""
    for prefijo in ("Província de ", "Provincia de ", "Província d'", "Provincia d'"):
        if nombre.startswith(prefijo):
            return nombre[len(prefijo) :]
    return nombre


def buscar_lugar(texto: str, idioma: str = "ca") -> list[dict]:
    """Ciudades que coinciden con `texto` (geocodificación de Open-Meteo, sin clave)."""
    texto = texto.strip()
    if not texto:
        raise Invalido("ajustes.error.ciudad_vacia")
    r = comun.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": texto, "count": 6, "language": idioma},
    )
    return [
        {
            "nombre": x["name"],
            "provincia": _sin_prefijo_provincia(x.get("admin2", "")),
            "region": x.get("admin1", ""),
            "pais": x.get("country", ""),
            "codigo_pais": x.get("country_code", ""),
            "lat": round(x["latitude"], 4),
            "lon": round(x["longitude"], 4),
            "zona_horaria": x.get("timezone", "Europe/Madrid"),
        }
        for x in r.json().get("results", [])
    ]


def cambios_de_lugar(lugar: dict, avisos_actuales: dict | None = None) -> dict:
    """Lo que cambia en config.json al elegir una ciudad: {ruta: valor}.

    La ubicación; los avisos de MeteoAlarm de su país y su provincia (desactivados si el país no
    tiene; se conservan las zonas excluidas) y la provincia de los carburantes, si es de España.
    """
    ubicacion = {k: lugar[k] for k in ("nombre", "lat", "lon", "zona_horaria")}
    pais = PAISES_METEOALARM.get(lugar.get("codigo_pais", ""))
    zona = lugar.get("provincia") or lugar.get("region") or ""
    avisos = {
        "activo": bool(pais),
        "feed": FEED_METEOALARM.format(pais or "spain"),
        "zonas": [zona] if zona else [],
        "zonas_excluir": list((avisos_actuales or {}).get("zonas_excluir", [])),
    }
    cambios: dict[str, Any] = {"ubicacion": ubicacion, "avisos_meteo": avisos}
    provincia = fuel.find_province(zona) if lugar.get("codigo_pais") == "ES" else None
    if provincia:
        cambios["carburants.provincia"] = provincia
    return cambios


def validar_ticker(ticker: str) -> dict:
    """Comprueba en Yahoo Finance que el ticker existe y devuelve su nombre y precio."""
    ticker = ticker.strip().upper()
    if not ticker:
        raise Invalido("ajustes.error.ticker_vacio")
    meta = drawdown._yahoo_chart(ticker, "5d")["meta"]  # misma consulta que usa la sección de caídas
    return {
        "ticker": ticker,
        "nombre": meta.get("longName") or meta.get("shortName") or ticker,
        "moneda": meta.get("currency", ""),
        "precio": meta.get("regularMarketPrice"),
    }


def verificar_rss(url: str) -> dict:
    """Comprueba que la URL es un RSS que responde y tiene titulares (regla del proyecto)."""
    url = url.strip()
    if not url.startswith("https://"):
        raise Invalido("ajustes.error.rss_https")
    items, error = noticias._leer_feed({"nombre": "prova", "url": url}, "prova", horas_max=24 * 30)
    if error or not items:
        raise Invalido("ajustes.error.rss_vacio", motivo=error or "—")
    return {"titulares": len(items), "ejemplo": items[0]["titulo"]}


def https_ical(url: str) -> str:
    """Dirección iCal limpia: webcal:// (iCloud) es https:// con otro nombre. Solo se acepta https."""
    url = url.strip()
    if url.startswith("webcal://"):
        url = "https://" + url[len("webcal://") :]
    if not url.startswith("https://"):
        raise Invalido("ajustes.error.ical_https")
    # La dirección pública de Google solo funciona si el calendario es público (casi nunca): 404
    if "calendar.google.com" in url and "/public/" in url:
        raise Invalido("ajustes.error.ical_publica")
    return url


def verificar_ical(url: str) -> dict:
    """Comprueba que la dirección es un calendario iCal que se puede leer. Sin la dirección en ningún mensaje."""
    try:
        return {"eventos": agenda.comprobar_ical(https_ical(url))}
    except agenda.ErrorAgenda as ex:
        raise Invalido("ajustes.error.ical_ilegible", motivo=str(ex).split(": ", 1)[-1]) from None


def niveles(lista: list[dict]) -> list[dict]:
    """Niveles de caída limpios: caídas negativas, % enteros y ordenados de menor a mayor caída."""
    limpios: list[dict] = []
    try:
        for n in lista:
            caida = -abs(float(n["caida"]))
            if not 0 < -caida < 100:
                raise ValueError
            if n.get("toda_la_reserva"):
                limpios.append({"caida": caida, "toda_la_reserva": True})
            else:
                limpios.append({"caida": caida, "extra_pct": max(0, int(n["extra_pct"]))})
    except (KeyError, TypeError, ValueError):
        raise Invalido("ajustes.error.nivel") from None
    for n in limpios:
        if n["caida"].is_integer():
            n["caida"] = int(n["caida"])  # -10 en vez de -10.0 en config.json
    return sorted(limpios, key=lambda n: n["caida"], reverse=True)
