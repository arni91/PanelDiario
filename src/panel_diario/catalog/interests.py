"""Catálogo público de intereses para los planes: qué categorías y palabras delatan cada tipo de plan.

Un plan (sources/plans.py) tiene un interés si alguna de sus categorías de la Agenda está en las del
interés o si alguna de sus palabras sale en el título, el subtítulo, la descripción o las categorías.
Las palabras se comparan en minúsculas y sin acentos, al principio de una palabra del texto: "feminis"
encuentra "feminisme" y "feministes"; con \\b al final solo vale la palabra entera ("trans" no es
"transport"), y las búsquedas hacia delante o hacia atrás quitan los falsos positivos comprobados con
la Agenda real ("opera prima", "el mago Pop", "saxo baríton").
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from panel_diario.sources import comun

# Familias, en el orden de Ajustes; su nombre, en ui/i18n (plans.familia.<id>)
FAMILIES: tuple[str, ...] = ("musica", "escena", "art", "familia", "tradicio", "coneixement", "fora", "causes")


@dataclass(frozen=True)
class Interest:  # su nombre, en ui/i18n (plans.interes.<id>)
    family: str
    keywords: tuple[str, ...]  # fragmentos de expresión regular, sin acentos y en minúsculas
    categories: tuple[str, ...] = ()  # categorías de la Agenda como las da plans._categories ("rutes i visites")


# En el orden de Ajustes: por familia y, dentro de cada una, en el que salen allí. Los ids de 6.2 no cambian
INTERESTS: dict[str, Interest] = {
    # Música
    "classica": Interest(
        "musica",
        (
            "orquestra",
            "simfoni",
            "musica de cambra",
            "filharmon",
            r"quartet\b",
            "violinista",
            "concertista",
            r"bach\b",
            "mozart",
            "beethoven",
            "recital de piano",
        ),
    ),
    "opera": Interest(
        "musica",
        (
            r"opera\b(?! prima)",
            r"operes\b",
            "teatre liric",
            "cant liric",
            "sarsuela",
            "zarzuela",
            "soprano",
            "(?<!saxo )bariton",
            "mezzosoprano",
        ),
        ("opera",),
    ),
    "jazz": Interest(
        "musica",
        (
            "jazz",
            r"blues\b",
            r"swing\b",
            "soulful",
            "dixieland",
            "bebop",
        ),
    ),
    "rock": Interest(
        "musica",
        (
            r"rock\b",
            r"rockers?\b",
            r"heavy\b",
            r"metal\b(?!.l)",
            "hardcore",
            "grunge",
            "rockabilly",
        ),
    ),
    "pop": Interest(
        "musica",
        (
            r"(?<!mago )(?<!cultura )pop\b(?!.up| art)",
            "indie",
            r"musica pop\b",
        ),
    ),
    "electronica": Interest(
        "musica",
        (
            "electronica",
            "electronic music",
            "techno",
            r"tecno\b",
            r"house\b",
            r"djs?\b",
            "dj set",
            r"rave\b",
            "clubbing",
            "sintetitzador",
        ),
    ),
    "flamenc": Interest(
        "musica",
        (
            r"flamenco?\b",
            "rumba",
            "rumber",
            "sevillan",
            "bulerias",
            "cante jondo",
        ),
    ),
    "folk": Interest(
        "musica",
        (
            r"folk\b",
            "cobla",
            "havaner",
            "musica tradicional",
            "musica d.arrel",
            "nova canco",
            "cantautor",
        ),
    ),
    "coral": Interest(
        "musica",
        (
            "cant coral",
            "musica coral",
            r"la coral\b",
            r"una coral\b",
            "coral infantil",
            "concert coral",
            r"corals\b",
            "escolania",
            "gospel",
            "cantata",
            "musica sacra",
            "polifoni",
            "cantaire",
            "cor de cambra",
            r"cor jove\b",
        ),
    ),
    "sardanes": Interest("musica", ("sardan",), ("sardanes",)),
    # Escena
    "teatre": Interest(
        "escena",
        (
            "obra de teatre",
            "teatre de text",
            "obra teatral",
            "representacio teatral",
            "funcio de teatre",
        ),
        ("teatre",),
    ),
    "comedia": Interest(
        "escena",
        (
            "comedia",
            "monoleg",
            "monolog",
            r"stand.?up\b",
            "humoris",
            "improvisacio teatral",
            "teatre d.improvisacio",
            r"impro\b",
        ),
    ),
    "dansa": Interest(
        "escena",
        (
            "ballet",
            "espectacle de dansa",
            "dansa contemporania",
            "companyia de dansa",
            r"danza\b",
            "claque",
        ),
        ("dansa",),
    ),
    "circ": Interest(
        "escena",
        (
            r"circ\b",
            "circense",
            "acrobac",
            "malabar",
            "clown",
            "pallass",
            "espectacle de magia",
            r"un mag\b",
            "il.lusionis",
            "trapezi",
            "funambul",
        ),
        (
            "circ",
            "magia",
        ),
    ),
    "musicals": Interest(
        "escena",
        (
            r"un musical\b",
            r"el musical\b",
            "teatre musical",
            "comedia musical",
            "broadway",
        ),
    ),
    "performance": Interest(
        "escena",
        (
            "performance",
            "performatiu",
            "performativa",
            "art d.accio",
            "happening",
            r"live art\b",
        ),
    ),
    "drag": Interest(
        "escena",
        (
            r"drag\b",
            r"drags\b",
            "cabaret",
            "burlesc",
            "vogue",
        ),
    ),
    "underground": Interest(
        "escena",
        (
            "underground",
            "experimental",
            "alternatiu",
            "alternativa",
            "autogesti",
            "contracultur",
            "fanzine",
            r"punk\b",
            r"noise\b",
        ),
    ),
    # Arte y letras
    "exposicions": Interest(
        "art",
        (
            "exposicio",
            "exposicions",
        ),
        ("exposicions",),
    ),
    "art_contemporani": Interest(
        "art",
        (
            "art contemporani",
            "creacio contemporania",
            "videoart",
            "videocreaci",
            r"macba\b",
            r"cccb\b",
        ),
    ),
    "fotografia": Interest(
        "art",
        (
            r"fotografia\b(?!:| i disseny)",
            r"fotografa?\b",
            "fotografic",
            "fotoperiodis",
        ),
    ),
    "cinema": Interest(
        "art",
        (
            "(?:cicle|sessio|sessions|festival|mostra|nit|club) de cinema",
            "cineclub",
            "cinefor",
            "pel.licula",
            "curtmetratge",
            "llargmetratge",
            r"film\b",
            r"films\b",
            "projeccio de la pel",
            "projeccio del documental",
            "cinema infantil",
            "cinema familiar",
            "cinema a la fresca",
        ),
    ),
    "literatura": Interest(
        "art",
        (
            "club de lectura",
            "clubs de lectura",
            "presentacio del llibre",
            "presentacio de llibre",
            "presentacio de la novel",
            "recital de poesia",
            "recital poetic",
            "lectura de poemes",
            "festival de poesia",
            "tertulia literaria",
            "ruta literaria",
            "premi literari",
            "trobada literaria",
        ),
    ),
    "historia": Interest(
        "art",
        (
            "patrimoni historic",
            "patrimoni arquitectonic",
            "jornades europees de patrimoni",
            "arqueolog",
            "art medieval",
            "edat mitjana",
            "memoria historica",
            "romanic",
            "historia local",
            "conjunt monumental",
            "ruta historica",
            "jornades d.historia",
        ),
        (
            "commemoracions",
            "any gaudi",
        ),
    ),
    "cultura_digital": Interest(
        "art",
        (
            "cultura digital",
            "videojoc",
            "realitat virtual",
            "art digital",
            "new media",
        ),
        ("cultura digital",),
    ),
    # Familia
    "infantil": Interest(
        "familia",
        (
            r"(?<!coral )(?<!cor )(?<!elenc )(?<!parc )(?<!curiositat )(?<!editorial, )infantils?\b",
            "per a families",
            "public familiar",
            "espectacle familiar",
            "concert familiar",
            "nens i nenes",
            "canalla",
            "espectacle de titelles",
            "contacontes",
            "hora del conte",
        ),
        ("infantil",),
    ),
    "joves": Interest(
        "familia",
        (
            "public jove",
            "per a joves",
            "adrecat a joves",
            "adrecada a joves",
            "espai jove",
            "casal de joves",
            r"jovent\b",
            "per a adolescents",
            "public adolescent",
            "public juvenil",
        ),
    ),
    "gent_gran": Interest(
        "familia",
        (
            "gent gran",
            "persones grans",
            "tercera edat",
            "envelliment",
            "casal d.avis",
            "senior",
        ),
    ),
    # Tradición y fiesta
    "cultura_popular": Interest(
        "tradicio",
        (
            "cercavila",
            "castellers",
            "castellera",
            "colla gegantera",
            "gegants i capgrossos",
            "ball de gegants",
            "trobada de gegants",
            "correfoc",
            "ball de diables",
            "colla de diables",
            "bestiari popular",
            "cultura popular catalana",
            "cultura popular i tradicional",
            "ball de bastons",
            "esbart",
            "trabucaire",
            "capgros",
        ),
        ("gegants",),
    ),
    "nadal": Interest(
        "tradicio",
        (
            "de nadal",
            "per nadal",
            "nadales",
            "nadalenc",
            "pessebre",
            r"caga.? tio\b",
            "cagatio",
            "cavalcada",
            "reis mags",
            "pastorets",
            "navidad",
            "christmas",
            "sant esteve",
        ),
        ("nadal",),
    ),
    "festes": Interest(
        "tradicio",
        (
            "festa major",
            "fiesta mayor",
            "revetlla",
            "carnaval",
            "festa d.hivern",
        ),
        ("festes",),
    ),
    "fires": Interest(
        "tradicio",
        (
            "fira (?:de|del|d.)",
            "mercat de nadal",
            "mercat d.artesan",
            "mercadet",
            "mercat de segona ma",
            "mercat ambulant",
        ),
        ("fires i mercats",),
    ),
    # Conocimiento
    "conferencies": Interest(
        "coneixement",
        (
            "xerrada",
            "taula rodona",
            "col.loqui",
            "cicle de conferencies",
            "una conferencia",
            "conferencia de",
            "conferencia a carrec",
            "debat obert",
            "simposi",
            "jornada de debat",
        ),
        ("conferencies",),
    ),
    "ciencia": Interest(
        "coneixement",
        (
            "divulgacio cientifica",
            "museu de la ciencia",
            "ciencia i (?:la )?tecnica",
            "astronomia",
            "observacio d.estrelles",
            "sessio de planetari",
            r"(?:al|el) planetari\b",
            "robotica",
            "experiments cientifics",
            "fira de la ciencia",
            "setmana de la ciencia",
            "nit de la recerca",
            "taller de ciencia",
        ),
    ),
    "cursos": Interest(
        "coneixement",
        (
            "tallers (?:infantils|familiars|creatius|per a|de cuina|d.escriptura)",
            "taller (?:infantil|familiar|creatiu|participatiu|per a|de cuina|de nadal|d.escriptura)",
            "workshop",
            "masterclass",
            "cursos de",
            "classe oberta",
        ),
        ("cursos",),
    ),
    # Fuera de casa
    "rutes": Interest(
        "fora",
        (
            "ruta guiada",
            "rutes guiades",
            "excursio guiada",
            "sortida guiada",
            "excursionis",
            "senderis",
            "itinerari guiat",
            "ruta a peu",
            "passejada guiada",
            "ruta literaria",
            "ruta historica",
        ),
        ("rutes i visites",),
    ),
    "natura": Interest(
        "fora",
        (
            "parc natural",
            "observacio d.ocells",
            "ornitolog",
            "naturalista",
            "jardi botanic",
            "botanica",
            "fauna i (?:la )?flora",
            "flora i (?:la )?fauna",
            "fauna, la flora",
            "biodiversitat",
            "sortida a la natura",
        ),
    ),
    "gastronomia": Interest(
        "fora",
        (
            "gastronom",
            "tast (?:de vi|de vins|d.oli|d.olis|de cervesa|comentat|de formatge)",
            r"tastos\b",
            r"vins\b",
            "vi negre",
            "vi blanc",
            "enoturis",
            "tallers? de cuina",
            "cervesa",
            "maridatge",
            "calcotada",
            "degustacio",
            "showcooking",
            "celler",
        ),
    ),
    "esport_popular": Interest(
        "fora",
        (
            r"cursa (?:popular|de|del|dels|solidaria)\b",
            r"curses\b",
            "caminada popular",
            "caminada nadalenca",
            "marxa popular",
            "bicicletada",
            "pedalada",
            r"trail\b",
            "triatlo",
            "duatlo",
            "sant silvestre",
            "patinada",
            "primer bany",
        ),
    ),
    # Causas y valores
    "feminisme": Interest(
        "causes",
        (
            "feminis",
            r"8m\b",
            r"25n\b",
            "masclis",
            "patriarca",
            "sororitat",
        ),
    ),
    "lgtbi": Interest(
        "causes",
        (
            "lgtb",
            "lgbt",
            "queer",
            r"pride\b",
            r"trans\b",
            "transgener",
            "lesbi",
            r"gai\b",
            r"gais\b",
            r"gay\b",
            "bisexual",
            "no binari",
            "dissidencies sexuals",
        ),
    ),
    "reivindicatiu": Interest(
        "causes",
        (
            "activis",
            "reivindicativ",
            "antirracis",
            "decolonial",
            "anticolonial",
            "memoria democratica",
            "drets humans",
            "protesta",
            "palestin",
            "migrant",
        ),
    ),
    "medi_ambient": Interest(
        "causes",
        (
            "medi ambient",
            "mediambiental",
            "canvi climatic",
            "emergencia climatica",
            "art sostenible",
            "reciclatge",
            "residu zero",
            "agroecolog",
            "plantada d.arbres",
        ),
    ),
    "solidari": Interest(
        "causes",
        (
            r"solidari(?:a|s|es)?\b",
            "benefic",
            "recapte",
            "recollida de",
            "la marato",
            "a benefici",
            "donatius",
            "caritas",
        ),
    ),
    "espiritualitat": Interest(
        "causes",
        (
            r"missa\b",
            r"misses\b",
            "eucaristi",
            "pregaria",
            "meditacio",
            "mindfulness",
            r"ioga\b",
            r"yoga\b",
            "liturg",
            "budis",
            "celebracio religiosa",
            "musica sacra",
            "pelegrinatge",
            "romeria",
            r"processo\b",
        ),
    ),
}


def pattern(keywords: list[str] | tuple[str, ...]) -> re.Pattern[str]:
    """Expresión que encuentra cualquiera de las palabras al principio de una palabra."""
    return re.compile(r"\b(?:" + "|".join(keywords) + ")")


def own_word(word: str) -> str:
    """Una palabra propia del usuario, lista para pattern(): sin acentos y sin caracteres especiales."""
    return re.escape(comun.normalizar(word.strip()))
