# Configuración (`config.json`)

Lo normal es configurar el panel en **Ajustes** (se abre sola la primera vez, en modo guiado; después, el botón ⚙ del panel o el icono junto al reloj → **Ajustes**). Lo que se guarda allí se aplica al momento, sin reiniciar. Esta página es la referencia para quien prefiera editar `config.json` a mano: Ajustes › Avanzado → «Obre config.json». Después de cambiarlo a mano, sal del panel y vuelve a abrirlo.

`config.json` vive en la raíz del proyecto y **no se sube a git** (está en `.gitignore`, igual que todas sus copias `config.json*.bak`); la plantilla pública es `config.example.json`. Si está mal escrito (una coma de más, unas comillas sin cerrar), el panel no arranca y dice en qué línea está el error. Cada vez que Ajustes guarda, deja una copia de la versión anterior en `config.json.bak`.

`config_version` dice en qué formato está escrito. Al arrancar, el panel pone al día un `config.json` antiguo (de la 5.x, sin `config_version`) y guarda antes una copia intacta en `config.json.v1.bak`: el idioma se queda en catalán, se quita la traducción automática de noticias (`traduccio`), las pestañas del catálogo pierden su nombre fijo en catalán (lo toman del idioma del panel) y las secciones conservan el orden de la 5.x. Uno de la 6.0 (versión 2) pasa a la 3 con una copia en `config.json.v2.bak`: «Borsa» se reparte en las listas de mercado (los índices a `indices`, el bitcoin a `cripto` con el mismo símbolo, las listas del día a `acciones`) y el ETF de las caídas pasa a ser el primero de `etf` y el primer valor seguido, con sus niveles. Uno de la 6.1 o la 6.2 (versión 3) pasa a la 4 con una copia en `config.json.v3.bak`: las caídas salen de `secciones.orden` y `secciones.ocultas`, porque ya no tienen tarjeta propia; los valores seguidos y sus niveles no cambian. Un `config.json` antiguo pasa por todos los pasos seguidos. No hace falta tocarlo a mano.

## Qué funciona sin claves

Tiempo, avisos meteorológicos, noticias, deportes, bolsa, el ETF propio, el precio de la luz, el aire y el polen y los carburantes funcionan sin ninguna clave. La agenda necesita su dirección iCal. Las secciones sin configurar no se muestran, y el pie del panel dice cuáles faltan.

## Ubicación y avisos

- `ubicacion`: `nombre` de tu ciudad, coordenadas (`lat`, `lon`) y `zona_horaria` (formato IANA, p. ej. `Europe/Madrid`).
- `avisos_meteo.zonas`: parte del nombre de tu zona tal como la publica MeteoAlarm (normalmente el de tu provincia). `zonas_excluir` descarta zonas que contengan esos textos. El `feed` termina en el país (`...-spain`, `...-france`…).

## Agenda (Google Calendar, Outlook, iCloud)

Ajustes explica dónde está la dirección en cada calendario y la comprueba antes de guardarla. Se acepta `https://` y `webcal://` (iCloud), que se guarda como `https://`. La dirección es secreta: nunca se escribe en el log ni en los avisos del panel.

En Google Calendar, desde el ordenador: abre Google Calendar → ⚙ Configuración → en la izquierda, tu calendario → "Integrar el calendario" → copia la **"Dirección secreta en formato iCal"** (acaba en `.ics`). Pégala en `agenda.ical_urls`; puedes poner varias.

**Es privada**: quien la tenga puede ver tu calendario. No la compartas; si se filtra, regenérala en el mismo sitio.

## El teu dia a dia (`llum`, `aire`, `carburants`)

Ajustes las agrupa en «Casa», con una casilla para cada una. Las tres vienen apagadas en la plantilla.

- `llum.activa`: el precio de la luz (PVPC, la tarifa regulada) de cada hora de hoy, en €/kWh: el de ahora, la media del día, la hora más barata y la más cara, y las tres más baratas. API pública de Red Eléctrica (apidatos.ree.es), sin clave. Precios de la península.
- `aire.activa`: la calidad del aire (índice europeo, de «Bona» a «Extremadament dolenta») y el polen de hoy en la ubicación del panel. API de calidad del aire de Open-Meteo, sin clave. El polen solo existe en Europa y en temporada; los niveles (baix, moderat, alt: menos de 10, de 10 a 50 y más de 50 granos/m³) son orientativos e iguales para todos los pólenes.
- `carburants`: precio medio de la gasolina 95, la gasolina 98 y el diésel entre las gasolineras a menos de 10 km de la ubicación (si no hay ninguna, el de toda la provincia). En Ajustes es solo una casilla. `provincia` es el código de provincia del Ministerio (`08` Barcelona, `17` Girona…; lista en [`catalog/fuel.py`](../src/panel_diario/catalog/fuel.py)), y Ajustes lo saca de la ciudad del tiempo. El nombre de la provincia sale en el idioma del panel: en catalán, el catalán; en castellano e inglés, el oficial en castellano. API pública de precios de carburantes del Ministerio, sin clave, solo España.

