# Plan — Spec 003, Mercados (6.1.0)
Estado: escrito (2026-12-04); el usuario pidió encadenar la implementación sin esperar aprobación

Cómo se implementa la spec 003. La spec manda: si algo de aquí la contradice, gana la spec y se corrige el plan.

## Principios de ejecución
- Rama `release/6.1.0` desde `main`. Cada fase, en su rama desde la release y juntada en local en ella. Un push y un PR al final; VERSION 6.1.0 una sola vez, en la release.
- Tests, ruff, mypy y revisión de privacidad en verde en cada commit. Respuestas de Yahoo guardadas como fixtures recortados (datos públicos de mercado, sin nada personal).
- Las secciones nuevas siguen la regla de 6.0: `sections/<id>.py` con sus `campos`, `ui/panel/sections/<id>.js`, textos en ca, es y en, y su dato en demo.json (docs/decisiones/0001).

## Formato de config.json (versión de formato 3)
```json
"indices":  {"valores": [{"simbolo": "^IBEX", "tradingview": "BME:IBC"}]},
"acciones": {"valores": [], "del_dia": ["day_gainers", "day_losers"]},
"etf":      {"valores": [{"simbolo": "VWCE.DE", "tradingview": "XETR:VWCE", "nombre": "El meu ETF"}], "del_dia": []},
"cripto":   {"valores": [{"simbolo": "BTC-EUR", "tradingview": "BTCEUR"}]},
"drawdown": {"seguidos": [{"simbolo": "VWCE.DE", "niveles": [{"caida": -10, "extra_pct": 50}]}],
             "actualizar_minutos": 30, "recalcular_dias": 7}
```
- Un valor: `simbolo` (Yahoo), `tradingview` (puede faltar: RF-4) y `nombre` solo si el usuario lo ha puesto (RF-18). El nombre que se ve: el propio, si no el del catálogo, si no el de Yahoo.
- `del_dia`: ids de listas del día. Acciones: `day_gainers`, `day_losers`, `most_actives` (EE. UU.) y `day_gainers_es`, `day_losers_es`, `most_actives_es`; ETF: `most_actives_etfs`. Índices y Cripto no tienen la clave (no hay listas del día que ofrecer).
- `drawdown.seguidos`: en el orden en que se marcaron (RF-20); un seguido cuyo símbolo no está en ninguna lista se quita al guardar, con aviso (casos límite).
- Desaparecen `borsa` y `drawdown.ticker`, `drawdown.nombre` y `drawdown.niveles`.

## Migración 2 → 3 (`config_migrations._v2_a_v3`, RF-23)
1. `borsa.indexs`: los símbolos de criptomoneda (los del grupo cripto del catálogo de 6.0, es decir `BTC-USD`, o cualquiera acabado en `-USD`/`-EUR` con tipo cripto) van a `cripto.valores` con el mismo símbolo; los demás, a `indices.valores` en su orden. `tradingview` del catálogo si lo tiene.
2. `borsa.moviments` → `acciones.del_dia`.
3. `drawdown.ticker` (si hay) → primer valor de `etf.valores` (con `nombre` si lo había) y `drawdown.seguidos = [{simbolo, niveles}]` (niveles de 6.0 o, si no había, ninguno: se usan los de por defecto). Se conservan `actualizar_minutos` y `recalcular_dias`.
4. `secciones.orden`: `borsa` se sustituye por `indices, acciones, etf, cripto` en su sitio; si `borsa` estaba en `ocultas`, las cuatro también.
5. Se quita `borsa`. Lo que no se conoce, tal cual.
- `config.example.json`: `config_version` 3 y los valores de RF-25.
- Tests: 6.0 → 6.1 (todos los puntos), 5.x → 6.1 (dos migraciones, con `tests/fixtures/config_5x.json`) y plantilla.

## Fuente: Yahoo en bloque (`sources/markets.py`, RF-5, RF-6, RF-10, RF-11)
- `cotizaciones(simbolos) -> dict[simbolo, dict]`: `v7/finance/spark` con `range=7d&interval=1h`, en lotes de 20. De cada valor: precio (`regularMarketPrice`), moneda, cierre anterior (`previousClose`), variación, hora de la última cotización (ISO local) y minigráfico (cierres horarios sin nulos, reducidos a unos 60 puntos para no engordar cache.json). Los que no vuelven, ausentes.
- Ronda compartida (RF-6): las cuatro secciones corren en paralelo. `cotizaciones_de_la_ronda(cfg)` junta los símbolos de las cuatro listas, los pide una vez y guarda el resultado con un lock y una vida de 2 minutos; cada sección toma los suyos. Si la petición falla, cada sección lanza y conserva su último dato bueno.
- `del_dia(id, n=5)`: el screener de hoy (`scrIds`), igual que `movers`, con los ids nuevos. Un fallo se registra y se omite (RF-10).
- `buscar(texto, tipo)`: `v1/finance/search`, filtrado por `quoteType` (INDEX, EQUITY, ETF, CRYPTOCURRENCY; en Índices también FUTURE y CURRENCY, como el oro o el euro/dólar de hoy) → `[{simbolo, nombre, bolsa, tradingview}]`. En cripto (RF-13): se cambia `-USD` por `-EUR`, se comprueba con una cotización en bloque y se ofrece el de EUR si existe; si no, el de USD.
- Todas las peticiones a Yahoo con la misma identificación de navegador de hoy y los reintentos de `comun.get`.

