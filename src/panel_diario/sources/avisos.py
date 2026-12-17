"""Avisos meteorológicos oficiales (MeteoAlarm: en España son los de AEMET).

Filtra el resumen (Atom) por las zonas de config.json y devuelve como mucho 4, los más graves
primero. De cada uno pide su detalle (CAP) para tener el tipo y el nivel codificados y el evento y
la descripción en cada idioma publicado. Devuelve datos neutros: el
título en el idioma del panel lo compone la interfaz con el tipo y el nivel.

Comprobado el 2026-12-04: para España, el resumen trae el evento solo en inglés y el detalle, en
castellano (es-ES) y en inglés (en-GB), con awareness_type («4; Fog») y awareness_level.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import feedparser

from panel_diario.sources import comun

log = logging.getLogger("panel")

SEVERIDAD = {"moderate": ("amarillo", 1), "severe": ("naranja", 2), "extreme": ("rojo", 3)}
CAP_NS = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}
MAX_AVISOS = 4


def _fecha_aviso(valor: object) -> datetime | None:
    """Fecha CAP (ISO 8601 con zona) -> datetime con zona, o None."""
    if not valor:
        return None
    try:
        dt = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except (ValueError, TypeError):
        return None


def _iso_local(dt: datetime | None) -> str | None:
    """Fecha en la zona horaria del panel, ISO con desfase: la interfaz lee el día y la hora locales."""
    return dt.astimezone(comun.TZ).isoformat(timespec="minutes") if dt else None


def _enlace_cap(entrada: dict, servidor_feed: str) -> str | None:
    """Enlace al detalle CAP del aviso. El enlace viene dentro del feed: solo se acepta si es https y
    del mismo servidor que el feed configurado, para que un feed manipulado no haga pedir otras
    direcciones (de la red local, por ejemplo)."""
    for enlace in entrada.get("links", []):
        href = str(enlace.get("href") or "")
        if enlace.get("type") != "application/cap+xml" or not href:
            continue
        partes = urlsplit(href)
        if partes.scheme == "https" and partes.hostname and partes.hostname == servidor_feed:
            return href
    return None


def _numero_delante(valor: str) -> int | None:
    """«4; Fog» -> 4 (awareness_type y awareness_level de MeteoAlarm)."""
    try:
        return int(valor.split(";")[0].strip())
    except (ValueError, AttributeError):
        return None


def leer_cap(xml: bytes) -> dict:
    """Del detalle CAP: tipo (número de awareness_type) y, por idioma («es», «en»…), evento y descripción."""
    raiz = ET.fromstring(xml)  # noqa: S314  expat no lee entidades externas
    tipo: int | None = None
    evento: dict[str, str] = {}
    descripcion: dict[str, str] = {}
    for info in raiz.findall("cap:info", CAP_NS):
        idioma = (info.findtext("cap:language", "", CAP_NS) or "").split("-")[0].lower() or "?"
        if ev := (info.findtext("cap:event", "", CAP_NS) or "").strip():
            evento.setdefault(idioma, ev)
        if de := (info.findtext("cap:description", "", CAP_NS) or "").strip():
            descripcion.setdefault(idioma, de)
        for param in info.findall("cap:parameter", CAP_NS):
            if param.findtext("cap:valueName", "", CAP_NS) == "awareness_type" and tipo is None:
                tipo = _numero_delante(param.findtext("cap:value", "", CAP_NS) or "")
    return {"tipo": tipo, "evento": evento, "descripcion": descripcion}


def _detalle(url: str | None) -> dict | None:
    """El detalle CAP del aviso, o None si no hay enlace o no se puede leer."""
    if not url:
        return None
    try:
        return leer_cap(comun.get(url).content)
    except Exception as ex:  # noqa: BLE001 - un detalle caído no tumba los avisos
        log.info("Detalle de aviso no disponible (%s): se usa el resumen", type(ex).__name__)
        return None


def obtener_avisos(cfg: dict) -> list:
    """Avisos vigentes (o que empiezan en menos de 36 h) de las zonas configuradas."""
    a = cfg.get("avisos_meteo") or {}
    if not a.get("activo", True):
        return []
    r = comun.get(a["feed"])
    servidor_feed = urlsplit(a["feed"]).hostname or ""
    feed = feedparser.parse(r.content)
    zonas = [comun.normalizar(z) for z in a.get("zonas", [])]
    excluir = [comun.normalizar(z) for z in a.get("zonas_excluir", [])]
    ahora = datetime.now(UTC)
    vistos, avisos = set(), []
    for e in feed.entries:
        area = (e.get("cap_areadesc") or "").strip()
        area_n = comun.normalizar(area)
        if zonas and not any(z in area_n for z in zonas):
            continue
        if any(z in area_n for z in excluir):
            continue
        sev = (e.get("cap_severity") or "").lower()
        if sev not in SEVERIDAD:
            continue
        expira = _fecha_aviso(e.get("cap_expires"))
        inicio = _fecha_aviso(e.get("cap_onset") or e.get("cap_effective"))
        if expira and expira < ahora:
            continue
        if inicio and inicio > ahora + timedelta(hours=36):
            continue
        evento_en = e.get("cap_event") or e.get("title", "")
        clave = (area, evento_en, sev)
        if clave in vistos:
            continue
        vistos.add(clave)
        nivel, orden = SEVERIDAD[sev]
        avisos.append(
            {
                "nivel": nivel,
                "orden": orden,
                "zona": area,
                "inicio": _iso_local(inicio),
                "fin": _iso_local(expira),
                "futuro": bool(inicio and inicio > ahora),  # aún no ha empezado: «des de…»
                "_cap": _enlace_cap(e, servidor_feed),
                "_evento_en": evento_en,
            }
        )
    avisos.sort(key=lambda x: -x["orden"])
    salida = []
    for av in avisos[:MAX_AVISOS]:
        detalle = _detalle(av.pop("_cap"))
        evento_en = av.pop("_evento_en")
        if detalle is None:
            av |= {"tipo": None, "evento": {"en": evento_en} if evento_en else {}, "descripcion": {}}
        else:
            av |= detalle
            if evento_en:
                av["evento"].setdefault("en", evento_en)
        salida.append(av)
    return salida
