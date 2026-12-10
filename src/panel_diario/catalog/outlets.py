"""Catálogo público de medios: grupos, secciones y feeds RSS verificados.

Ajustes ofrece los medios en dos bloques: Actualitat (generalistas, por zona: Catalunya,
Espanya, Europa, Món) y Per temes (Economia, Tecnologia, Ciència, Esports, Cultura, Salut, Clima,
Motor, Videojocs, Cinema, Música, Viatges); después, las secciones (Portades, Política, Economia...).
Cada sección del panel junta el feed de esa sección de cada medio elegido; "portades" es la portada de
cada medio. Feeds comprobados el 9 y el 10-11-2026 y, los de 6.3, el 8-12-2026 (responden,
tienen fecha y noticias recientes); los descartados están en docs/fonts.md.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

# Bloques de Ajustes: los diarios generalistas por zona y los medios especializados por tema
BLOCKS: tuple[str, ...] = ("actualitat", "temes")  # sus nombres, en ui/i18n (medios.bloque.<id>)


@dataclass(frozen=True)
class Group:
    block: str


# Grupos en que Ajustes ofrece los medios, en este orden (sus nombres, en ui/i18n: medios.grupo.<id>)
GROUPS: dict[str, Group] = {
    "catalunya": Group("actualitat"),
    "espanya": Group("actualitat"),
    "europa": Group("actualitat"),
    "mon": Group("actualitat"),
    "economia": Group("temes"),
    "tecnologia": Group("temes"),
    "ia": Group("temes"),
    "ciencia": Group("temes"),
    "esports": Group("temes"),
    "cultura": Group("temes"),
    "salut": Group("temes"),
    "clima": Group("temes"),
    "motor": Group("temes"),
    "videojocs": Group("temes"),
    "cinema": Group("temes"),
    "musica": Group("temes"),
    "viatges": Group("temes"),
}

# Secciones del panel, en el orden en que salen las pestañas (sus ids: el nombre, en ui/i18n, pestanas.<id>;
# config.json solo guarda el id)
SECTIONS: tuple[str, ...] = (
    "portades",
    "politica",
    "economia",
    "internacional",
    "cultura",
    "tecnologia",
    "ia",
    "ciencia",
    "esports",
    "salut",
    "clima",
    "motor",
    "videojocs",
    "cinema",
    "musica",
    "viatges",
)


# Secciones que miran un mes atrás, con los botones «Aquesta setmana / Aquest mes»: en IA, los
# laboratorios publican pocas veces al mes y con 36 h (lo normal) casi nunca saldrían
PERIOD_SECTIONS = {"ia"}
PERIOD_HOURS = 24 * 30
# Etiqueta de los anuncios de los propios laboratorios (fuente original, no un medio que lo cuenta)
OFFICIAL_TAG = "Oficial"


@dataclass(frozen=True)
class Outlet:
    """Un medio: idioma de sus titulares, grupo y feed RSS de cada sección que publica.

    `google_news`: el medio no publica RSS y sus feeds son búsquedas de Google Noticias
    (site:dominio); el panel las lee como agregador y saca el nombre del medio de cada titular.
    """

    name: str
    language: str
    group: str
    feeds: dict[str, str]
    google_news: bool = False


CATALOG: tuple[Outlet, ...] = (
    # --- Catalunya ---
    Outlet(
        "Ara",
        "ca",
        "catalunya",
        {
            "portades": "https://www.ara.cat/rss/",
            "politica": "https://www.ara.cat/rss/politica/",
            "economia": "https://www.ara.cat/rss/economia/",
            "internacional": "https://www.ara.cat/rss/internacional/",
            "cultura": "https://www.ara.cat/rss/cultura/",
            "esports": "https://www.ara.cat/rss/esports/",
        },
    ),
    Outlet(
        "VilaWeb",
        "ca",
        "catalunya",
        {
            "portades": "https://www.vilaweb.cat/feed/",
            "economia": "https://www.vilaweb.cat/categoria/economia/feed/",
            "internacional": "https://www.vilaweb.cat/categoria/mon/feed/",
            "cultura": "https://www.vilaweb.cat/categoria/cultura/feed/",
            "esports": "https://www.vilaweb.cat/categoria/esports/feed/",
        },
    ),
    Outlet("El Nacional.cat", "ca", "catalunya", {"portades": "https://www.elnacional.cat/ca/feed"}),
    Outlet("NacióDigital", "ca", "catalunya", {"portades": "https://www.naciodigital.cat/rss"}),
    Outlet(
        "La Vanguardia",
        "es",
        "catalunya",
        {
            "portades": "https://www.lavanguardia.com/rss/home.xml",
            "politica": "https://www.lavanguardia.com/rss/politica.xml",
            "economia": "https://www.lavanguardia.com/rss/economia.xml",
            "internacional": "https://www.lavanguardia.com/rss/internacional.xml",
            "cultura": "https://www.lavanguardia.com/rss/cultura.xml",
            "tecnologia": "https://www.lavanguardia.com/rss/tecnologia.xml",
            "ciencia": "https://www.lavanguardia.com/rss/ciencia.xml",
            "esports": "https://www.lavanguardia.com/rss/deportes.xml",
            "salut": "https://www.lavanguardia.com/rss/vida/salud.xml",
            "motor": "https://www.lavanguardia.com/rss/motor.xml",
            "viatges": "https://www.lavanguardia.com/rss/comer.xml",
        },
    ),
    Outlet(
        "El Periódico",
        "es",
        "catalunya",
        {
            "portades": "https://www.elperiodico.com/ca/rss/rss_portada.xml",
            "politica": "https://www.elperiodico.com/es/rss/politica/rss.xml",
            "economia": "https://www.elperiodico.com/es/rss/economia/rss.xml",
            "internacional": "https://www.elperiodico.com/es/rss/internacional/rss.xml",
            "cultura": "https://www.elperiodico.com/es/rss/cultura/rss.xml",
            "tecnologia": "https://www.elperiodico.com/es/rss/tecnologia/rss.xml",
            "ciencia": "https://www.elperiodico.com/es/rss/ciencia/rss.xml",
            "esports": "https://www.elperiodico.com/es/rss/deportes/rss.xml",
            "motor": "https://www.elperiodico.com/es/rss/motor/rss.xml",
        },
    ),
    Outlet("Crónica Global", "es", "catalunya", {"portades": "https://cronicaglobal.elespanol.com/rss"}),
    Outlet("La Directa", "ca", "catalunya", {"portades": "https://directa.cat/feed/"}),
    Outlet("El Crític", "ca", "catalunya", {"portades": "https://www.elcritic.cat/feed"}),
    Outlet("3Cat Notícies", "ca", "catalunya", {"portades": "https://api.3cat.cat/noticies?_format=rss"}),
    # El Punt Avui no tiene feed de portada: cualquier nombre que no existe devuelve el de Barcelona
    Outlet(
        "El Punt Avui",
        "ca",
        "catalunya",
        {
            "politica": "https://www.elpuntavui.cat/politica.feed?type=rss",
            "economia": "https://www.elpuntavui.cat/economia.feed?type=rss",
            "cultura": "https://www.elpuntavui.cat/cultura.feed?type=rss",
            "esports": "https://www.elpuntavui.cat/esports.feed?type=rss",
        },
    ),
    Outlet("El Món", "ca", "catalunya", {"portades": "https://elmon.cat/feed/"}),
    Outlet("betevé", "ca", "catalunya", {"portades": "https://beteve.cat/feed/"}),
    Outlet("Regió7", "ca", "catalunya", {"portades": "https://www.regio7.cat/rss/"}),
    Outlet("Diari de Girona", "ca", "catalunya", {"portades": "https://www.diaridegirona.cat/rss/"}),
    # --- Espanya ---
    Outlet(
        "El País",
        "es",
        "espanya",
        {
            "portades": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada",
            "politica": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/espana/portada",
            "economia": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada",
            "internacional": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada",
            "cultura": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/cultura/portada",
            "tecnologia": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/tecnologia/portada",
            "ciencia": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/ciencia/portada",
            "esports": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/deportes/portada",
            "salut": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/salud-y-bienestar/portada",
            "clima": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/clima-y-medio-ambiente/portada",
            "viatges": "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/gastronomia/portada",
        },
    ),
    Outlet(
        "El Mundo",
        "es",
        "espanya",
        {
            "portades": "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml",
            "politica": "https://e00-elmundo.uecdn.es/elmundo/rss/espana.xml",
            "economia": "https://e00-elmundo.uecdn.es/elmundo/rss/economia.xml",
            "internacional": "https://e00-elmundo.uecdn.es/elmundo/rss/internacional.xml",
            "cultura": "https://e00-elmundo.uecdn.es/elmundo/rss/cultura.xml",
            "ciencia": "https://e00-elmundo.uecdn.es/elmundo/rss/ciencia.xml",
        },
    ),
    Outlet(
        "ABC",
        "es",
        "espanya",
        {
            "portades": "https://www.abc.es/rss/2.0/portada/",
            "politica": "https://www.abc.es/rss/2.0/espana/",
            "economia": "https://www.abc.es/rss/2.0/economia/",
            "internacional": "https://www.abc.es/rss/2.0/internacional/",
            "cultura": "https://www.abc.es/rss/2.0/cultura/",
            "tecnologia": "https://www.abc.es/rss/2.0/tecnologia/",
            "ciencia": "https://www.abc.es/rss/2.0/ciencia/",
            "esports": "https://www.abc.es/rss/2.0/deportes/",
        },
    ),
    Outlet(
        "La Razón",
        "es",
        "espanya",
        {
            "portades": "https://www.larazon.es/?outputType=xml",
            "politica": "https://www.larazon.es/espana/?outputType=xml",
            "economia": "https://www.larazon.es/economia/?outputType=xml",
            "internacional": "https://www.larazon.es/internacional/?outputType=xml",
            "cultura": "https://www.larazon.es/cultura/?outputType=xml",
            "tecnologia": "https://www.larazon.es/tecnologia/?outputType=xml",
            "ciencia": "https://www.larazon.es/ciencia/?outputType=xml",
            "esports": "https://www.larazon.es/deportes/?outputType=xml",
        },
    ),
    Outlet(
        "eldiario.es",
        "es",
        "espanya",
        {
            "portades": "https://www.eldiario.es/rss/",
            "politica": "https://www.eldiario.es/rss/politica/",
            "economia": "https://www.eldiario.es/rss/economia/",
            "internacional": "https://www.eldiario.es/rss/internacional/",
            "cultura": "https://www.eldiario.es/rss/cultura/",
            "tecnologia": "https://www.eldiario.es/rss/tecnologia/",
            "ciencia": "https://www.eldiario.es/rss/ciencia/",
        },
    ),
    Outlet(
        "El Confidencial",
        "es",
        "espanya",
        {
            "portades": "https://rss.elconfidencial.com/espana/",
            "economia": "https://rss.elconfidencial.com/economia/",
            "internacional": "https://rss.elconfidencial.com/mundo/",
            "cultura": "https://rss.elconfidencial.com/cultura/",
            "tecnologia": "https://rss.elconfidencial.com/tecnologia/",
            "esports": "https://rss.elconfidencial.com/deportes/",
        },
    ),
    Outlet(
        "El Español",
        "es",
        "espanya",
        {
            "portades": "https://www.elespanol.com/rss/",
            "politica": "https://www.elespanol.com/rss/espana/",
            "economia": "https://www.elespanol.com/rss/invertia/",
        },
    ),
    Outlet(
        "20minutos",
        "es",
        "espanya",
        {
            "portades": "https://www.20minutos.es/rss/",
            "politica": "https://www.20minutos.es/rss/nacional/",
            "economia": "https://www.20minutos.es/rss/economia/",
            "internacional": "https://www.20minutos.es/rss/internacional/",
            "cultura": "https://www.20minutos.es/rss/cultura/",
            "tecnologia": "https://www.20minutos.es/rss/tecnologia/",
            "ciencia": "https://www.20minutos.es/rss/ciencia/",
            "esports": "https://www.20minutos.es/rss/deportes/",
        },
    ),
    Outlet("Libertad Digital", "es", "espanya", {"portades": "https://feeds2.feedburner.com/libertaddigital/portada"}),
    Outlet(
        "El Salto",
        "es",
        "espanya",
        {
            "portades": "https://www.elsaltodiario.com/general/feed",
            "politica": "https://www.elsaltodiario.com/politica/feed",
            "tecnologia": "https://www.elsaltodiario.com/tecnologia/feed",
        },
    ),
    Outlet(
        "Europa Press",
        "es",
        "espanya",
        {
            "portades": "https://www.europapress.es/rss/rss.aspx",
            "internacional": "https://www.europapress.es/rss/rss.aspx?ch=69",
        },
    ),
    Outlet("infoLibre", "es", "espanya", {"portades": "https://www.infolibre.es/rss"}),
    Outlet("The Objective", "es", "espanya", {"portades": "https://theobjective.com/feed/"}),
    Outlet("El Debate", "es", "espanya", {"portades": "https://www.eldebate.com/rss/home.xml"}),
    Outlet("Newtral", "es", "espanya", {"portades": "https://www.newtral.es/feed/"}),
    # --- Europa ---
    Outlet(
        "BBC News",
        "en",
        "europa",
        {
            "portades": "https://feeds.bbci.co.uk/news/rss.xml",
            "politica": "https://feeds.bbci.co.uk/news/politics/rss.xml",
            "economia": "https://feeds.bbci.co.uk/news/business/rss.xml",
            "internacional": "https://feeds.bbci.co.uk/news/world/rss.xml",
            "cultura": "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
            "tecnologia": "https://feeds.bbci.co.uk/news/technology/rss.xml",
            "ciencia": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
            "esports": "https://feeds.bbci.co.uk/sport/rss.xml",
        },
    ),
    Outlet(
        "The Guardian",
        "en",
        "europa",
        {
            "portades": "https://www.theguardian.com/international/rss",
            "politica": "https://www.theguardian.com/politics/rss",
            "economia": "https://www.theguardian.com/business/rss",
            "internacional": "https://www.theguardian.com/world/rss",
            "cultura": "https://www.theguardian.com/culture/rss",
            "tecnologia": "https://www.theguardian.com/technology/rss",
            "ciencia": "https://www.theguardian.com/science/rss",
            "esports": "https://www.theguardian.com/sport/rss",
            "clima": "https://www.theguardian.com/environment/rss",
        },
    ),
    Outlet(
        "Le Monde",
        "fr",
        "europa",
        {
            "portades": "https://www.lemonde.fr/rss/une.xml",
            "politica": "https://www.lemonde.fr/politique/rss_full.xml",
            "economia": "https://www.lemonde.fr/economie/rss_full.xml",
            "internacional": "https://www.lemonde.fr/international/rss_full.xml",
            "cultura": "https://www.lemonde.fr/culture/rss_full.xml",
            "tecnologia": "https://www.lemonde.fr/pixels/rss_full.xml",
            "ciencia": "https://www.lemonde.fr/sciences/rss_full.xml",
            "esports": "https://www.lemonde.fr/sport/rss_full.xml",
        },
    ),
    Outlet(
        "Le Figaro",
        "fr",
        "europa",
        {
            "portades": "https://www.lefigaro.fr/rss/figaro_actualites.xml",
            "internacional": "https://www.lefigaro.fr/rss/figaro_international.xml",
        },
    ),
    Outlet("Politico Europe", "en", "europa", {"portades": "https://www.politico.eu/feed/"}),
    Outlet("Euronews", "es", "europa", {"portades": "https://es.euronews.com/rss"}),
    Outlet("DW", "es", "europa", {"portades": "https://rss.dw.com/rdf/rss-sp-all"}),
    # --- Món ---
    Outlet(
        "The New York Times",
        "en",
        "mon",
        {
            "portades": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
            "politica": "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml",
            "economia": "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
            "internacional": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
            "cultura": "https://rss.nytimes.com/services/xml/rss/nyt/Arts.xml",
            "tecnologia": "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml",
            "ciencia": "https://rss.nytimes.com/services/xml/rss/nyt/Science.xml",
        },
    ),
    Outlet("The Washington Post", "en", "mon", {"portades": "https://feeds.washingtonpost.com/rss/world"}),
    Outlet(
        "Fox News",
        "en",
        "mon",
        {
            "portades": "https://moxie.foxnews.com/google-publisher/latest.xml",
            "internacional": "https://moxie.foxnews.com/google-publisher/world.xml",
        },
    ),
    Outlet("Al Jazeera", "en", "mon", {"portades": "https://www.aljazeera.com/xml/rss/all.xml"}),
    Outlet("BBC Mundo", "es", "mon", {"portades": "https://feeds.bbci.co.uk/mundo/rss.xml"}),
    Outlet("France 24", "es", "mon", {"portades": "https://www.france24.com/es/rss"}),
    Outlet("The Economist", "en", "mon", {"portades": "https://www.economist.com/the-world-this-week/rss.xml"}),
    Outlet("Clarín", "es", "mon", {"portades": "https://www.clarin.com/rss/lo-ultimo/"}),
    Outlet(
        "AP News",
        "en",
        "mon",
        {"portades": "https://news.google.com/rss/search?q=site%3Aapnews.com&hl=en-US&gl=US&ceid=US:en"},
        google_news=True,
    ),
    Outlet("Infobae", "es", "mon", {"portades": "https://www.infobae.com/arc/outboundfeeds/rss/"}),
    Outlet("South China Morning Post", "en", "mon", {"portades": "https://www.scmp.com/rss/91/feed"}),
    # --- Economia ---
    Outlet(
        "Cinco Días",
        "es",
        "economia",
        {"economia": "https://feeds.elpais.com/mrss-s/pages/ep/site/cincodias.elpais.com/portada"},
    ),
    Outlet("Economía Digital", "es", "economia", {"economia": "https://www.economiadigital.es/feed/"}),
    Outlet("Investing.com", "es", "economia", {"economia": "https://es.investing.com/rss/news.rss"}),
    Outlet("Financial Times", "en", "economia", {"economia": "https://www.ft.com/rss/home"}),
    Outlet("Bloomberg", "en", "economia", {"economia": "https://feeds.bloomberg.com/markets/news.rss"}),
    Outlet(
        "The Wall Street Journal",
        "en",
        "economia",
        {"economia": "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain"},
    ),
    # --- Tecnologia ---
    # Los que tienen sección de IA la ofrecen también en la pestaña IA (comprobados el 26-11-2026)
    Outlet(
        "Xataka",
        "es",
        "tecnologia",
        {
            "tecnologia": "https://www.xataka.com/feedburner.xml",
            "ia": "https://www.xataka.com/tag/inteligencia-artificial/rss2.xml",
        },
    ),
    Outlet("Genbeta", "es", "tecnologia", {"tecnologia": "https://www.genbeta.com/feedburner.xml"}),
    Outlet(
        "The Verge",
        "en",
        "tecnologia",
        {
            "tecnologia": "https://www.theverge.com/rss/index.xml",
            "ia": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        },
    ),
    Outlet(
        "Wired",
        "en",
        "tecnologia",
        {"tecnologia": "https://www.wired.com/feed/rss", "ia": "https://www.wired.com/feed/tag/ai/latest/rss"},
    ),
    Outlet(
        "Ars Technica",
        "en",
        "tecnologia",
        {"tecnologia": "https://feeds.arstechnica.com/arstechnica/index", "ia": "https://arstechnica.com/ai/feed/"},
    ),
    Outlet(
        "TechCrunch",
        "en",
        "tecnologia",
        {
            "tecnologia": "https://techcrunch.com/feed/",
            "ia": "https://techcrunch.com/category/artificial-intelligence/feed/",
        },
    ),
    Outlet("Engadget", "en", "tecnologia", {"tecnologia": "https://www.engadget.com/rss.xml"}),
    Outlet(
        "MIT Technology Review",
        "en",
        "tecnologia",
        {
            "tecnologia": "https://www.technologyreview.com/feed/",
            "ia": "https://www.technologyreview.com/topic/artificial-intelligence/feed",
        },
    ),
    Outlet("Hacker News", "en", "tecnologia", {"tecnologia": "https://hnrss.org/frontpage"}),
    # --- Laboratoris d'IA: sus propios anuncios (comprobados el 26-11-2026). Anthropic y Mistral no
    # publican RSS: Google Noticias en inglés (en catalán, la búsqueda por dominio sale vacía) ---
    Outlet("OpenAI", "en", "ia", {"ia": "https://openai.com/news/rss.xml"}),
    Outlet(
        "Anthropic",
        "en",
        "ia",
        {"ia": "https://news.google.com/rss/search?q=site%3Aanthropic.com&hl=en-US&gl=US&ceid=US:en"},
        google_news=True,
    ),
    Outlet("Google DeepMind", "en", "ia", {"ia": "https://deepmind.google/blog/rss.xml"}),
    Outlet("Google AI", "en", "ia", {"ia": "https://blog.google/technology/ai/rss/"}),
    Outlet(
        "Mistral AI",
        "en",
        "ia",
        {"ia": "https://news.google.com/rss/search?q=site%3Amistral.ai&hl=en-US&gl=US&ceid=US:en"},
        google_news=True,
    ),
    Outlet("Hugging Face", "en", "ia", {"ia": "https://huggingface.co/blog/feed.xml"}),
    # --- Ciència ---
    Outlet("Nature", "en", "ciencia", {"ciencia": "https://www.nature.com/nature.rss"}),
    Outlet("Muy Interesante", "es", "ciencia", {"ciencia": "https://www.muyinteresante.com/feed/"}),
    Outlet("ScienceDaily", "en", "ciencia", {"ciencia": "https://www.sciencedaily.com/rss/all.xml"}),
    Outlet(
        "Scientific American",
        "en",
        "ciencia",
        {"ciencia": "https://www.scientificamerican.com/platform/syndication/rss/"},
    ),
    Outlet("Quanta Magazine", "en", "ciencia", {"ciencia": "https://www.quantamagazine.org/feed/"}),
    # --- Esports ---
    Outlet("Mundo Deportivo", "es", "esports", {"esports": "https://www.mundodeportivo.com/rss/home.xml"}),
    Outlet("Marca", "es", "esports", {"esports": "https://e00-marca.uecdn.es/rss/portada.xml"}),
    Outlet("AS", "es", "esports", {"esports": "https://feeds.as.com/mrss-s/pages/as/site/as.com/portada/"}),
    Outlet("Motorsport.com", "en", "esports", {"esports": "https://www.motorsport.com/rss/all/news/"}),
    # --- Cultura i revistes ---
    Outlet(
        "Time Out Barcelona",
        "ca",
        "cultura",
        {"cultura": "https://news.google.com/rss/search?q=site%3Atimeout.cat&hl=ca&gl=ES&ceid=ES:ca"},
        google_news=True,
    ),
    Outlet("Jot Down", "es", "cultura", {"cultura": "https://www.jotdown.es/feed/"}),
    Outlet("Sàpiens", "ca", "cultura", {"cultura": "https://www.sapiens.cat/uploads/feeds/feed_sapiens_ca.xml"}),
    Outlet("The Atlantic", "en", "cultura", {"portades": "https://www.theatlantic.com/feed/all/"}),
    Outlet("The New Yorker", "en", "cultura", {"cultura": "https://www.newyorker.com/feed/everything"}),
    Outlet(
        "Rolling Stone",
        "en",
        "cultura",
        {"cultura": "https://www.rollingstone.com/feed/", "musica": "https://www.rollingstone.com/music/feed/"},
    ),
    # --- Salut (6.3) ---
    Outlet("Redacción Médica", "es", "salut", {"salut": "https://www.redaccionmedica.com/rss"}),
    Outlet("ConSalud", "es", "salut", {"salut": "https://www.consalud.es/rss"}),
    Outlet("STAT", "en", "salut", {"salut": "https://www.statnews.com/feed/"}),
    # --- Clima i medi ambient ---
    Outlet("Climática", "es", "clima", {"clima": "https://climatica.coop/feed/"}),
    Outlet("Carbon Brief", "en", "clima", {"clima": "https://www.carbonbrief.org/feed/"}),
    Outlet("Inside Climate News", "en", "clima", {"clima": "https://insideclimatenews.org/feed/"}),
    # --- Motor ---
    Outlet("Motorpasión", "es", "motor", {"motor": "https://www.motorpasion.com/feedburner.xml"}),
    Outlet("Diariomotor", "es", "motor", {"motor": "https://www.diariomotor.com/feed/"}),
    # --- Videojocs ---
    Outlet("Vandal", "es", "videojocs", {"videojocs": "https://vandal.elespanol.com/xml.cgi"}),
    Outlet("3DJuegos", "es", "videojocs", {"videojocs": "https://www.3djuegos.com/feedburner.xml"}),
    Outlet("IGN España", "es", "videojocs", {"videojocs": "https://es.ign.com/feed.xml"}),
    Outlet("Polygon", "en", "videojocs", {"videojocs": "https://www.polygon.com/rss/index.xml"}),
    # --- Cinema i sèries ---
    Outlet("Fotogramas", "es", "cinema", {"cinema": "https://www.fotogramas.es/rss/all.xml/"}),
    Outlet("Espinof", "es", "cinema", {"cinema": "https://www.espinof.com/feedburner.xml"}),
    Outlet("SensaCine", "es", "cinema", {"cinema": "https://www.sensacine.com/rss/noticias.xml"}),
    Outlet("Variety", "en", "cinema", {"cinema": "https://variety.com/feed/"}),
    # --- Música ---
    Outlet("Mondo Sonoro", "es", "musica", {"musica": "https://www.mondosonoro.com/feed/"}),
    Outlet("Enderrock", "ca", "musica", {"musica": "https://www.enderrock.cat/rss"}),
    Outlet("Jenesaispop", "es", "musica", {"musica": "https://jenesaispop.com/feed/"}),
    Outlet("Pitchfork", "en", "musica", {"musica": "https://pitchfork.com/feed/feed-news/rss"}),
    # --- Viatges i gastronomia ---
    Outlet("Directo al Paladar", "es", "viatges", {"viatges": "https://www.directoalpaladar.com/feedburner.xml"}),
    Outlet("Condé Nast Traveler", "es", "viatges", {"viatges": "https://www.traveler.es/feed/rss"}),
)


def find(name: str) -> Outlet | None:
    """El medio del catálogo con ese nombre exacto."""
    return next((o for o in CATALOG if o.name == name), None)


def sources_for(section: str, names: Iterable[str]) -> list[dict]:
    """Fuentes de config.json para una sección: el feed de esa sección de cada medio elegido."""
    elegidos = set(names)
    return [
        {"nombre": o.name, "url": o.feeds[section], "idioma": o.language}
        | ({"agregador": True} if o.google_news else {})
        | ({"horas_max": PERIOD_HOURS} if section in PERIOD_SECTIONS else {})
        | ({"tema": OFFICIAL_TAG} if o.group == "ia" else {})
        for o in CATALOG
        if o.name in elegidos and section in o.feeds
    ]
