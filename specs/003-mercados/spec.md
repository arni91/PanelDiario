# Spec 003 — Mercados (versión 6.1.0)
Estado: implementada (2026-12-05)

## Contexto y objetivo
Los mercados del panel se quedaron cortos: una sección «Borsa» con índices y las listas del día de EE. UU., y un seguimiento de caídas de un solo ETF. Las criptomonedas son solo «Bitcoin» (en dólares) dentro de los índices, y los ETF que se ofrecen son una lista fija de nueve. No hay ningún gráfico de tendencia ni forma de abrir un valor en la herramienta de gráficos que ya usa el usuario.

Objetivo: **cuatro listas de valores a medida (Índices, Acciones, ETF y Cripto)**, cada una con varios valores que el usuario elige en Ajustes (de un catálogo de los más negociados o buscando cualquier otro), ordena y quita. Cada valor lleva su precio, su variación del día y un minigráfico de la última semana, y abre su gráfico en TradingView con un clic. Además, **el seguimiento de caídas pasa a cubrir varios valores**, cada uno con sus niveles, y su máximo histórico se calcula con los cierres diarios reales.

La versión cierra también tres pendientes de 6.0: The Guardian, que hoy no llega, el nombre de las provincias de carburantes en el idioma de la interfaz y el texto final del instalador.

## Comprobaciones con peticiones reales (2026-12-04)
- **Cotizaciones en bloque de Yahoo**:
  - Hasta 20 valores por petición; con 25, error 400.
  - Un ticker que no existe se omite sin error.
  - Con la última semana por horas, cada valor trae su precio, su moneda, su cierre anterior (el mismo que usa hoy Borsa para la variación del día) y el minigráfico:
    - acciones, ETF e índices: unas 64 horas de 5 sesiones;
    - criptomonedas: 168 horas de 7 días.
- **Criptomonedas en Yahoo**:
  - Pares en EUR con cotización, minigráfico de 7 días e histórico diario completo: BTC, ETH, XRP, BNB, SOL, TRX, DOGE, ADA, BCH, LINK, XLM, AVAX, LTC, DOT, HBAR, SHIB y XMR.
  - Sin par en EUR: SUI, TON y UNI.
  - La búsqueda devuelve el tipo «cripto» y, según la moneda, el par en USD, en EUR o los dos (por ejemplo, «solana» solo da SOL-USD, aunque SOL-EUR existe).
- **Histórico para el máximo**:
  - Pedido como «todo el histórico» (lo que hace hoy el seguimiento de caídas), Yahoo devuelve cierres semanales o mensuales. El máximo sale más bajo que el real: VWCE.DE da 172,86 semanal frente a 173,56 diario; BTC-EUR, 101 349 mensual frente a 106 538 diario.
  - Pedido por fechas desde el principio, los da diarios.
- **Listas del día de Yahoo** (todas responden):
  - Acciones de EE. UU. y de España: más negociadas, las que más suben y las que más bajan.
  - ETF, solo de EE. UU.: más negociados y «Top ETFs US».
  - Sin lista útil: ETF de Europa (no existe), Alemania (bonos y mercados secundarios) y Francia y Reino Unido (valores muy pequeños).
- **Búsqueda de Yahoo**: encuentra por nombre o ticker y da el tipo (ETF, acción, índice, cripto, futuro) y la bolsa. Ejemplos: «VWCE» → VWCE.DE (Xetra) y otras bolsas; «santander» → SAN.MC y SAN (NYSE); «ibex» → ^IBEX.
- **TradingView**: las páginas de símbolo responden (`XETR-VWCE`, `BME-SAN`, `NASDAQ-NVDA`, `BITSTAMP-BTCEUR`, `AMEX-SPY`). Es un enlace; TradingView no da datos al panel.
- **The Guardian**: responde 403 a la identificación de navegador que usan hoy las noticias, y 200 con noticias a la identificación propia del panel.
- **CoinGecko**: descartado. Sin clave permite unas 5 peticiones por minuto y sus condiciones lo reservan para pruebas, no para peticiones programadas.

