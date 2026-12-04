# Plan — Spec 002, Cimientos (6.0.0)
Estado: aprobado (2026-12-04), con dos ajustes: datos neutros al pasar cada sección al registro y vuelta a 5.10.2 probada antes de instalar

Cómo se implementa la spec 002. La spec manda: si algo de aquí la contradice, gana la spec y se corrige el plan.

## Principios de ejecución
- Rama `release/6.0.0` desde `main`; cada fase, en su rama (`feat/…`, `refactor/…`) desde la release y juntada en local en ella. Un push y un PR al final; VERSION 6.0.0 una sola vez, en la release.
- Pasos pequeños: tests, ruff, mypy y revisión de privacidad en verde en cada commit. Las fases 1 a 5 no cambian lo que ve el usuario; las novedades (idioma, Ajustes, orden de secciones) llegan en las fases 6 a 8.
- Antes de tocar pywebview, Win32 o las peticiones con secretos, releer `docs/trampas.md`.

## Arquitectura

### Registro de secciones (RF-1 a RF-3)
- Paquete nuevo `src/panel_diario/sections/`: `base.py` con el contrato y un módulo por sección (`tiempo.py`, `avisos.py`, `agenda.py`, `plans.py`, `borsa.py`, `drawdown.py`, `llum.py`, `aire.py`, `carburants.py`, `esports.py`, `noticias.py`) y `registry.py` con la lista ordenada (`SECCIONES`).
- Contrato (`Seccion`, dataclass congelada):
  - `id`; `claves`: sus claves de config.json con su valor por defecto; `validar(cfg) -> list[str]` (claves de texto de error, no textos); `obtener(cfg) -> datos` (llama a su fuente de `sources/`, que no cambia de sitio: constitución, punto 3); `intervalo`: `GENERAL` o una función `cfg -> minutos`; `grupo_ajustes` (General, Noticias, Mercados, Casa…); `campos`: la descripción de sus controles en Ajustes (ver más abajo).
  - `configurada(cfg) -> bool`: lo que hoy decide «sin configurar» (sin clave, sin URL…).
- Pintor JS: `ui/panel/sections/<id>.js`, cada uno llama a `Secciones.registrar(id, {pintar(el, datos, ctx)})`. El panel pide a Python la lista de ids en orden y carga sus `<script>` dinámicamente: añadir una sección no toca `index.html` ni `panel.js` (RF-2). Los contenedores `<section>` se crean en el orden de `secciones.orden`.
- Demo: `demo.json` pasa a estar indexado por id de sección; un test exige datos de demo para cada sección registrada.
- `probar_fuentes.py` y `state.actualizar` recorren el registro.
- Test de RF-2: un registro de prueba con una sección falsa (definición + textos + demo) inyectado en los tests; se comprueba que aparece en la ronda de actualización, en la instantánea del panel, en el esquema de Ajustes, en los pasos del modo guiado y en la demo.
- Decisión documentada en `docs/decisiones/0001-registro-de-secciones.md`.

### config.json versionado (RF-4 a RF-10)
- Clave `config_version` (entero). Sin ella = 1 (todo 5.x). 6.0 = 2.
- `config_migrations.py`: `MIGRACIONES: dict[int, Callable[[dict], dict]]` (de N a N+1), funciones puras que copian el dict y solo tocan lo suyo (RF-6).
- `config.cargar_config`: lee → si versión < actual, copia el fichero a `config.json.v<N>.bak` (no se pisa con los `.bak` de cada guardado) → migra → escribe. Si versión > actual: no escribe y marca `config_futura` para el aviso del pie (RF-8). JSON inválido: como hoy, con el mensaje traducido (RF-9).
- Valores por defecto: `config.defaults()` = generales (idioma, ficha, atajo, intervalo, secciones…) + `claves` de cada sección. Lectura con `config.valor(cfg, "ruta.clave")`, que cae al defecto (RF-7). Las fuentes dejan de llevar sus propios `.get(…, defecto)` duplicados poco a poco (cada fuente, al pasar al registro).
- Migración 1 → 2 (RF-10, RF-16): quita `traduccio`; `idioma: "ca"`; `secciones: {"orden": [...orden actual del panel], "ocultas": []}`; en `pestanas`, quita `nombre` si coincide con el nombre de catálogo en catalán de ese id.
- Test con `tests/fixtures/config_5x.json`: un config.json real de 5.10 anonimizado (datos inventados, pasado por `check_privacy.py`).