## Plans (`plans`)

Exposiciones, conciertos, charlas, festivales y espectáculos de los próximos días cerca de la ubicación del panel (solo Cataluña), de la [Agenda Cultural de Catalunya](https://analisi.transparenciacatalunya.cat/d/rhpv-yr4f) (dades obertes de la Generalitat, sin clave). Como todas las secciones del panel, sale plegada (título, número de planes y ▸); al pulsar el título se despliega. Tiene dos vistas: «Per a tu», con los planes que coinciden con los interesos, y «Tot», la agenda entera (primero lo que dura pocos días; las exposiciones largas, detrás).

- `activa`: mostrar la sección.
- `radi_km`: distancia máxima desde la ubicación (20 por defecto): desde un municipio del área metropolitana entran la ciudad grande y las de alrededor (desde Sant Cugat, Barcelona, Sabadell, Terrassa, Rubí…).
- `dies`: cuántos días hacia delante (7 por defecto).
- `interessos`: ids de [`catalog/interests.py`](../src/panel_diario/catalog/interests.py): 45 intereses en 8 familias (música, escena, arte y letras, familia, tradición y fiesta, conocimiento, fuera de casa, y causas y valores), como `classica`, `teatre`, `infantil`, `nadal`, `gastronomia` o `lgtbi`. Un plan tiene un interés si su categoría de la Agenda es una de las del interés (por ejemplo, `dansa` o `rutes i visites`) o si alguna de sus palabras sale en el título, el subtítulo, la descripción o las categorías. Los ids de 6.2 no cambian; un id que ya no existe se ignora.
- `paraules`: palabras propias que también cuentan como interés (`["jazz", "cinema japonès"]`).

La Agenda la alimentan los equipamientos y los ayuntamientos: museos, centros de arte, teatros, salas de conciertos, ateneos… La escena de clubes casi no está.

## Esports (`esports`)

- `equips`: lista de equipos con `lliga` (ruta de ESPN de su competición, p. ej. `soccer/esp.1`), `id` (identificador de ESPN) y `nom`. En Ajustes se elige el deporte en un desplegable y debajo salen **todos sus equipos** en una lista con buscador, sin elegir competición: se marca el equipo y ya está. La lista junta los equipos de todas las competiciones del deporte de [`catalog/sports.py`](../src/panel_diario/catalog/sports.py): fútbol (LaLiga, Hypermotion, Liga F, Premier, Championship, Serie A, Bundesliga, Ligue 1, Portugal, Países Bajos, Argentina, Brasil, México, MLS, Saudi Pro League, Copa Libertadores, Champions, Europa League, Conference League, Champions femenina y Copa del Rey), baloncesto (NBA, WNBA y la NCAA masculina, con sus 365 equipos), fútbol americano (NFL), hockey sobre hielo (NHL) y béisbol (MLB). Un equipo que juega varias competiciones sale una vez y se guarda con la primera de la lista (su liga).
- **Un altre…** (última opción del desplegable): se escribe el nombre de cualquier equipo, de cualquier deporte, y se busca en ESPN. Solo se ofrecen los que tienen partidos publicados; se guardan con su competición de ESPN (`lliga`, p. ej. `soccer/sco.1`) y su nombre (`competicio`).
- En fútbol se muestran todas las competiciones del equipo (liga, copa, Champions…); en los demás deportes, las de su liga. Próximos 3 partidos y el último resultado. Fuera de temporada (béisbol en invierno, por ejemplo) no hay partidos publicados.
- `f1` y `motogp`: `true` para seguir el campeonato: el próximo gran premio y el ganador del último.
- Equipos y F1: API pública de ESPN. MotoGP: API pública de resultados de motogp.com (ESPN no la tiene). Las dos son sin clave y no oficiales: si no responden, se muestra el último dato bueno.
- Descartados (comprobado el 10-11-2026): Euroliga y ACB (ESPN no publica sus partidos), voleibol (solo la liga universitaria de EE. UU.), rugbi (da los equipos, pero el calendario sale vacío), balonmano y tenis (no hay datos; el tenis, además, es de jugadores).

## Listas de mercado (`indices`, `acciones`, `etf`, `cripto`)

Cuatro secciones con la misma forma. En Ajustes › Mercados, cada lista tiene su catálogo de los más negociados (en [`catalog/markets.py`](../src/panel_diario/catalog/markets.py)), un buscador de Yahoo Finance que solo ofrece valores de su tipo, flechas para ordenar y un botón para quitar.

```json
"indices":  {"valores": [{"simbolo": "^IBEX"}, {"simbolo": "^GSPC"}]},
"acciones": {"valores": [{"simbolo": "SAN.MC", "nombre": "El meu banc"}], "del_dia": ["day_gainers_es"]},
"etf":      {"valores": [{"simbolo": "VWCE.DE"}], "del_dia": []},
"cripto":   {"valores": [{"simbolo": "BTC-EUR"}], "del_dia": []}
```

- `valores`: en el orden en que salen. Cada uno con `simbolo` (de Yahoo Finance), y si hace falta `nombre` (un nombre propio, que sustituye al de la fuente) y `tradingview` (el símbolo de TradingView, p. ej. `BME:SAN`; los del catálogo ya lo llevan y, para los demás, Ajustes lo deduce de la bolsa). Cada valor muestra el precio con su moneda, la variación respecto al cierre anterior y un minigráfico de la última semana (verde si acaba por encima de donde empezó, rojo si no). Con símbolo de TradingView, un clic abre su gráfico allí.
- `del_dia` (Acciones, ETF y Cripto): listas del día de Yahoo, con cinco valores cada una. Acciones: `day_gainers`, `day_losers`, `most_actives` (EE. UU.) y `day_gainers_es`, `day_losers_es`, `most_actives_es` (España). ETF (EE. UU.): `most_actives_etfs`, `top_performing_etfs`, `day_gainers_etfs` y `day_losers_etfs`. Cripto: `most_actives_cryptocurrencies`, `day_gainers_cryptocurrencies` y `day_losers_cryptocurrencies`, en dólares (Yahoo no las publica en euros): cada fila lleva su moneda junto al precio y el título de la lista dice «en USD». Un precio de menos de 1 sale con tres cifras significativas (0,00877).
- Cripto usa pares en euros (`BTC-EUR`); si una moneda no tiene par en euros, el buscador ofrece el de dólares.
- Una lista sin valores ni listas del día queda «por configurar» y no se ve. Yahoo Finance no es un servicio oficial: un valor que no responde se omite; si no responde ninguno, se muestra el último dato bueno. Ajustes marca los valores de los que Yahoo ya no da datos (fusiones, exclusiones de bolsa) para que los quites.
- El catálogo de ETF incluye, además de los indexados globales, renta fija, oro, dividendos, sectores y ESG (UCITS en Xetra, Ámsterdam o Londres, y de EE. UU.).
- Los valores de las cuatro listas se piden juntos, hasta 20 por petición, con el intervalo general.

## Caídas, opcional (`drawdown`)

```json
"drawdown": {"seguidos": [{"simbolo": "VWCE.DE", "niveles": [{"caida": -10, "extra_pct": 50}, {"caida": -40, "toda_la_reserva": true}]}],
             "actualizar_minutos": 30, "recalcular_dias": 7}
```

- `seguidos`: los valores que sigues, en el orden en que salen; cada uno ha de estar en alguna de las cuatro listas (en Ajustes › Mercados › Caídas, una casilla al lado de cada valor). Sus caídas no tienen tarjeta propia: salen en el apartado «Caídas», al final de la tarjeta de su lista (si está en varias, en la primera que se ve, en el orden del panel; si su lista está oculta, no salen). Un seguido que quitas de su lista deja de seguirse al guardar (Ajustes avisa de que se pierden sus niveles).
- `niveles` de cada seguido: a partir de qué caída (`caida`, en %) cuánto aportar de más ese mes, en % sobre tu aportación habitual (`extra_pct`; 100 = el doble). El último puede ser `"toda_la_reserva": true`. Sin `niveles`, los de por defecto: −10 % → +50 %, −20 % → +100 %, −30 % → +200 %, −40 % → toda la reserva. El widget no guarda importes.
- Caída = (precio actual − máximo histórico) / máximo histórico, con todos los cierres diarios del valor desde que cotiza. Si Yahoo no responde, se muestra el último dato guardado con un aviso.
- `actualizar_minutos` (30 por defecto): cada cuánto se pide el precio, independiente del intervalo general. `recalcular_dias` (7): cada cuántos días se vuelve a bajar el histórico entero.

## Noticias

Ajustes lo escribe todo a partir de dos elecciones: los medios (`medios_triats`) y las secciones. Cada sección (`portades`, `politica`, `economia`, `internacional`, `cultura`, `tecnologia`, `ia`, `ciencia`, `esports`, `salut`, `clima`, `motor`, `videojocs`, `cinema`, `musica`, `viatges`) es una pestaña con el feed de esa sección de cada medio elegido; el catálogo está en [fonts.md](fonts.md). La pestaña `ia` junta los medios especializados y los anuncios de los laboratorios de IA (etiqueta «Oficial»), lee hasta 30 días atrás (`horas_max: 720` en cada fuente) y lleva `filtro_periodo`.

- `medios_triats`: los medios del catálogo elegidos en Ajustes (aunque no publiquen ninguna de las secciones elegidas).
- `pestanas`: lista de pestañas con `id` y, para ver noticias de hasta un mes atrás con los botones de esta semana y este mes, `"filtro_periodo": true`. Las del catálogo (`portades`, `politica`, `economia`, `internacional`, `cultura`, `tecnologia`, `ia`, `ciencia`, `esports`, `salut`, `clima`, `motor`, `videojocs`, `cinema`, `musica`, `viatges`) salen con su nombre en el idioma del panel; `nombre` solo hace falta en las propias o para renombrar una del catálogo (entonces se queda ese nombre en cualquier idioma).
- `fuentes`: para cada `id` de pestaña, la lista de medios con `nombre` y `url` del RSS. Opcional: `idioma` (`"ca"`, `"es"`…, el de la fuente), `horas_max` (antigüedad máxima), `tema` (etiqueta), `requereix` (solo titulares con alguna de esas palabras).
- `tema1`, `tema2`…: temas propios, de Google Noticias.
- Un tema o un medio sin RSS: Google Noticias como fuente con `"agregador": true`, p. ej. `https://news.google.com/rss/search?q=robotica&hl=es&gl=ES&ceid=ES:es` o `...?q=site:ejemplo.com`.
- La misma noticia publicada por varios medios se muestra una vez, con la versión del primer medio de `prioridad_medios`, y "també a …" con los demás.
- `medios_excluidos`: medios que no quieres ver. `paraules_excloses`: por pestaña, descarta titulares con esas palabras.
- Comprueba tus fuentes con **probar_fuentes.bat**.

## Otros

- `idioma`: idioma de la interfaz: `"ca"`, `"es"` o `"en"`. Sin él (la primera vez), el de Windows si es uno de esos tres y, si no, inglés. Las noticias salen siempre en su idioma original.
- `secciones.orden`: el orden de las secciones en el panel (ids: `avisos`, `tiempo`, `aire`, `agenda`, `plans`, `llum`, `carburants`, `indices`, `acciones`, `etf`, `cripto`, `esports`, `noticias`; las caídas no, porque salen dentro de su lista). Una sección que falte va al final, en su orden por defecto. Las ocultas no se piden a la red. `secciones.ocultas`: las que no quieres ver aunque estén configuradas. En Ajustes › Secciones se arrastran y se marcan.
- `ficha_escritorio.modo`: `"escritorio"` deja la píldora a la altura de los iconos (detrás de las ventanas, visible con Win+D); `"encima"`, siempre por encima. `activa: false` la quita.
- `atajo_teclado`: atajo para abrir el panel. `actualizar_minutos`: cada cuánto se refrescan los datos (mínimo 10). Lo siguen todas las secciones salvo el seguimiento de caídas, que tiene el suyo (`drawdown.actualizar_minutos`). «Actualitza ara» las refresca todas.
- Apariencia (Ajustes › General; se aplica sin reiniciar): `tema` (`"auto"`, por defecto, sigue el modo de aplicaciones de Windows; `"claro"` u `"oscuro"`), `acento` (`"salvia"`, por defecto, `"azul"`, el de 6.1, `"bermellon"`, `"prusia"`, `"botella"`, `"ocre"` o `"ciruela"`) y `densidad` (`"comoda"`, por defecto, o `"compacta"`). Sin ellas, o con un valor que no existe, se usa el de por defecto.
