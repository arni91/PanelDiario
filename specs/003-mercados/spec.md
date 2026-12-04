# Spec 003 — Mercados (versión 6.1.0)
Estado: borrador

## Contexto y objetivo
Los mercados del panel se quedaron cortos: una sección «Borsa» con índices y las listas del día de EE. UU., y un seguimiento de caídas de un solo ETF. Las criptomonedas son solo «Bitcoin» (en dólares) dentro de los índices, y los ETF que se ofrecen son una lista fija de nueve. No hay ningún gráfico de tendencia ni forma de abrir un valor en la herramienta de gráficos que ya usa el usuario.

Objetivo: **cuatro listas de valores a medida (Índices, Acciones, ETF y Cripto)**, cada una con varios valores que el usuario elige en Ajustes (de un catálogo de los más negociados o buscando cualquier otro), ordena y quita. Cada valor lleva su precio, su variación y un minigráfico de la última semana, y abre su gráfico en TradingView con un clic. Además, **el seguimiento de caídas pasa a cubrir varios valores**, cada uno con sus niveles.

La versión cierra también tres pendientes de 6.0: The Guardian, que hoy no llega, el nombre de las provincias de carburantes en el idioma de la interfaz y el texto final del instalador.

## Comprobaciones con peticiones reales (2026-12-04)
- **CoinGecko sin clave**:
  - `coins/markets` responde en EUR con precio, variación de 24 h y 7 d, puesto por capitalización, máximo histórico y caída desde él, y un minigráfico de 7 días (168 puntos horarios). Todo en una petición, para una lista de monedas o para las N primeras.
  - También responde la búsqueda de monedas.
  - Límite: unas 5 peticiones por minuto por IP, variable según la carga del servidor. La sexta petición del mismo minuto dio 429 con `x-ratelimit-limit: 5`.
  - CoinGecko dice que lo que va sin clave es para pruebas y no para peticiones programadas. Recomienda su plan Demo, gratuito con clave: 100 peticiones por minuto y 10 000 al mes.
  - Atribución obligatoria con o sin clave: «Powered by CoinGecko» (condiciones, punto 4.3, letra legible de 10 o más). La guía de marca acepta también «Data provided by CoinGecko», «Price data by CoinGecko» o «Source: CoinGecko», con enlace a coingecko.com.
- **Listas del día de Yahoo** (todas responden):
  - Acciones de EE. UU.: más negociadas, las que más suben y las que más bajan.
  - Acciones de España: las mismas tres.
  - Acciones de Italia, Francia y Reino Unido: las más negociadas. Las de Francia y Reino Unido salen llenas de valores muy pequeños.
  - ETF, solo de EE. UU.: «más negociados» y «Top ETFs US».
  - Criptomonedas: «más negociadas», en USD y con monedas estables.
  - Sin lista: ETF de Europa (no existe) y Alemania (devuelve bonos y valores de mercados secundarios).
- **Búsqueda de Yahoo**: encuentra por nombre o ticker y da el tipo (ETF, acción, índice, cripto, futuro) y la bolsa. Ejemplos: «VWCE» → VWCE.DE (Xetra) y otras bolsas; «santander» → SAN.MC y SAN (NYSE); «ibex» → ^IBEX.
- **Cotizaciones en bloque de Yahoo**:
  - Hasta 20 valores por petición, con precio, moneda y cierres de un mes por días o de 5 días por horas.
  - Un ticker que no existe se omite sin error.
  - El máximo histórico sigue necesitando una petición por valor con todo el histórico (como hoy).
- **TradingView**: las páginas de símbolo responden (`XETR-VWCE`, `BME-SAN`, `NASDAQ-NVDA`, `BITSTAMP-BTCEUR`, `AMEX-SPY`). Es un enlace; TradingView no da datos al panel.
- **The Guardian**: responde 403 a la identificación de navegador que usan hoy las noticias, y 200 con noticias a la identificación propia del panel.

## Definiciones
- **Lista de mercado**: Índices, Acciones, ETF o Cripto. Cada una es una sección del panel, con su lugar en el orden y su casilla de visibilidad (como las demás secciones desde 6.0).
- **Valor**: un elemento de una lista: un índice, una acción, un ETF o una criptomoneda, identificado por su símbolo en la fuente de datos. Opcionalmente lleva un nombre propio que le pone el usuario y su símbolo de TradingView.
- **Lista del día**: una lista que publica la fuente y cambia cada día, como las acciones más negociadas, las que más suben o los ETF más negociados.
- **Valor seguido**: un valor de cualquier lista que el usuario marca para el seguimiento de caídas, con sus niveles.

