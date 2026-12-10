# Catálogo de medios

El catálogo ([`catalog/outlets.py`](../src/panel_diario/catalog/outlets.py)) guarda, de cada medio, su idioma, su grupo y el feed RSS de cada sección que publica. Ajustes ofrece los medios en dos bloques, **Actualitat** (diarios generalistas por zona: Catalunya, Espanya, Europa, Món) y **Per temes** (medios especializados: Economia, Tecnologia, Laboratoris d'IA, Ciència, Esports, Cultura i revistes y, desde 6.3, Salut, Clima i medi ambient, Motor, Videojocs, Cinema i sèries, Música, Viatges i gastronomia), y después las secciones; cada sección del panel junta el feed de esa sección de cada medio elegido. **Portades** es la portada de cada medio: el panel agrupa la misma noticia publicada por varios medios y pone primero las que salen en más.

La selección busca variedad: medios de distintos países, idiomas y líneas editoriales, generalistas, temáticos y revistas. El panel no etiqueta ninguna orientación: cada titular lleva solo el nombre del medio.

## Medios y secciones

Comprobados el 9 de noviembre de 2026 (los añadidos a Economia, Ciència y Esports, el 10): cada feed responde, es RSS válido, sus noticias llevan fecha y la más reciente es de los últimos 3 días (14 en Cultura, Ciència y revistas, que publican menos). Los de 6.3, el 7 y el 8 de diciembre de 2026: la más reciente, de menos de 7 días.

«totes» son las nueve secciones de antes de 6.3 (de Portades a Esports); las de 6.3 se nombran aparte.

## Actualitat

### Catalunya

| Mitjà | Idioma | Seccions |
|---|---|---|
| Ara | català | Portades, Política, Economia, Internacional, Cultura, Esports |
| VilaWeb | català | Portades, Economia, Internacional, Cultura, Esports |
| El Nacional.cat | català | Portades |
| NacióDigital | català | Portades |
| La Vanguardia | castellà | totes, Salut, Motor, Viatges (Comer) |
| El Periódico | castellà | totes, Motor |
| Crónica Global | castellà | Portades |
| La Directa | català | Portades |
| El Crític | català | Portades |
| 3Cat Notícies | català | Portades |
| El Punt Avui | català | Política, Economia, Cultura, Esports (sin feed de portada: cualquier nombre que no existe devuelve el de Barcelona) |
| El Món | català | Portades |
| betevé | català | Portades |
| Regió7 | català | Portades |
| Diari de Girona | català | Portades |

### Espanya

| Mitjà | Idioma | Seccions |
|---|---|---|
| El País | castellà | totes, Salut, Clima, Viatges (gastronomía) |
| El Mundo | castellà | Portades, Política, Economia, Internacional, Cultura, Ciència |
| ABC | castellà | totes |
| La Razón | castellà | totes |
| eldiario.es | castellà | Portades, Política, Economia, Internacional, Cultura, Tecnologia, Ciència |
| El Confidencial | castellà | Portades, Economia, Internacional, Cultura, Tecnologia, Esports |
| El Español | castellà | Portades, Política, Economia |
| 20minutos | castellà | totes |
| Libertad Digital | castellà | Portades |
| El Salto | castellà | Portades, Política, Tecnologia |
| Europa Press | castellà | Portades, Internacional |
| infoLibre | castellà | Portades |
| The Objective | castellà | Portades |
| El Debate | castellà | Portades |
| Newtral | castellà | Portades |

### Europa

| Mitjà | Idioma | Seccions |
|---|---|---|
| BBC News | anglès | totes |
| The Guardian | anglès | totes, Clima |
| Le Monde | francès | totes |
| Le Figaro | francès | Portades, Internacional |
| Politico Europe | anglès | Portades |
| Euronews | castellà | Portades |
| DW | castellà | Portades |

### Món

| Mitjà | Idioma | Seccions |
|---|---|---|
| The New York Times | anglès | Portades, Política, Economia, Internacional, Cultura, Tecnologia, Ciència |
| The Washington Post | anglès | Portades |
| Fox News | anglès | Portades, Internacional |
| Al Jazeera | anglès | Portades |
| BBC Mundo | castellà | Portades |
| France 24 | castellà | Portades |
| The Economist | anglès | Portades |
| Clarín | castellà | Portades |
| AP News | anglès | Portades (Google Noticias: no publica RSS) |
| Infobae | castellà | Portades |
| South China Morning Post | anglès | Portades |

## Per temes

### Economia

| Mitjà | Idioma | Seccions |
|---|---|---|
| Cinco Días | castellà | Economia |
| Economía Digital | castellà | Economia |
| Investing.com | castellà | Economia |
| Financial Times | anglès | Economia |
| Bloomberg | anglès | Economia |
| The Wall Street Journal | anglès | Economia (el feed de mercados de Dow Jones; los antiguos están abandonados) |

### Tecnologia

| Mitjà | Idioma | Seccions |
|---|---|---|
| Xataka | castellà | Tecnologia, IA |
| Genbeta | castellà | Tecnologia |
| The Verge | anglès | Tecnologia, IA |
| Wired | anglès | Tecnologia, IA |
| Ars Technica | anglès | Tecnologia, IA |
| TechCrunch | anglès | Tecnologia, IA |
| Engadget | anglès | Tecnologia |
| MIT Technology Review | anglès | Tecnologia, IA |
| Hacker News | anglès | Tecnologia |

### Laboratoris d'IA

Comprobados el 26 de noviembre de 2026. Sus anuncios salen en la pestaña IA con la etiqueta «Oficial»; esa pestaña lee hasta 30 días atrás (con «Aquesta setmana / Aquest mes»), porque los laboratorios publican pocas veces al mes. Anthropic y Mistral no publican RSS: Google Noticias en inglés (en catalán, la búsqueda por dominio sale vacía).

| Mitjà | Idioma | Seccions |
|---|---|---|
| OpenAI | anglès | IA |
| Anthropic | anglès | IA (Google Noticias) |
| Google DeepMind | anglès | IA |
| Google AI | anglès | IA |
| Mistral AI | anglès | IA (Google Noticias) |
| Hugging Face | anglès | IA |

### Ciència

| Mitjà | Idioma | Seccions |
|---|---|---|
| Nature | anglès | Ciència |
| Muy Interesante | castellà | Ciència |
| ScienceDaily | anglès | Ciència |
| Scientific American | anglès | Ciència |
| Quanta Magazine | anglès | Ciència |

### Esports

| Mitjà | Idioma | Seccions |
|---|---|---|
| Mundo Deportivo | castellà | Esports |
| Marca | castellà | Esports |
| AS | castellà | Esports |
| Motorsport.com | anglès | Esports |

### Cultura i revistes

| Mitjà | Idioma | Seccions |
|---|---|---|
| Time Out Barcelona | català | Cultura (por Google Noticias: no publica RSS) |
| Jot Down | castellà | Cultura |
| Sàpiens | català | Cultura |
| The Atlantic | anglès | Portades |
| The New Yorker | anglès | Cultura |
| Rolling Stone | anglès | Cultura, Música |

### Salut, Clima, Motor, Videojocs, Cinema i sèries, Música, Viatges i gastronomia (6.3)

Cada pestaña junta de 3 a 5 medios: los especializados de abajo y las secciones de los generalistas (La Vanguardia, El Periódico, El País, The Guardian, Rolling Stone).

| Mitjà | Idioma | Seccions |
|---|---|---|
| Redacción Médica | castellà | Salut |
| ConSalud | castellà | Salut |
| STAT | anglès | Salut |
| Climática | castellà | Clima |
| Carbon Brief | anglès | Clima |
| Inside Climate News | anglès | Clima |
| Motorpasión | castellà | Motor |
| Diariomotor | castellà | Motor |
| Vandal | castellà | Videojocs |
| 3DJuegos | castellà | Videojocs |
| IGN España | castellà | Videojocs |
| Polygon | anglès | Videojocs |
| Fotogramas | castellà | Cinema i sèries |
| Espinof | castellà | Cinema i sèries |
| SensaCine | castellà | Cinema i sèries |
| Variety | anglès | Cinema i sèries |
| Mondo Sonoro | castellà | Música |
| Enderrock | català | Música |
| Jenesaispop | castellà | Música |
| Pitchfork | anglès | Música |
| Directo al Paladar | castellà | Viatges i gastronomia |
| Condé Nast Traveler | castellà | Viatges i gastronomia |

## Medios que no están

Comprobados el mismo día; se pueden añadir con «Un altre…» si se encuentra un feed que funcione.

- **Sin RSS que funcione**: Público, El Temps, CTXT, Vozpópuli (403), Segre (comprobados de nuevo el 7-12-2026), Agencia SINC, National Geographic España (403), elEconomista (403), New Scientist (406), Via Empresa (404), Relevo (404), ESPN (no devuelve noticias).
- **De pago o bloqueados**: The Telegraph (402; de nuevo el 7-12-2026), La Razón respondía 503 a sus antiguas direcciones (se usan las de `?outputType=xml`).
- **Abandonados** (la última noticia tiene meses o años): RTVE (sin noticias nuevas desde 2022, el 7-12-2026), la sección de salud antigua de La Vanguardia (`rss/salud.xml`, de hace un año; la buena es `rss/vida/salud.xml`), CNN, los feeds antiguos de The Wall Street Journal, Corriere della Sera.
- **Poco actualizados o vacíos**: Der Spiegel International (la última noticia tenía 6,9 días el 7-12-2026), Expansión (casi una semana sin noticias), Sport (sus noticias no llevan fecha), L'Esportiu, las secciones de ciencia de El Confidencial y Ara, deportes de El Mundo y The New York Times, política de VilaWeb y El Nacional, el blog de Meta AI (por Google Noticias, la última noticia tenía 25 días el 26-11-2026).

## Identificación de las peticiones

Los feeds se piden con el User-Agent de un navegador: algunos medios rechazan el resto. The Guardian hace justo lo contrario (403 al de navegador, 200 al del panel, comprobado el 2026-12-04): ante un 403, la petición se repite una vez con el User-Agent propio del panel.

## Para añadir o corregir un medio

1. Comprueba que el feed responde y tiene noticias recientes (`uv run python -m panel_diario.probar_fuentes` con el medio en tu config.json).
2. Añádelo a `CATALOG` en `catalog/outlets.py`, con el feed de cada sección que publique.
3. Actualiza este documento con la fecha de la comprobación.
