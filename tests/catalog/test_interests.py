"""Tests del catálogo de intereses de los planes (catalog/interests.py)."""

import pytest

from panel_diario.catalog import interests
from panel_diario.sources import comun


def _finds(interest: str, text: str) -> bool:
    i = interests.INTERESTS[interest]
    return bool(interests.pattern(i.keywords).search(comun.normalizar(text)))


# Uno por interés, en el orden del catálogo
@pytest.mark.parametrize(
    ("interest", "text"),
    [
        ("classica", "Concert de l'Orquestra Simfònica del Vallès"),
        ("opera", "Òpera: La Traviata al Liceu"),
        ("jazz", "Nit de jazz i blues al Jamboree"),
        ("rock", "Concert de rock al Razzmatazz"),
        ("pop", "Festival de pop i indie"),
        ("electronica", "Sessió de DJ i música electrònica"),
        ("flamenc", "Tablao flamenco i rumba catalana"),
        ("folk", "Concert de la cobla i havaneres"),
        ("coral", "Concert de gospel de la coral del barri"),
        ("sardanes", "Ballada de sardanes a la plaça"),
        ("teatre", "Una obra de teatre de text"),
        ("comedia", "Nit de monòlegs i stand-up"),
        ("dansa", "Gala de ballet clàssic"),
        ("circ", "Espectacle de circ i malabars"),
        ("musicals", "El musical del Rei Lleó"),
        ("performance", "Art d'acció i performance"),
        ("drag", "Show de drag queens"),
        ("underground", "Música experimental i noise"),
        ("exposicions", "Nova exposició de pintura"),
        ("art_contemporani", "Nova exposició al MACBA"),
        ("fotografia", "Mostra de fotoperiodisme"),
        ("cinema", "Cicle de cinema japonès"),
        ("literatura", "Presentació del llibre de l'autora"),
        ("historia", "Visita al conjunt monumental romànic"),
        ("cultura_digital", "Taller de realitat virtual"),
        ("infantil", "Espectacle de titelles per a famílies"),
        ("joves", "Concert al casal de joves"),
        ("gent_gran", "Ball per a la gent gran"),
        ("cultura_popular", "Correfoc i ball de diables"),
        ("nadal", "Pessebre vivent"),
        ("festes", "Festa major de Gràcia"),
        ("fires", "Fira de Santa Llúcia"),
        ("conferencies", "Xerrada sobre l'habitatge"),
        ("ciencia", "Sessió de planetari i astronomia"),
        ("cursos", "Taller de cuina per a adults"),
        ("rutes", "Ruta guiada pel barri gòtic"),
        ("natura", "Observació d'ocells al parc natural"),
        ("gastronomia", "Tast de vins del Penedès"),
        ("esport_popular", "Cursa popular de Sant Silvestre"),
        ("feminisme", "Jornades feministes"),
        ("lgtbi", "Festival de cinema LGTBIQ+"),
        ("reivindicatiu", "Jornada pels drets humans"),
        ("medi_ambient", "Debat sobre el canvi climàtic"),
        ("solidari", "Concert solidari a benefici de La Marató"),
        ("espiritualitat", "Sessió de meditació i ioga"),
        ("lgtbi", "Una nit queer al Raval"),
        ("lgtbi", "Persones trans i memòria"),
    ],
)
def test_encuentra_cada_interes(interest: str, text: str) -> None:
    assert _finds(interest, text)


# Palabras parecidas y falsos positivos encontrados con la Agenda real
@pytest.mark.parametrize(
    ("interest", "text"),
    [
        ("classica", "Pel·lícula de Bachelard"),
        ("opera", "Òpera prima d'un director jove"),
        ("jazz", "Bluesky: xerrada sobre xarxes socials"),
        ("rock", "Exposició de minerals metàl·lics"),
        ("pop", "Màgia amb el mago Pop"),
        ("electronica", "Concert a la Casa de la Música"),
        ("flamenc", "Exposició sobre els flamencs del delta"),
        ("folk", "Teatre amb Anna Folke"),
        ("coral", "Exposició sobre el corall"),
        ("sardanes", "Concert a Sardenya"),
        ("teatre", "Posada en escena d'una exposició"),
        ("comedia", "Concert de piano"),
        ("dansa", "Danses del món: exposició de vestits"),
        ("circ", "Circuit de cotxes antics"),
        ("musicals", "Concert de músics del barri"),
        ("performance", "Rendiment escolar: xerrada"),
        ("drag", "La llegenda del drac"),
        ("underground", "Concert de música clàssica"),
        ("exposicions", "Exponent de la poesia"),
        ("art_contemporani", "Disseny contemporani"),
        ("fotografia", "Fotografia: Pep Pérez (fitxa tècnica)"),
        ("cinema", "Cinemàtica dels cossos: taller de física"),
        ("literatura", "Lectura del manifest"),
        ("historia", "Història d'un amor: obra de teatre"),
        ("cultura_digital", "Exposició de rellotges digitals"),
        ("infantil", "Concert de la coral infantil"),
        ("joves", "Concert de la Jove Orquestra Nacional"),
        ("gent_gran", "Gran concert de Cap d'Any"),
        ("cultura_popular", "Concert de música pop"),
        ("nadal", "Concert d'Adriana Nadal"),
        ("festes", "Festa d'aniversari del museu"),
        ("fires", "Firal de Sant Ponç"),
        ("conferencies", "Concert al Palau de Congressos"),
        ("ciencia", "Conscient: espectacle de dansa"),
        ("cursos", "Recursos per a la gent gran"),
        ("rutes", "Ruta del Còmic: exposició"),
        ("natura", "Natural de Badalona: concert"),
        ("gastronomia", "Vint anys del teatre"),
        ("esport_popular", "Concurs de curtmetratges"),
        ("feminisme", "Patrimoni del barri"),
        ("lgtbi", "Transport públic gratuït"),
        ("reivindicatiu", "Activitat de pintura"),
        ("medi_ambient", "Ambient festiu a la plaça"),
        ("solidari", "Solidesa de l'arquitectura"),
        ("espiritualitat", "Missatge en una ampolla"),
    ],
)
def test_no_confunde_palabras_parecidas(interest: str, text: str) -> None:
    assert not _finds(interest, text)


def test_cada_interes_en_un_orden_de_ajustes_por_familia() -> None:
    families = [i.family for i in interests.INTERESTS.values()]
    assert set(families) == set(interests.FAMILIES)
    # Agrupados: cada familia, seguida y en el orden de FAMILIES
    assert list(dict.fromkeys(families)) == list(interests.FAMILIES)
    assert len(interests.INTERESTS) == 45


def test_los_ids_de_6_2_no_cambian() -> None:
    ids_6_2 = {"lgtbi", "electronica", "performance", "drag", "feminisme", "reivindicatiu", "underground"}
    assert ids_6_2 | {"art_contemporani"} <= set(interests.INTERESTS)


def test_palabra_propia_sin_acentos_ni_caracteres_especiales() -> None:
    p = interests.pattern([interests.own_word(" Cinema Japonès (VOSE) ")])
    assert p.search(comun.normalizar("Cicle de cinema japonès (VOSE) a la Filmoteca"))