## Requisitos funcionales

### Listas de valores
- RF-1: EL SISTEMA muestra cuatro listas de mercado: Índices, Acciones, ETF y Cripto. Cada una es una sección con su orden y su visibilidad, y una lista sin ningún valor ni lista del día cuenta como «sin configurar».
- RF-2: EL SISTEMA muestra de cada valor:
  - su nombre;
  - el precio con su moneda;
  - la variación respecto al cierre anterior (en cripto, la de 24 h);
  - un minigráfico de la última semana.
  Los valores salen en el orden que fijó el usuario.
- RF-3: El minigráfico se dibuja en el propio panel, sin cargar código ni imágenes de fuera, y es verde si el último precio está por encima del primero de la semana y rojo si está por debajo.
- RF-4: CUANDO el usuario hace clic en un valor, EL SISTEMA abre en el navegador su página de TradingView. SI el valor no tiene símbolo de TradingView, ENTONCES no es clicable.
- RF-5: SI un valor no responde, ENTONCES EL SISTEMA lo omite y muestra los demás. SI no responde ninguno de la lista, ENTONCES la lista conserva su último dato bueno con el aviso en el pie, como hoy.
- RF-6: EL SISTEMA pide a la fuente todos los valores de una lista de Yahoo en el mínimo de peticiones posible (hasta 20 valores por petición), no uno a uno.

### Listas del día
- RF-7: En Acciones, EL SISTEMA ofrece como opciones las listas del día de EE. UU. y de España (más negociadas, las que más suben y las que más bajan), con 5 valores cada una. Las tres de EE. UU. son las que ya había en «Borsa».
- RF-8: En ETF, EL SISTEMA ofrece como opción los ETF más negociados hoy en EE. UU. (5 valores).
- RF-9: En Cripto, EL SISTEMA ofrece como opción las N primeras por capitalización (N elegible de 5 a 20, 10 por defecto).
- RF-10: SI una lista del día no responde, ENTONCES EL SISTEMA muestra los valores elegidos a mano de esa lista y omite la del día sin error. Si tampoco hay valores a mano, se aplica RF-5.

### Cripto
- RF-11: EL SISTEMA obtiene las criptomonedas de CoinGecko sin clave, con una sola petición por actualización para toda la lista (también para las N primeras), en la moneda base elegida: EUR (por defecto) o USD.
- RF-12: EL SISTEMA actualiza Cripto con su propio intervalo, de 15 minutos por defecto y nunca menos de 10.
- RF-13: EL SISTEMA muestra en la sección Cripto «Powered by CoinGecko», legible (no menor de 10 px) y con enlace a coingecko.com, siempre que haya datos de CoinGecko en pantalla.
- RF-14: SI CoinGecko responde 429, ENTONCES EL SISTEMA no reintenta en esa ronda y conserva el último dato bueno hasta la siguiente actualización.

### Ajustes de las listas
- RF-15: En Ajustes › Mercados, EL SISTEMA permite en cada lista:
  - añadir valores de su catálogo;
  - buscar cualquier otro;
  - quitarlos;
  - ordenarlos;
  - marcar las listas del día de RF-7 a RF-9.
- RF-16: EL SISTEMA ofrece estos catálogos de los más negociados, con tickers comprobados en la fuente antes de publicarse:
  - Índices: los de hoy.
  - Acciones: las de mayor peso del IBEX 35, del Euro Stoxx 50 y de EE. UU.
  - ETF: UCITS en Xetra (los 9 de hoy y más) y de EE. UU. (SPY, QQQ, VOO, IVV, VTI…).
  - Cripto: las primeras por capitalización, sin monedas estables.
- RF-17: CUANDO el usuario busca un valor en Índices, Acciones o ETF, EL SISTEMA muestra las coincidencias de Yahoo de ese tipo con su nombre, su ticker y su bolsa. En Cripto, las de CoinGecko con su nombre, su símbolo y su puesto por capitalización. La búsqueda se lanza con el botón o con Intro, no al teclear.
- RF-18: CUANDO el usuario añade un valor, EL SISTEMA guarda su símbolo de TradingView: el del catálogo, o el que se deduce de su bolsa (Xetra, Madrid, NYSE, Nasdaq, NYSE Arca, Londres, Milán, Ámsterdam, París). SI la bolsa no está entre las conocidas, ENTONCES el campo queda vacío y el usuario puede escribirlo.
- RF-19: EL SISTEMA permite poner a cada valor un nombre propio, que sustituye al de la fuente.