## Definiciones
- **Lista de mercado**: Índices, Acciones, ETF o Cripto. Cada una es una sección del panel, con su lugar en el orden y su casilla de visibilidad (como las demás secciones desde 6.0).
- **Valor**: un elemento de una lista: un índice (o una materia prima o una divisa, como hoy), una acción, un ETF o una criptomoneda, identificado por su símbolo de Yahoo. Opcionalmente lleva un nombre propio que le pone el usuario y su símbolo de TradingView.
- **Lista del día**: una lista que publica Yahoo y cambia cada día, como las acciones más negociadas, las que más suben o los ETF más negociados.
- **Valor seguido**: un valor de cualquier lista que el usuario marca para el seguimiento de caídas, con sus niveles.

## Requisitos funcionales

### Listas de valores
- RF-1: EL SISTEMA muestra cuatro listas de mercado: Índices, Acciones, ETF y Cripto. Cada una es una sección con su orden y su visibilidad, y una lista sin ningún valor ni lista del día cuenta como «sin configurar».
- RF-2: EL SISTEMA muestra de cada valor:
  - su nombre;
  - el precio con su moneda;
  - la variación respecto al cierre anterior;
  - un minigráfico de la última semana.
  Los valores salen en el orden que fijó el usuario.
- RF-3: El minigráfico se dibuja en el propio panel, sin cargar código ni imágenes de fuera, y es verde si el último precio está por encima del primero de la semana y rojo si está por debajo.
- RF-4: CUANDO el usuario hace clic en un valor, EL SISTEMA abre en el navegador su página de TradingView. SI el valor no tiene símbolo de TradingView, ENTONCES no es clicable.
- RF-5: SI un valor no responde, ENTONCES EL SISTEMA lo omite y muestra los demás. SI no responde ninguno de la lista, ENTONCES la lista conserva su último dato bueno con el aviso en el pie, como hoy.
- RF-6: EL SISTEMA obtiene precio, variación y minigráfico de todos los valores de las cuatro listas en el mínimo de peticiones posible: hasta 20 valores por petición, nunca uno a uno. Un valor que está en dos listas se pide una sola vez por ronda.
- RF-7: Las cuatro listas siguen el intervalo general de actualización.

### Listas del día
- RF-8: En Acciones, EL SISTEMA ofrece como opciones las listas del día de EE. UU. y de España (más negociadas, las que más suben y las que más bajan), con 5 valores cada una. Las tres de EE. UU. son las que ya había en «Borsa».
- RF-9: En ETF, EL SISTEMA ofrece como opción los ETF más negociados hoy en EE. UU. (5 valores).
- RF-10: SI una lista del día no responde, ENTONCES EL SISTEMA muestra los valores elegidos a mano de esa lista y omite la del día sin error. Si tampoco hay valores a mano, se aplica RF-5.

### Cripto
- RF-11: EL SISTEMA obtiene las criptomonedas de Yahoo Finance, igual que el resto de valores: misma cotización en bloque, mismo minigráfico y misma búsqueda.
- RF-12: El catálogo de Cripto tiene unas 15 criptomonedas fijas en pares en EUR, comprobados en Yahoo y sin monedas estables.
- RF-13: CUANDO el usuario busca una criptomoneda, EL SISTEMA ofrece su par en EUR. Si la búsqueda solo devuelve el de USD, prueba el de EUR y lo ofrece si existe; si no existe, ofrece el que haya.

### Ajustes de las listas
- RF-14: En Ajustes › Mercados, EL SISTEMA permite en cada lista:
  - añadir valores de su catálogo;
  - buscar cualquier otro;
  - quitarlos;
  - ordenarlos;
  - marcar las listas del día de RF-8 y RF-9.
- RF-15: EL SISTEMA ofrece estos catálogos de los más negociados, con tickers comprobados en Yahoo antes de publicarse:
  - Índices: los de hoy, sin Bitcoin.
  - Acciones: las de mayor peso del IBEX 35, del Euro Stoxx 50 y de EE. UU.
  - ETF: UCITS en Xetra (los 9 de hoy y más) y de EE. UU. (SPY, QQQ, VOO, IVV, VTI…).
  - Cripto: la de RF-12.
- RF-16: CUANDO el usuario busca un valor en una lista, EL SISTEMA muestra las coincidencias de Yahoo del tipo de esa lista con su nombre, su ticker y su bolsa. La búsqueda se lanza con el botón o con Intro, no al teclear.
- RF-17: CUANDO el usuario añade un valor, EL SISTEMA guarda su símbolo de TradingView: el del catálogo, o el que se deduce de su bolsa (Xetra, Madrid, NYSE, Nasdaq, NYSE Arca, Londres, Milán, Ámsterdam, París y los pares de cripto). SI la bolsa no está entre las conocidas, ENTONCES el campo queda vacío y el usuario puede escribirlo.
- RF-18: EL SISTEMA permite poner a cada valor un nombre propio, que sustituye al de la fuente.