### Idiomas (RF-11 a RF-16)
- `ui/i18n/ca.json`, `es.json`, `en.json`: única fuente de textos, claves planas con puntos (`panel.pie.actualizado`), variables `{hora}`. Plurales con claves `_one`/`_other` (los tres idiomas solo necesitan esos dos).
- Python: `i18n.py` con `t(clave, **vars)`, `idioma()` y `idioma_windows()` (`GetUserDefaultUILanguage` vía ctypes en `desktop/win32.py`, respetando la trampa de `_user32`: aquí es kernel32, con su propia copia). Lo usan la bandeja, los errores de config y los catálogos.
- JS: `ui/common/i18n.js` con `t()`, `fmtNum()`, `fmtFecha()` (`Intl` con `ca-ES`, `es-ES`, `en-GB`, RF-13). Los textos llegan por el puente (`api.textos()`), no por `fetch` de `file://`.
- **Las fuentes devuelven datos neutros** (fechas ISO, códigos, números), no frases: hoy algunas devuelven «avui 21:00», «des de…», «Les que més pugen». Así, cambiar de idioma repinta sin volver a pedir nada a la red y el último dato bueno sirve en cualquier idioma (RF-15). Se hace al pasar cada sección al registro (fase 6), junto con su pintor JS, que formatea esos datos con los textos aún en catalán en el código: cada sección se toca una sola vez y la fase 7 se queda en sustituir textos por `t()`.
- HTML: los textos fijos con `data-t="clave"`, que `i18n.js` rellena; `<html lang>` según el idioma.
- Cambio de idioma: `al_guardar` → `i18n.cambiar()` → repintar las ventanas abiertas (`window.evaluate_js("Panel.repintarIdioma()")`) y rehacer el menú de la bandeja (`icono.menu = …; icono.update_menu()`).
- Pestañas (RF-16): nombre = `pestana.nombre` si existe, si no `t("pestanas." + id)`.
- Tests: mismas claves en los tres, sin vacíos, mismas variables por clave; y un test que busca en `ui/**/*.js|html` y en los `.py` de interfaz cadenas con letras fuera de `t()`/`data-t` (lista de excepciones explícita: nombres propios, emojis).

### Fuera el traductor y avisos (RF-17 a RF-22)
- Se borran `sources/traduccion.py`, sus tests, su configuración en `app.py`, el `traduir_noticies` de `noticias.py` y la opción del asistente; la trampa del traductor sale de `docs/trampas.md`.
- Limpieza al arrancar (RF-18): borra `traduccions.json` y `traductor_pausa.json` de la carpeta de datos con `try/except OSError` (si OneDrive los bloquea, otra vez el próximo arranque).
- Avisos: del Atom se filtra como hoy (zona, severidad, fechas, máximo 4); de cada aviso que queda se pide su CAP (enlace `application/cap+xml`), se lee con `xml.etree` y se devuelve `{nivel, tipo (número de awareness_type), evento: {lang: texto}, descripcion: {lang: texto}, zona, inicio, fin}`. El panel compone el título con `t("avisos.tipo.<n>")` + nivel (RF-19) y elige el idioma más cercano: ca y es → `es-*`; en → `en-*`; si no hay, el primero (RF-20). Tipo fuera de los 13 de MeteoAlarm → evento original (RF-21). CAP caído → evento en inglés del Atom, sin descripción (RF-22). Como mucho 4 peticiones más por ronda, dentro del plazo.
- Tests con un Atom y dos CAP de ejemplo recortados y con zonas y textos inventados.

