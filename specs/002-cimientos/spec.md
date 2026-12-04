# Spec 002 — Cimientos (versión 6.0.0)
Estado: aprobada (2026-12-04)

## Contexto y objetivo
Panel Diario se reabre para crecer: más idiomas, configurarlo todo sin tocar ficheros y, en las versiones siguientes, más mercados (6.1) y un diseño propio (6.2). La base es buena (fuentes separadas de la interfaz, último dato bueno por sección, red simulada en los tests), pero hoy impide crecer:

- Añadir una sección obliga a tocar siete sitios distintos; cada sección nueva repetiría ese trabajo.
- Los textos de la interfaz están fijos en catalán y repartidos por todo el código.
- Para cambiar un medio hay que recorrer el asistente entero; no se puede elegir qué secciones salen ni en qué orden, y el pie aún manda a editar config.json.
- config.json no tiene versión ni validación común: un cambio de formato no tiene migración.
- La red abre una conexión por petición y no reintenta ante 429 o 5xx; la actualización usa un único intervalo y, en el peor caso, tarda minutos.
- El traductor no oficial puede bloquearse por 429 y añade complejidad.

Objetivo: dejar la estructura preparada para crecer sin cambiar lo que el usuario ve, salvo cuatro novedades: **elegir el idioma** (catalán, castellano, inglés), **una ventana de Ajustes** donde se puede cambiar todo en cualquier momento, **elegir qué secciones salen y en qué orden**, y **quitar la traducción de noticias**.

## Definiciones
- **Sección**: cada bloque del panel con datos propios: tiempo, avisos, agenda, planes, bolsa, seguimiento de caídas del ETF, luz, aire y polen, carburantes, deportes (con F1 y MotoGP) y noticias.
- **Definición de sección**: la descripción única de una sección (identificador, valores por defecto, validación de su parte de la configuración, cómo obtiene sus datos, intervalo propio, cómo se pinta, sus textos y sus datos de demo).
- **Versión de formato**: número que indica qué forma tiene config.json. Los config.json de 5.x no la llevan y cuentan como versión 1.
- **Idioma elegido**: el idioma de la interfaz que fija el usuario (ca, es o en).

## Requisitos funcionales

### Secciones definidas una sola vez
- RF-1: EL SISTEMA describe cada sección en una única definición de sección; la actualización de datos, el panel, Ajustes, el asistente y la demo obtienen de esas definiciones la lista de secciones y lo que necesitan de cada una, sin enumerarlas en ningún otro sitio.
- RF-2: CUANDO se añade una definición de sección nueva (con sus textos y sus datos de demo), EL SISTEMA la actualiza, la pinta, la ofrece en Ajustes y en el asistente y la muestra en la demo sin cambios en ninguna otra parte.
- RF-3: SI la parte de configuración de una sección no supera su validación, ENTONCES EL SISTEMA la trata como «sin configurar» (la oculta y lo indica en el pie, como hoy) y el resto del panel funciona.

### Configuración versionada
- RF-4: EL SISTEMA guarda en config.json su versión de formato.
- RF-5: CUANDO arranca con un config.json de una versión de formato anterior a la actual, EL SISTEMA aplica las migraciones una a una hasta la actual, guarda antes una copia del fichero tal como estaba y escribe el resultado.
- RF-6: EL SISTEMA conserva en cada migración las claves que no conoce y todos los datos del usuario que la migración no cambia de forma explícita.
- RF-7: CUANDO falta una clave en config.json, EL SISTEMA usa el valor por defecto que fija la definición de su sección (o el general, si no es de ninguna sección).
- RF-8: SI config.json tiene una versión de formato más nueva que la que entiende la aplicación, ENTONCES EL SISTEMA no lo modifica, avisa en el pie de que la configuración es de una versión más nueva y usa lo que entiende.
- RF-9: SI config.json no es JSON válido, ENTONCES EL SISTEMA no lo sobrescribe y explica el error en el idioma elegido (o en el de Windows, si no se puede leer), como hoy.
- RF-10: La migración de 5.x a 6.0 quita la configuración de la traducción, fija el idioma en catalán (el que ya ve el usuario, aunque Windows esté en otro), quita el nombre de las pestañas del catálogo que no se renombraron (RF-16) y fija la visibilidad y el orden de las secciones tal como se ven ahora.