## Catálogos (`catalog/markets.py`, RF-12, RF-15, RF-17)
- `Valor(simbolo, nombre, tradingview, grupo)` y cuatro tuplas: `INDICES` (los de hoy sin Bitcoin, con su símbolo de TradingView), `ACCIONES` (unas 30: las de mayor peso del IBEX 35, del Euro Stoxx 50 y de EE. UU.), `ETFS` (los 9 UCITS de hoy y algunos más; SPY, QQQ, VOO, IVV, VTI…) y `CRIPTO` (unas 15 en EUR, sin monedas estables). `ETF_HABITUALES` sale de `settings/checks.py`.
- `tradingview_de(simbolo, bolsa) -> str`: por sufijo de Yahoo o código de bolsa (`.DE`/GER → `XETR`, `.MC`/MCE → `BME`, NYQ → `NYSE`, NMS/NGM/NCM → `NASDAQ`, PCX → `AMEX`, `.L`/LSE → `LSE`, `.MI`/MIL → `MIL`, `.AS`/AMS y `.PA`/PAR → `EURONEXT`; cripto `BTC-EUR` → `BTCEUR`). Desconocida: "".
- Cada símbolo del catálogo se comprueba antes del commit con peticiones reales a Yahoo (spark) y a la página de símbolo de TradingView; `probar_fuentes` repite la de Yahoo.
- El enlace que se abre: `https://www.tradingview.com/chart/?symbol=<simbolo>` (abre el gráfico con la sesión del usuario).

## Secciones y panel (RF-1 a RF-5, RF-7)
- `sections/indices.py`, `acciones.py`, `etf.py` y `cripto.py`: un módulo común `sections/_mercado.py` con la fábrica (claves, validación, obtener y campos de una lista); cada fichero declara la suya. `borsa.py` se borra.
- Datos neutros de una lista: `{"valores": [{simbolo, nombre?, tradingview?, precio, moneda, cambio_pct, hora, serie}], "del_dia": [{id, valores: [...] }]}`. El nombre del catálogo lo resuelve Python al construir el dato (es un nombre propio); los genéricos («Or») van por clave de i18n, como en 6.0.
- Pintor común `ui/panel/mercado.js` (incluido en index.html: lo usan las cuatro) y `ui/panel/sections/<id>.js`, de una línea cada uno. Minigráfico en `ui/panel/minigrafico.js`: SVG en línea con los puntos normalizados, verde o rojo según RF-3, sin nada externo.
- Clic en un valor con `tradingview` → `api.abrir(url)`, igual que los enlaces de hoy.
- `registry.py`: `indices, acciones, etf, cripto` en el sitio de `borsa`.

## Seguimiento de caídas (RF-19 a RF-22)
- `sources/drawdown.py`: por cada seguido, la caché de 6.0 pasa a `drawdown.json` como `{simbolo: {...}}`. La caché de 6.0 (un solo `ticker`) se descarta: así se recalcula con cierres diarios (RF-21).
- Histórico con `period1=0&period2=<ahora>&interval=1d` (cierres diarios; `range=max` los da semanales o mensuales). Precio con `range=5d` como hoy.
- Resultado: `{"valores": [{simbolo, nombre, precio, moneda, hora, maximo, fecha_maximo, primer_dato, caida, nivel, niveles, desactualizado?}]}`; un valor que falla sin dato guardado se omite con aviso en el log; si fallan todos, la sección lanza.
- Pintor `ui/panel/sections/drawdown.js`: un bloque por valor con la barra de hoy.

## Ajustes (RF-14 a RF-19)
- Campos de cada lista: `<lista>.valores` con `widget:valores` y `<lista>.del_dia` como `lista` con opciones (Acciones y ETF).
- `widget:valores` (`ui/settings/widgets/valores.js`):
  - la lista actual (nombre, símbolo, campo de nombre propio, campo de TradingView, ↑/↓, quitar);
  - el catálogo de la lista en chips por grupo;
  - el buscador, con botón e Intro.
  Python le da el catálogo en `inicio()` y `ApiAjustes.buscar_valor(texto, lista)` lo llama.
- `widget:seguidos` (grupo Mercados, campo `drawdown.seguidos`): lista los valores de las cuatro listas tal como están en la ventana, con una casilla «seguir caídas» y, en los marcados, el editor de niveles (el widget `niveles` de hoy, reutilizado).
- `esquema.preparar`: limpia y valida `valores` (símbolo no vacío, sin repetidos en la misma lista), `del_dia` (ids conocidos) y `seguidos` (quita los que no están en ninguna lista y lo devuelve como aviso no bloqueante; niveles como hoy).
- Modo guiado: el paso Mercados muestra las cuatro listas y el seguimiento.

## Pendientes de 6.0 (RF-26 a RF-28)
- Noticias: si el feed responde 403 con la identificación de navegador, un segundo intento con `comun.UA` en la misma ronda; test con la red simulada. docs/fonts.md: nota de The Guardian.
- Provincias: `sources/carburants` devuelve el código de provincia (dato neutro) y la interfaz lo traduce con `carburants.provincia.<código>` en ca (nombre catalán) y es y en (nombre oficial en castellano); el desplegable de Ajustes usa las mismas claves. `catalog/fuel.py` sigue guardando los nombres para reconocer la provincia de la geocodificación.
- `instalar.bat`: el mensaje final remite a Ajustes (⚙ o el icono junto al reloj). CRLF intacto.

## Demo y documentación
- demo.json: las cuatro listas con minigráficos inventados (series deterministas), dos seguidos (un ETF y una cripto).
- README (tabla de secciones), docs/configuracion.md (formato nuevo), docs/fonts.md, docs/trampas.md si sale alguna. Capturas `--demo` en ca, es y en.

## Riesgos
- El endpoint `spark` es tan no oficial como el resto de Yahoo: si deja de responder, la sección conserva el último dato bueno (RF-5). La caché de ronda evita multiplicar el daño.
- Símbolos de TradingView de índices y materias primas no siguen una regla: se fijan a mano en el catálogo y se comprueban.