### Ajustes (RF-23 a RF-33)
- `wizard/` pasa a `settings/` (y `ui/wizard/` a `ui/settings/`): un solo puente `ApiAjustes` y una sola ventana con dos modos, `ajustes` (menú lateral) y `guiat` (pasos, «Salta», primer paso idioma) (RF-32). La ventana se oculta y se reabre, nunca hay dos (RF-33), como hace hoy el asistente.
- Esquema de campos: cada sección (y los grupos General, Secciones y Avanzado) declara `campos`: `{clave, tipo, etiqueta, min, max, opciones}` con `tipo` en `bool`, `entero`, `texto`, `opcion`, `lista`, o `widget:<nombre>` para los que necesitan lógica propia (ciudad, medios y pestañas, equipos, iCal, intereses, niveles de caídas, orden de secciones). Un renderizador genérico pinta los simples; los widgets, en `ui/settings/widgets/<nombre>.js`, reaprovechan el código actual del asistente (búsqueda de ciudad, de equipos, verificación de RSS e iCal, ticker).
- RF-24 en test: aplanar `config.defaults()` y comprobar que cada ruta está cubierta por algún `campo` (un `widget` declara qué rutas cubre); excepción única `config_version`.
- Guardar (RF-27, RF-28): el JS manda el config entero; Python valida con el `validar` de cada sección y los rangos de `campos`; si hay errores, devuelve `{ruta: clave_error}` y no escribe; si no, `guardar_config` (copia `.bak`) y aplica en caliente como hoy (`cfg.clear(); cfg.update(nueva)`), más idioma, atajo y modo de ficha.
- Cambios sin guardar (RF-29): el JS compara con el config de partida al cerrar y pregunta.
- Entradas: bandeja «Ajustos…» (y «Assistent…» quitado: el modo guiado se abre la primera vez o con `--asistente`), botón ⚙ en el pie del panel; el aviso «N per configurar» abre el grupo de la primera sección pendiente (RF-30). «Obre config.json», botón en Avanzado (RF-31).
- Orden y visibilidad (RF-25, RF-26): lista arrastrable con HTML5 drag and drop (sin librerías) y casilla por sección; `state.actualizar` no lanza las ocultas; el panel no las pinta.

### Red y actualización (RF-34 a RF-40)
- `comun.get` con una `requests.Session` por hilo (`threading.local`; `Session` no es segura entre hilos) y otra con el adaptador TLS compatible: reutiliza conexiones (RF-34).
- Reintentos propios en `comun.get`, no con `urllib3.Retry`: así se controla el plazo y no se loguea la URL (urllib3 la escribe en sus avisos de reintento, y la de la agenda es secreta). 3 intentos, esperas 1 s y 2 s, `Retry-After` en segundos o fecha si cabe en el plazo restante; 429, 5xx y `ConnectionError`/`Timeout`; ningún otro 4xx (RF-35). El plazo de la ronda viaja en un `contextvars.ContextVar` que fija `state.actualizar`; fuera de una ronda (asistente) no hay plazo de ronda.
- `state.actualizar`: `ThreadPoolExecutor(max_workers=6)`, `wait(timeout=90)`; las no terminadas → error `timeout` y conservan su dato; `shutdown(wait=False, cancel_futures=True)` (RF-37). Los hilos rezagados no escriben en el estado: solo el coordinador lo hace.
- `Estado.empezar()` comprueba y fija `actualizando` dentro del lock; `terminar()` lo libera en `finally` (RF-38).
- Planificador: el bucle despierta cada minuto y actualiza las secciones visibles cuyo intervalo ha vencido (`actualizado_en[id]`); «Actualitza ara» fuerza todas las visibles (RF-36, RF-40). `cache.json` guarda `actualizado_en` por sección (ISO): ver «Cambios de formato».
- El panel pinta «fa X min» en la cabecera de cada sección con `actualizado_en` (RF-39).

