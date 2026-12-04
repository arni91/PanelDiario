"""Datos de la demostración (--demo): demo.json con las fechas relativas a hoy a las 10:30.

demo.json guarda desfases (en_dies, fa_min, fins_hores…) y códigos WMO, y aquí se convierten con
los mismos formateadores que las fuentes reales: la demo no envejece (partidos siempre por venir,
noticias de hace minutos) ni necesita red. El «ahora» es fijo (HORA_DEMO) para que las capturas y
los tests no dependan de la hora en que se ejecutan; el panel lo recibe en "ahora".
"""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from panel_diario.sources import tiempo

DEMO = Path(__file__).resolve().parent / "demo.json"
HORA_DEMO = time(10, 30)


def _ultimo_cierre(ahora: datetime) -> datetime:
    """El último cierre de bolsa (17:35 de un día laborable) hasta `ahora`: de madrugada, el de ayer."""
    cierre = ahora.replace(hour=17, minute=35, second=0, microsecond=0)
    if cierre > ahora:
        cierre -= timedelta(days=1)
    while cierre.weekday() >= 5:
        cierre -= timedelta(days=1)
    return cierre


def _iso_local(dia: date, hhmm: str, ahora: datetime) -> str:
    """«HH:MM» del día `dia` como fecha ISO local con desfase (como las fuentes reales)."""
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine(dia, time(h, m), ahora.tzinfo).isoformat(timespec="minutes")


def cargar(ahora: datetime, ruta: Path = DEMO) -> dict[str, Any]:
    """Los datos de demo.json con las fechas calculadas desde el día de `ahora` a las HORA_DEMO."""
    ahora = datetime.combine(ahora.date(), HORA_DEMO, ahora.tzinfo)
    d: dict[str, Any] = json.loads(ruta.read_text(encoding="utf-8"))
    hoy = ahora.date()
    hora_mercado = _ultimo_cierre(ahora).strftime("%Y-%m-%dT%H:%M")
    s = d["secciones"]
    d["actualizado"] = ahora.strftime("%H:%M")
    d["ahora"] = ahora.timestamp()  # el panel mide «fa X min» y la hora de la luz desde aquí
    # Cada sección, actualizada hace un rato (sale «fa 12 min» en su cabecera, RF-39)
    hace_un_rato = (ahora - timedelta(minutes=12)).isoformat(timespec="seconds")
    d["actualizado_en"] = dict.fromkeys(s, hace_un_rato)

    # Iconos por la misma función que la fuente real, de día o de noche según la hora
    t = s["tiempo"]
    es_dia = lambda hhmm: t["salida_sol"][-5:] <= hhmm < t["puesta_sol"][-5:]  # noqa: E731
    t["codigo"] = t.pop("codi")
    t["icono"] = tiempo.icono(t["codigo"], es_dia(ahora.strftime("%H:%M")))
    for i, h in enumerate(t["horas"]):
        cuando = ahora.replace(minute=0) + timedelta(hours=i)
        h["hora"] = cuando.strftime("%Y-%m-%dT%H:%M")
        h["codigo"] = h.pop("codi")
        h["icono"] = tiempo.icono(h["codigo"], es_dia(cuando.strftime("%H:%M")))
    for i, x in enumerate(t["dias"]):
        x["fecha"] = (hoy + timedelta(days=i)).isoformat()
        x["codigo"] = x.pop("codi")
        x["icono"] = tiempo.icono(x["codigo"])
    for k in ("salida_sol", "puesta_sol"):
        t[k] = f"{hoy.isoformat()}T{t[k]}"

    for a in s["avisos"]:
        fin = ahora.replace(minute=0, second=0, microsecond=0) + timedelta(hours=a.pop("fins_hores"))
        a["inicio"], a["fin"], a["futuro"] = None, fin.isoformat(timespec="minutes"), False

    for e in s["agenda"]["eventos"]:
        dia = hoy + timedelta(days=e.pop("en_dies"))
        e["fecha"] = dia.isoformat()
        hora, hora_fin = e.pop("hora"), e.pop("hora_fin")
        e["inicio"] = _iso_local(dia, hora, ahora) if hora else ""
        e["fin"] = _iso_local(dia, hora_fin, ahora) if hora_fin else ""

    for i in s["borsa"]["indexs"]:
        i["hora"] = hora_mercado
    s["drawdown"]["hora"] = hora_mercado

    for eq in s["esports"]["equips"]:
        for m in [*eq["proxims"], eq["ultim"]]:
            h, mi = (int(p) for p in m.pop("hora").split(":"))
            cuando = datetime.combine(hoy + timedelta(days=m.pop("en_dies")), datetime.min.time(), ahora.tzinfo)
            cuando = cuando.replace(hour=h, minute=mi)
            m["inicio"] = cuando.strftime("%Y-%m-%dT%H:%M")
    for k in ("f1", "motogp"):
        pr = s["esports"][k]["proxim"]
        dia = hoy + timedelta(days=pr.pop("en_dies"))
        pr["fecha"] = (dia + timedelta(days=(6 - dia.weekday()) % 7)).isoformat()  # las carreras, en domingo

    for lista in (s["plans"]["per_a_tu"], s["plans"]["tot"]):
        for x in lista:
            if "fins_en_dies" in x:
                x["inicio"], x["fin"] = hoy.isoformat(), (hoy + timedelta(days=x.pop("fins_en_dies"))).isoformat()
            else:
                x["inicio"] = x["fin"] = (hoy + timedelta(days=x.pop("en_dies"))).isoformat()

    for items in s["noticias"].values():
        for n in items:
            if "fa_min" in n:
                n["ts"] = (ahora - timedelta(minutes=n.pop("fa_min"))).timestamp()
    return d