### Idiomas
- RF-11: EL SISTEMA muestra todos los textos de la interfaz en el idioma elegido: píldora, panel, Ajustes, asistente, menú de la bandeja, mensajes de error y estado, textos de los catálogos (por ejemplo «Les que més pugen») y nombres de días y fechas relativas («avui», «demà», «des de», «fins»).
- RF-12: EL SISTEMA guarda los textos de cada idioma en un único lugar por idioma; los tres idiomas tienen exactamente las mismas claves.
- RF-13: EL SISTEMA formatea fechas, horas y números (separador decimal y de miles) según el idioma elegido.
- RF-14: CUANDO no hay config.json (primera vez), EL SISTEMA propone como idioma el de Windows si es ca, es o en, y si no, inglés; el primer paso del asistente permite cambiarlo y el resto del asistente ya sale en el idioma elegido.
- RF-15: CUANDO el usuario cambia el idioma en Ajustes y guarda, EL SISTEMA aplica el nuevo idioma sin reiniciar a todas las ventanas abiertas y al menú de la bandeja.
- RF-16: EL SISTEMA muestra los nombres de las pestañas de noticias del catálogo en el idioma elegido, salvo las que el usuario haya renombrado, que conservan su nombre. config.json solo guarda el identificador de cada pestaña y, si el usuario le puso uno, su nombre propio.

### Fuera la traducción
- RF-17: EL SISTEMA muestra las noticias en su idioma original, sin traducir; desaparece la opción de traducir de Ajustes y del asistente.
- RF-18: CUANDO arranca la primera vez en 6.0, EL SISTEMA borra los ficheros de datos que dejó el traductor (memoria de traducciones y pausa por bloqueo); SI no existen o no se pueden borrar, ENTONCES sigue sin error.
- RF-19: EL SISTEMA compone el título de cada aviso meteorológico en el idioma elegido a partir de su tipo y su nivel (por ejemplo «Avís groc per boira», «Aviso amarillo por niebla», «Yellow fog warning»). Comprobado el 2026-12-04: para España, MeteoAlarm publica el detalle de cada aviso en castellano y en inglés (sin catalán), con el tipo y el nivel codificados; su resumen general trae el evento solo en inglés.
- RF-20: EL SISTEMA muestra como detalle del aviso su descripción original en el idioma disponible más cercano: castellano si el idioma elegido es ca o es; inglés si es en.
- RF-21: SI el tipo de un aviso no se reconoce, ENTONCES EL SISTEMA usa como título el nombre original del evento en el idioma más cercano (como en RF-20).
- RF-22: SI no se puede obtener el detalle de un aviso, ENTONCES EL SISTEMA usa como título el evento en inglés del resumen general, no muestra descripción y el resto del aviso (nivel, zona, cuándo) sale igual.

### Ventana de Ajustes
- RF-23: EL SISTEMA ofrece una ventana de Ajustes con un menú lateral por grupos, al menos: General (idioma, ciudad, atajo de teclado, modo de la ficha, intervalo de actualización), Secciones, Noticias (pestañas, medios, titulares, antigüedad máxima, prioridades, medios y palabras excluidos), Agenda, Planes, Deportes y motor, Mercados (índices, movimientos y seguimiento de caídas), Casa (luz, aire y polen, carburantes), Avisos meteorológicos y Avanzado.
- RF-24: EL SISTEMA ofrece en Ajustes un control para cada clave de config.json que el usuario puede cambiar; la versión de formato es la única excepción.
- RF-25: En el grupo Secciones, EL SISTEMA permite mostrar u ocultar cada sección y ordenarlas arrastrando; el panel las pinta en ese orden.
- RF-26: MIENTRAS una sección esté oculta, EL SISTEMA no pide sus datos a la red.
- RF-27: CUANDO el usuario guarda, EL SISTEMA valida los cambios, guarda una copia del config.json anterior, lo escribe y aplica los cambios sin reiniciar.
- RF-28: SI un valor no supera la validación, ENTONCES EL SISTEMA marca el campo con el motivo en el idioma elegido y no guarda nada.
- RF-29: SI el usuario cierra Ajustes con cambios sin guardar, ENTONCES EL SISTEMA pregunta si quiere descartarlos.
- RF-30: EL SISTEMA abre Ajustes desde la bandeja y desde un botón del pie del panel; el aviso «secciones por configurar» del pie lleva al grupo de Ajustes que corresponde, no a editar config.json.
- RF-31: EL SISTEMA quita «Obre config.json» del menú de la bandeja; abrir el fichero queda como botón del grupo Avanzado.
- RF-32: CUANDO no hay config.json o el usuario pide el asistente, EL SISTEMA muestra las mismas pantallas de Ajustes en modo guiado (paso a paso, con «Saltar», empezando por el idioma); lo que se cambia en una pantalla funciona igual en los dos modos.
- RF-33: MIENTRAS Ajustes o el asistente estén abiertos, EL SISTEMA no abre una segunda ventana de configuración: trae la abierta al frente.

