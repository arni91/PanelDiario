"""Búsquedas y comprobaciones de la ventana de Ajustes (las pide un botón) y sus catálogos fijos.

Las que salen a internet usan comun.get (los tests la sustituyen). Un dato del usuario que no
sirve lanza Invalido con la clave de su texto (ui/i18n): la ventana lo traduce al idioma elegido.
"""

from __future__ import annotations

from typing import Any

from panel_diario import i18n
from panel_diario.catalog import fuel
from panel_diario.catalog import markets as catalogo_mercados
from panel_diario.sources import agenda, comun, noticias
from panel_diario.sources import markets as mercados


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


def catalogo_mercados_ajustes() -> dict[str, list[dict]]:
    """Los catálogos de las listas de mercado para Ajustes (spec 003, RF-15): por lista, cada valor con
    su símbolo, su nombre (o la clave del genérico, «Or»), su TradingView y la clave de su grupo."""
    return {
        lista: [
            {
                "simbolo": v.simbolo,
                "nombre": v.nombre,
                "clave": f"mercados.valor.{v.simbolo}" if i18n.existe(f"mercados.valor.{v.simbolo}", "ca") else "",
                "tradingview": v.tradingview,
                "grupo_clave": f"mercados.grupo.{v.grupo}",
            }
            for v in valores
        ]
        for lista, valores in catalogo_mercados.CATALOGO.items()
    }


def buscar_valor(texto: str, lista: str) -> list[dict]:
    """Valores de Yahoo del tipo de la lista que coinciden con `texto` (spec 003, RF-16 y RF-17)."""
    if lista not in mercados.TIPOS:
        raise Invalido("mercados.lista_desconocida")
    if not texto.strip():
        raise Invalido("ajustes.error.valor_vacio")
    return mercados.buscar(texto, lista)


def valores_sin_datos(simbolos: list[str]) -> list[str]:
    """Los símbolos que Yahoo ya no devuelve (fusión, exclusión de bolsa): Ajustes los marca para
    quitarlos (spec 003, casos límite)."""
    con_datos = mercados.cotizaciones(simbolos)
    return [s for s in dict.fromkeys(simbolos) if s and s not in con_datos]


def valores(lista: Any) -> list[dict]:
    """Los valores de una lista limpios: símbolo sin espacios, sin repetidos y sin claves vacías."""
    if not isinstance(lista, list):
        raise Invalido("mercados.valor_invalido")
    limpios: list[dict] = []
    vistos: set[str] = set()
    for v in lista:
        if not isinstance(v, dict) or not str(v.get("simbolo") or "").strip():
            raise Invalido("mercados.valor_invalido")
        simbolo = str(v["simbolo"]).strip().upper()
        if simbolo in vistos:
            continue
        vistos.add(simbolo)
        limpio = {**v, "simbolo": simbolo}
        for clave in ("nombre", "tradingview"):
            texto = str(v.get(clave) or "").strip()
            if texto:
                limpio[clave] = texto
            else:
                limpio.pop(clave, None)
        limpios.append(limpio)
    return limpios


def seguidos(lista: Any, en_listas: set[str]) -> list[dict]:
    """Valores seguidos limpios: solo los que siguen en alguna lista (spec 003, casos límite), sin
    repetidos y con sus niveles limpios (o sin niveles: los de por defecto)."""
    if not isinstance(lista, list):
        raise Invalido("mercados.valor_invalido")
    limpios: list[dict] = []
    for s in lista:
        if not isinstance(s, dict):
            raise Invalido("mercados.valor_invalido")
        simbolo = str(s.get("simbolo") or "").strip().upper()
        if simbolo not in en_listas or any(x["simbolo"] == simbolo for x in limpios):
            continue
        limpio: dict = {"simbolo": simbolo}
        if s.get("niveles"):
            limpio["niveles"] = niveles(s["niveles"])
        limpios.append(limpio)
    return limpios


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