## Cambios de formato (piden permiso según AGENTS.md)
- **config.json**: `config_version`, `idioma`, `secciones.orden`, `secciones.ocultas`; fuera `traduccio`; `pestanas[].nombre` solo si es propio. Aprobado en la spec (RF-4, RF-10, RF-16, RF-25).
- **cache.json**: nuevo `actualizado_en: {id: ISO}`; `secciones` con datos neutros. Al cambiar de versión ya se descarta la caché de secciones (`state._cargar_cache`), así que no necesita migración. Aprobado (2026-12-04).
- **demo.json**: indexado por id de sección y con datos neutros.

## Fases (cada una deja todo en verde)
1. **Red**: sesiones, reintentos y plazo en `comun.get`. Tests de RF-34, RF-35.
2. **Actualización**: pool, plazo de ronda, lock y `actualizado_en`. Tests de RF-37, RF-38. Sin cambio visible.
3. **Config versionada**: `config_version`, marco de migraciones, `defaults()`, copia `.v1.bak`, versión futura; fixture 5.x. La migración 1 → 2 se completa en las fases siguientes y solo se activa al final (hasta entonces, sus tests).
4. **Registro, infraestructura**: contrato `Seccion`, `registry`, prueba de carga dinámica de `<script>` en WebView2, cargador de pintores y contenedores creados en el orden de config. `state`, `probar_fuentes` y la demo recorren el registro; las secciones aún no migradas siguen por el camino viejo (un adaptador temporal), así todo sigue en verde.
5. **Fuera el traductor**: RF-17, RF-18. Va antes de pasar noticias al registro para no tocarla dos veces.
6. **Secciones una a una**: por cada sección, en un solo paso: su definición en el registro, su fuente devolviendo datos neutros (fechas ISO, códigos, números), su pintor `ui/panel/sections/<id>.js` formateándolos (textos aún en catalán), sus datos de demo neutros, sus tests y comprobación `--demo`. Avisos se hace aquí con el detalle CAP (RF-19 a RF-22). Al acabar: se quita el adaptador temporal, test de RF-2, intervalos declarados (RF-36, RF-40) y decisión en `docs/decisiones/`.
7. **Idiomas**: infraestructura i18n y sustituir los textos por `t()`/`data-t` en todas las ventanas, bandeja, errores y catálogos; formatos según idioma, selector, cambio en caliente, idioma de Windows.
8. **Ajustes**: ventana nueva, campos por sección, widgets, Secciones (orden/visibilidad), Avanzado, modo guiado, entradas desde bandeja y pie; se borra el asistente viejo. Test de RF-24.
9. **Cierre**: migración 1 → 2 activa, «fa X min», documentación (README, configuracion.md, constitución, decisión, trampas, AGENTS.md por los nombres de carpetas), capturas `--demo` en ca, es y en; vuelta a 5.10.2 documentada y probada (`git checkout v5.10.2`, restaurar `config.json.v1.bak`, `instalar.bat`); después, prueba sobre la copia real con su config 5.10.2 y VERSION 6.0.0.

Detalle y casillas en `tasks.md`.

## Riesgos
- Fase 6 es la más larga y la que más toca la interfaz: sección a sección, comprobando `--demo` tras cada una.
- Carga dinámica de `<script>` en WebView2 desde `file://`: probarlo en la fase 4 antes de partir `panel.js`; si falla, `index.html` se genera al arrancar desde el registro (alternativa que mantiene RF-2).
- pystray: rehacer el menú en caliente; si `update_menu` no basta en Windows, el menú se construye con textos dinámicos (`MenuItem(lambda _: t(...))`).
- El CAP de otros países (si alguien usa MeteoAlarm fuera de España) puede traer otros idiomas: la regla «el más cercano, si no el primero» lo cubre.
