"""Tests del catálogo de deportes (catalog/sports.py)."""

from panel_diario.catalog import sports


def test_cada_deporte_de_equipos_tiene_competiciones() -> None:
    assert all(sports.leagues_of(s) for s in sports.SPORTS)


def test_cada_competicion_es_de_un_deporte_del_desplegable_y_sin_repetir() -> None:
    assert {lg.sport for lg in sports.LEAGUES} == set(sports.SPORTS)
    assert len({lg.path for lg in sports.LEAGUES}) == len(sports.LEAGUES)


def test_motor_y_equipos_no_comparten_identificador() -> None:
    assert not set(sports.SPORTS) & set(sports.MOTOR)


def test_la_liga_va_antes_que_las_copas() -> None:
    """Un equipo que juega varias competiciones se guarda con la primera: su liga."""
    futbol = [lg.path for lg in sports.leagues_of("futbol")]
    assert futbol.index("soccer/esp.1") < futbol.index("soccer/uefa.champions")
    assert futbol.index("soccer/esp.1") < futbol.index("soccer/esp.copa_del_rey")


def test_calendario_del_futbol_junta_competiciones() -> None:
    assert sports.schedule_path("soccer/esp.1", "83") == "soccer/all/teams/83/schedule"
    assert sports.schedule_path("baseball/mlb", "10") == "baseball/mlb/teams/10/schedule"


def test_las_competiciones_de_6_3_van_detras_de_su_liga_o_de_la_champions() -> None:
    # Un equipo se guarda con su liga antes que con una copa
    paths = [lg.path for lg in sports.LEAGUES]

    def detras(a: str, *bs: str) -> bool:
        return all(paths.index(a) < paths.index(b) for b in bs)

    assert detras("soccer/eng.1", "soccer/eng.2")
    assert detras("soccer/usa.1", "soccer/ksa.1", "soccer/conmebol.libertadores")
    assert detras("soccer/conmebol.libertadores", "soccer/uefa.champions")  # ligas antes que torneos europeos
    assert paths[paths.index("soccer/uefa.champions") + 1 : paths.index("soccer/uefa.champions") + 4] == [
        "soccer/uefa.europa",
        "soccer/uefa.europa.conf",
        "soccer/uefa.wchampions",
    ]
    assert detras("basketball/wnba", "basketball/mens-college-basketball")
    assert sports.find_league("soccer/uefa.wchampions").women  # type: ignore[union-attr]