### Red y actualización
- RF-34: EL SISTEMA reutiliza las conexiones entre peticiones al mismo servidor.
- RF-35: SI una petición recibe 429, un 5xx o un error de conexión, ENTONCES EL SISTEMA la repite hasta 3 intentos en total con espera creciente (1 s, 2 s); si el servidor pide esperar (Retry-After) y cabe en el plazo de la ronda, espera lo que pide. Otros 4xx no se repiten.
- RF-36: EL SISTEMA ofrece un único intervalo de actualización general, que el usuario cambia en Ajustes (30 min por defecto, 10 como mínimo). Cada sección declara en su definición su intervalo por defecto: seguir el general o uno propio. En 6.0 todas siguen el general salvo el seguimiento de caídas, que conserva el suyo (cambiable en Ajustes › Mercados por RF-24).
- RF-37: EL SISTEMA da a cada ronda de actualización un plazo total de 90 s; las secciones que no han terminado cuentan como fallo y conservan su último dato bueno, sin bloquear las demás.
- RF-38: MIENTRAS haya una actualización en curso, EL SISTEMA no lanza otra; una petición de «Actualitza ara» durante ese tiempo no duplica peticiones.
- RF-39: EL SISTEMA muestra en cada sección cuánto hace que se actualizó (por ejemplo «fa 12 min») y, en el pie, el aviso de las que fallaron, como hoy.
- RF-40: CUANDO el usuario pide «Actualitza ara», EL SISTEMA actualiza todas las secciones visibles, tengan o no su intervalo cumplido.

## Requisitos no funcionales
- Lo que ve el usuario no cambia fuera de las novedades del objetivo: mismo aspecto, mismas secciones, mismos datos.
- Sin dependencias nuevas ni fuentes de datos nuevas (el detalle de los avisos sale del mismo servicio, MeteoAlarm).
- Se hace por pasos pequeños, con tests, lint, tipos y revisión de privacidad en verde en cada commit.
- Ningún registro (log) incluye la URL ni el texto de error de una petición con secretos en la URL, tampoco en los reintentos.
- Los tests de migración parten de un config.json real de 5.x anonimizado (datos inventados).

## Casos límite
- config.json de 5.x sin versión de formato: cuenta como versión 1 y se migra.
- config.json con claves desconocidas (añadidas a mano): se conservan tras migrar y tras guardar desde Ajustes.
- Windows en un idioma no soportado (por ejemplo, francés): la primera vez se propone inglés.
- Usuario de 5.x con Windows en inglés: tras migrar sigue en catalán hasta que lo cambie en Ajustes.
- Pestaña renombrada por el usuario («Notícies locals»): conserva el nombre al cambiar de idioma; una pestaña del catálogo cuyo nombre coincide con el del catálogo en catalán pierde el nombre al migrar y pasa a traducirse.
- Se ocultan todas las secciones: el panel muestra un mensaje que lleva a Ajustes › Secciones, no un panel vacío.
- Se oculta una sección con datos guardados: no se pinta ni se actualiza; al volver a mostrarla, sale su último dato bueno hasta la siguiente actualización.
- Una versión futura añade una sección: aparece al final del orden; visible si está configurada.
- Un servidor responde 429 en los 3 intentos, o pide esperar más de lo que cabe en el plazo: la sección cuenta como fallo y conserva su último dato bueno.
- Un aviso de un tipo que no está entre los conocidos: RF-21. Detalle caído: RF-22.
- Se cambia el idioma con el panel abierto: el panel se vuelve a pintar en el nuevo idioma sin perder la pestaña abierta.
- Se cierra el asistente de primera vez a medias: no se escribe config.json (como hoy).
- Ficheros del traductor bloqueados por otro proceso (OneDrive): no se borran y no hay error; se reintenta en el arranque siguiente.