### Seguimiento de caídas
- RF-20: EL SISTEMA permite marcar como valor seguido cualquier valor de las cuatro listas, cada uno con sus niveles («si cae X % → aporta Y % de más» o «toda la reserva»). Los de hoy son los niveles por defecto.
- RF-21: La sección de seguimiento muestra, para cada valor seguido, lo mismo que hoy para el ETF: caída desde el máximo histórico, máximo y su fecha, la barra de niveles y el nivel alcanzado.
- RF-22: EL SISTEMA calcula el máximo histórico de Índices, Acciones y ETF con todos sus cierres, renovado cada 7 días como hoy, y el de Cripto con el máximo que da CoinGecko, sin peticiones extra.
- RF-23: EL SISTEMA no guarda importes: los niveles son porcentajes sobre la aportación habitual (como hoy).

### Migración de 6.0 a 6.1
- RF-24: La migración de configuración de 6.0 a 6.1:
  1. Pasa los índices elegidos a la lista Índices, en el mismo orden (Bitcoin en USD incluido, tal cual).
  2. Pasa las listas del día de EE. UU. elegidas a Acciones.
  3. Pasa el ETF del seguimiento de caídas a la lista ETF como primer valor y lo marca como seguido, con sus niveles, su nombre y sus intervalos.
  4. Pone las nuevas secciones en el sitio de «Borsa» dentro del orden: Índices, Acciones, ETF y Cripto.
  5. Deja Cripto vacía.
  Lo demás no cambia (spec 002, RF-5 y RF-6).
- RF-25: CUANDO un usuario de 6.0 abre el panel tras migrar, EL SISTEMA muestra los mismos índices, las mismas listas del día y el mismo seguimiento de caídas que antes, con los minigráficos como única novedad visible en ellos.

### Pendientes de 6.0
- RF-26: SI un medio responde 403 a la petición de noticias, ENTONCES EL SISTEMA la repite una vez con la identificación propia del panel, en la misma ronda (The Guardian).
- RF-27: EL SISTEMA muestra el nombre de las provincias de carburantes (desplegable de Ajustes y zona del panel) en el idioma de la interfaz:
  - en catalán, su nombre en catalán;
  - en castellano e inglés, el nombre oficial en castellano.
- RF-28: El mensaje final del instalador remite a Ajustes (⚙ en el panel o el icono junto al reloj), no a «Configura…».

## Requisitos no funcionales
- Una fuente de datos nueva, CoinGecko (aprobada en la propuesta de 6). Sin dependencias nuevas.
- Peticiones por actualización:
  - Yahoo: una por cada 20 valores de una lista, más una por lista del día marcada, más una por valor seguido cada 7 días.
  - CoinGecko: una por ronda de Cripto, más las búsquedas que pida el usuario en Ajustes.
  - Con los valores por defecto, por debajo de 1 petición por minuto a CoinGecko.
- Ninguna petición lleva datos personales; las listas del usuario solo viven en config.json.
- Los tests van con respuestas guardadas de Yahoo y CoinGecko (red simulada), como el resto.
- Cada sección nueva se añade solo con su definición, su pintor, sus textos en los tres idiomas y su dato en la demo (spec 002, RF-2).

## Casos límite
- Ticker que deja de existir (fusión, exclusión de bolsa): Yahoo lo omite en la respuesta en bloque; se trata como «no responde» (RF-5) y Ajustes lo marca para quitarlo.
- Mismo valor en dos listas: se permite; se pide una sola vez por ronda.
- Valor seguido que el usuario quita de su lista: deja de ser seguido; al guardar, Ajustes avisa de que se pierden sus niveles.
- Bolsa cerrada (fin de semana, festivo): precio y variación de la última sesión, con la hora de esa sesión.
- Cripto con la moneda base cambiada de EUR a USD: el máximo histórico y el minigráfico se recalculan en la nueva moneda en la siguiente ronda.
- Lista de Cripto de N primeras con monedas estables en el top: se excluyen y se completa con las siguientes.
- Más de 20 valores en una lista: se piden en varias peticiones de 20; Ajustes no pone tope, pero avisa a partir de 20.
- CoinGecko caído o con 429 en el primer arranque: Cripto queda sin datos con el aviso en el pie; las demás secciones no se ven afectadas.
- Valor sin cierres suficientes para el minigráfico (recién listado): se muestra sin minigráfico.
- Usuario de 6.0 sin ETF en el seguimiento de caídas: ETF queda sin configurar y el seguimiento, vacío.