### Seguimiento de caídas
- RF-19: EL SISTEMA permite marcar como valor seguido cualquier valor de las cuatro listas, cada uno con sus niveles («si cae X % → aporta Y % de más» o «toda la reserva»). Los de hoy son los niveles por defecto.
- RF-20: El seguimiento es una sección aparte con un bloque por valor seguido, en el orden en que se marcaron. Cada bloque muestra lo mismo que hoy para el ETF: caída desde el máximo histórico, máximo y su fecha, la barra de niveles y el nivel alcanzado.
- RF-21: EL SISTEMA calcula el máximo histórico con todos los cierres diarios del valor, nunca con cierres semanales o mensuales, y lo renueva cada 7 días como hoy. CUANDO se pasa a 6.1, EL SISTEMA recalcula el máximo de los valores seguidos con los cierres diarios.
- RF-22: EL SISTEMA no guarda importes: los niveles son porcentajes sobre la aportación habitual (como hoy).

### Migración de 6.0 a 6.1
- RF-23: La migración de configuración de 6.0 a 6.1:
  1. Pasa los índices elegidos a la lista Índices, en el mismo orden, salvo las criptomonedas (BTC-USD).
  2. Pasa las criptomonedas a la lista Cripto con el mismo símbolo, así que el precio sigue en USD.
  3. Pasa las listas del día de EE. UU. elegidas a Acciones.
  4. Pasa el ETF del seguimiento de caídas a la lista ETF como primer valor y lo marca como seguido, con sus niveles, su nombre y sus intervalos.
  5. Pone las nuevas secciones en el sitio de «Borsa» dentro del orden: Índices, Acciones, ETF y Cripto. Si «Borsa» estaba oculta, las cuatro quedan ocultas.
  Lo demás no cambia (spec 002, RF-5 y RF-6).
- RF-24: CUANDO un usuario de 6.0 abre el panel tras migrar, EL SISTEMA muestra los mismos valores, las mismas listas del día y el mismo seguimiento de caídas que antes, repartidos en las nuevas listas. Las únicas novedades visibles en ellos son los minigráficos y el máximo con cierres diarios (RF-21).

### Valores por defecto
- RF-25: Para un usuario nuevo:
  - Índices: IBEX 35, Euro Stoxx 50, S&P 500 y Nasdaq.
  - Acciones: las que más suben y las que más bajan de EE. UU.
  - ETF y Cripto: vacías, como el seguimiento de caídas, hasta que se elijan en el modo guiado o en Ajustes.

### Pendientes de 6.0
- RF-26: SI un medio responde 403 a la petición de noticias, ENTONCES EL SISTEMA la repite una vez con la identificación propia del panel, en la misma ronda (The Guardian).
- RF-27: EL SISTEMA muestra el nombre de las provincias de carburantes (desplegable de Ajustes y zona del panel) en el idioma de la interfaz:
  - en catalán, su nombre en catalán;
  - en castellano e inglés, el nombre oficial en castellano.
- RF-28: El mensaje final del instalador remite a Ajustes (⚙ en el panel o el icono junto al reloj), no a «Configura…».

## Requisitos no funcionales
- Sin fuentes de datos nuevas (Yahoo Finance ya lo es) ni dependencias nuevas.
- Peticiones a Yahoo por ronda:
  - una por cada 20 valores distintos de las cuatro listas;
  - una por lista del día marcada, y sus valores se suman a la cotización en bloque (para su minigráfico);
  - por valor seguido, una corta en cada ronda de su intervalo y una con todo el histórico cada 7 días, como hoy.
- Ninguna petición lleva datos personales; las listas del usuario solo viven en config.json.
- Los tests van con respuestas guardadas de Yahoo (red simulada), como el resto.
- Cada sección nueva se añade solo con su definición, su pintor, sus textos en los tres idiomas y su dato en la demo (spec 002, RF-2).

