"""Pintor de deportes (ui/panel/sections/esports.js): partidos y carreras con fecha ISO a día corto."""

from tests.ui.pintores import pintar, requiere_node, texto

pytestmark = requiere_node


def _partido(inicio: str, rival: str, local: bool, **extra: object) -> dict:
    return {"rival": rival, "local": local, "competicio": "Lliga", "inicio": inicio, "gols_equip": None,
            "gols_rival": None} | extra  # fmt: skip


ESPORTS = {
    "equips": [{
        "nom": "Equip A", "esport": "futbol",
        "proxims": [_partido("2026-11-22T21:00", "Rival B", True), _partido("2026-11-26T18:45", "Rival C", False)],
        "ultim": _partido("2026-11-15T16:15", "Rival D", False, gols_equip=2, gols_rival=1, resultat="v"),
    }],
    "f1": {"proxim": {"nom": "GP Exemple", "fecha": "2026-11-29"},
           "ultim": {"nom": "GP passat", "guanyador": "Pilot A"}},
    "motogp": None,
}  # fmt: skip


def test_partidos_y_carreras() -> None:
    t = texto(pintar("esports", ESPORTS)["html"])
    assert "Equip A vs Rival B dg 22/11 · 21:00 Lliga" in t and "dj 26/11 · @ Rival C" in t
    assert "Últim: 2-1 @ Rival D" in t
    assert "Fórmula 1 GP Exemple dg 29/11 Últim: GP passat · 🏆 Pilot A" in t and "MotoGP" not in t


def test_sin_configurar_se_oculta() -> None:
    assert pintar("esports", {"sin_configurar": True})["display"] == "none"