## Fuera de alcance
- Datos de TradingView en el panel (no tiene API pública para cuentas personales) y sus widgets incrustables.
- Clave de CoinGecko (plan Demo), salvo que se decida otra cosa en las dudas.
- Alertas o notificaciones de precio.
- Carteras, importes, número de participaciones o rentabilidad: el panel no guarda importes.
- Listas del día de ETF de Europa (Yahoo no tiene) y de bolsas que devuelven valores marginales (Alemania, Francia, Reino Unido).
- Tema, fuentes y rediseño: versión 6.2.

## Criterios de aceptación
- Cada RF con su test (red simulada) o, si solo se ve con ventanas reales, con su comprobación en `--demo` apuntada.
- Tests con respuestas guardadas:
  - cotizaciones en bloque, con un ticker que falta y una lista de más de 20;
  - listas del día que fallan;
  - búsqueda de Yahoo y de CoinGecko;
  - `coins/markets` en EUR y USD;
  - CoinGecko con 429 (RF-5, RF-6, RF-10, RF-11, RF-14, RF-17).
- Test: la atribución de CoinGecko está en la sección Cripto en los tres idiomas (RF-13).
- Test: los catálogos no repiten símbolos y cada entrada tiene su símbolo de TradingView. Con `probar_fuentes`, todos los tickers del catálogo responden en Yahoo (RF-16).
- Test: deducción del símbolo de TradingView por bolsa (RF-18).
- Tests de migración: un config.json de 6.0 (y uno de 5.x, que pasa por las dos migraciones) llega a 6.1 con índices, listas del día, ETF seguido con sus niveles y orden como dice RF-24.
- Test: un medio con 403 se repite con la identificación propia y entra (RF-26).
- Test: las provincias en los tres idiomas (RF-27).
- `--demo` en ca, es y en, con capturas revisadas: las cuatro listas con minigráficos y la atribución, el seguimiento de dos valores (un ETF y una cripto) y Ajustes › Mercados con búsqueda.
- Instalado sobre la copia real con su config.json de 6.0: migra y muestra lo mismo que antes más los minigráficos.
- README, docs/configuracion.md y docs/fonts.md (The Guardian) al día. VERSION 6.1.0 en su `release/6.1.0`.

## Dudas abiertas
- [NECESITA ACLARACIÓN] **Clave de CoinGecko.** Sin clave, CoinGecko permite unas 5 peticiones por minuto y dice que no es para peticiones programadas. El panel hace una cada 15 minutos (RF-11 y RF-12), muy por debajo del límite, pero contra su recomendación.
  - Recomendado: sin clave como está escrito, con un campo opcional en Ajustes › Avanzado para una clave Demo gratuita, que pasaría a usarse si existe y se guardaría solo en config.json.
  - Alternativa: sin clave y sin campo.
- [NECESITA ACLARACIÓN] **Minigráfico.**
  - Recomendado: la última semana en todas las listas (5 sesiones por horas en Yahoo y 7 días en CoinGecko, que ya viene en la misma respuesta).
  - Alternativa: el último mes por días en Yahoo, con una petición extra por lista a CoinGecko para cripto.
- [NECESITA ACLARACIÓN] **Bitcoin en Índices.**
  - Recomendado: la migración lo deja en Índices en USD (RF-24), como hoy.
  - Alternativa: moverlo a Cripto en EUR, con lo que el usuario vería otro precio.
- [NECESITA ACLARACIÓN] **Seguimiento de caídas.**
  - Recomendado: sigue siendo una sección aparte, con un bloque por valor seguido.
  - Alternativa: la caída como una línea más dentro de cada valor de su lista, sin sección propia.
- [NECESITA ACLARACIÓN] **Valores por defecto para un usuario nuevo** (la plantilla).
  - Recomendado: Índices como hoy (IBEX 35, Euro Stoxx 50, S&P 500 y Nasdaq), Acciones con las que más suben y bajan de EE. UU. como hoy, y ETF y Cripto vacías hasta que se elijan en el modo guiado.