## Fuera de alcance
- Criptomonedas, listas de ETF, acciones e índices a medida, enlace a TradingView y seguimiento de caídas de varios valores: versión 6.1.
- Tema claro y oscuro, fuentes, minigráficos y rediseño de píldora, panel, Ajustes y asistente: versión 6.2. Por eso el grupo General de 6.0 no tiene «tema».
- Más idiomas que ca, es y en (francés incluido); la estructura permite añadir uno con un fichero de textos más.
- Traducir noticias por ningún medio.
- Intervalo de actualización cambiable sección a sección.
- Fuentes de datos nuevas o cambios en las que ya hay, salvo el detalle de los avisos (RF-19 a RF-22).
- Recargar config.json cuando se edita a mano con la aplicación abierta.

## Criterios de aceptación
- Cada RF con su test (red simulada) o, si solo se ve con ventanas reales, con su comprobación en `--demo` apuntada.
- Test: una sección de prueba añadida solo con su definición, textos y datos de demo aparece en la actualización, el panel, Ajustes, el asistente y la demo (RF-2).
- Test: los tres idiomas tienen las mismas claves y ningún texto vacío (RF-12).
- Test: cada clave cambiable del formato de config.json tiene su control en Ajustes (RF-24).
- Tests de migración: un config.json de 5.x anonimizado migra a 6.0 sin perder datos, quita la traducción, fija el catalán, quita los nombres de pestaña del catálogo no renombradas y fija orden y visibilidad (RF-5, RF-6, RF-10, RF-16); uno de versión futura no se toca (RF-8).
- Tests de red: reintentos con 429, 5xx y error de conexión; sin reintento con 404; Retry-After; plazo total de la ronda; una sola actualización a la vez (RF-35, RF-37, RF-38).
- Tests de avisos con un resumen y un detalle de MeteoAlarm guardados: título compuesto en los tres idiomas, descripción en castellano para ca y es y en inglés para en, tipo desconocido y detalle caído (RF-19 a RF-22).
- `--demo` arrancado en ca, es y en: píldora, panel, Ajustes y asistente sin textos en otro idioma (salvo noticias, descripciones de avisos y nombres propios), revisados con capturas.
- Instalado sobre la copia real con su config.json de 5.10.2: migra, arranca y se ve igual que antes, salvo las novedades.
- Documentación al día: README, docs/configuracion.md, la constitución (punto 6: «textos de interfaz en el idioma elegido: ca, es, en»), un registro de la decisión de definir las secciones una sola vez y docs/trampas.md si sale alguna.
- VERSION 6.0.0 en su `release/6.0.0`.

## Decisiones (2026-12-04, del usuario)
1. Sin francés: ca, es y en.
2. Avisos: título compuesto en el idioma del panel a partir del tipo y el nivel; detalle con el texto original en el idioma disponible más cercano (ca y es → castellano; en → inglés).
3. Idioma por defecto si Windows no está en ca, es ni en: inglés.
4. Quien viene de 5.x se queda en catalán.
5. Pestañas del catálogo traducibles: config.json solo guarda identificadores y nombres propios.
6. Un intervalo general; cada sección declara su intervalo por defecto en su definición. Sin intervalo por sección en Ajustes en 6.0.
7. «Obre config.json» pasa a Ajustes › Avanzado.
8. El tema (claro u oscuro) queda para 6.2.

## Dudas abiertas
Ninguna.