## Casos límite
- Ticker que deja de existir (fusión, exclusión de bolsa): Yahoo lo omite en la respuesta en bloque; se trata como «no responde» (RF-5) y Ajustes lo marca para quitarlo.
- Mismo valor en dos listas: se permite; se pide una sola vez por ronda (RF-6).
- Valor seguido que el usuario quita de su lista: deja de ser seguido; al guardar, Ajustes avisa de que se pierden sus niveles.
- Bolsa cerrada (fin de semana, festivo): precio y variación de la última sesión, con la hora de esa sesión. Las criptomonedas cotizan siempre.
- Más de 20 valores entre las cuatro listas: se piden en varias peticiones de 20; Ajustes no pone tope.
- Valor sin cierres suficientes para el minigráfico (recién listado): se muestra sin minigráfico.
- Criptomoneda sin par en EUR (SUI, TON, UNI): se ofrece en USD con su moneda a la vista.
- Usuario de 6.0 sin ETF en el seguimiento de caídas: ETF queda sin configurar y el seguimiento, vacío.
- Usuario de 6.0 sin Bitcoin en sus índices: Cripto queda sin configurar.
- Usuario de 5.x: pasa por las dos migraciones seguidas (spec 002 y esta).

## Fuera de alcance
- Datos de TradingView en el panel (no tiene API pública para cuentas personales) y sus widgets incrustables.
- CoinGecko y cualquier otra fuente de criptomonedas.
- Lista del día de criptomonedas («las N primeras»): el catálogo fijo la sustituye.
- Alertas o notificaciones de precio.
- Carteras, importes, número de participaciones o rentabilidad: el panel no guarda importes.
- Listas del día de ETF de Europa (Yahoo no tiene) y de bolsas que devuelven valores marginales (Alemania, Francia, Reino Unido).
- Intervalo propio para las listas de mercado.
- Tema, fuentes y rediseño: versión 6.2.

## Criterios de aceptación
- Cada RF con su test (red simulada) o, si solo se ve con ventanas reales, con su comprobación en `--demo` apuntada.
- Tests con respuestas guardadas:
  - cotizaciones en bloque, con un ticker que falta, un valor repetido en dos listas y más de 20 valores;
  - listas del día que fallan;
  - búsqueda de Yahoo, también con un par de cripto solo en USD;
  - histórico diario para el máximo (RF-5, RF-6, RF-10, RF-13, RF-16, RF-21).
- Test: los catálogos no repiten símbolos y cada entrada tiene su símbolo de TradingView. Con `probar_fuentes`, todos los tickers del catálogo responden en Yahoo (RF-12, RF-15).
- Test: deducción del símbolo de TradingView por bolsa (RF-17).
- Tests de migración:
  - un config.json de 6.0 llega a 6.1 como dice RF-23 (índices sin BTC-USD, BTC-USD en Cripto, listas del día, ETF seguido con sus niveles, orden y visibilidad);
  - uno de 5.x pasa por las dos migraciones;
  - la plantilla da los valores de RF-25.
- Test: un medio con 403 se repite con la identificación propia y entra (RF-26).
- Test: las provincias en los tres idiomas (RF-27).
- `--demo` en ca, es y en, con capturas revisadas: las cuatro listas con minigráficos, el seguimiento de dos valores (un ETF y una cripto) y Ajustes › Mercados con búsqueda.
- Instalado sobre la copia real con su config.json de 6.0: migra y muestra lo mismo que antes más los minigráficos.
- README, docs/configuracion.md y docs/fonts.md (The Guardian) al día. VERSION 6.1.0 en su `release/6.1.0`.

## Decisiones (2026-12-04, del usuario)
1. Cripto con Yahoo Finance, no CoinGecko: sus condiciones excluyen las peticiones programadas sin clave y una clave opcional no lo arregla. Pares en EUR, catálogo fijo de unas 15 y caídas con el histórico de Yahoo.
2. Minigráfico de la última semana en todas las listas.
3. La migración mueve BTC-USD de Índices a Cripto sin cambiar el símbolo (mismo precio en USD); Índices queda solo con índices (y las materias primas y divisas que ya tenía).
4. Seguimiento de caídas en una sección aparte, con un bloque por valor.
5. Por defecto, Índices y Acciones como hoy; ETF y Cripto vacías hasta elegirlas.
6. The Guardian: ante un 403, se repite con la identificación propia del panel.

## Dudas abiertas
Ninguna.
