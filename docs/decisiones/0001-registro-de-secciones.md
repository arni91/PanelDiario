# 0001 — Registro de secciones
Fecha: 2026-12-04 · Spec 002 (6.0.0 Cimientos), RF-1, RF-2 y RF-36

## Contexto
Hasta 5.x, cada sección del panel estaba repartida por todo el código: su fuente en `sources/`, su
nombre fijo en `state.py`, su `<section>` en `index.html`, su función de pintar en `panel.js`, su
caso en `probar_fuentes.py`, su clave en el pie, sus datos en `demo.json`... Añadir una sección
obligaba a tocar seis o siete ficheros, y quitarla, a acordarse de todos. Además, las fuentes devolvían
frases ya escritas en catalán («avui 21:00», «Les que més pugen»), lo que impedía traducir el panel
sin volver a pedir los datos a la red.

## Decisión
Cada sección se describe una sola vez:

- **Python**: `sections/<id>.py` define una `Seccion` (`sections/base.py`) con su id, sus claves de
  config.json con su valor por defecto, su validación (claves de error, no textos), cómo obtiene los
  datos (llamando a su fuente de `sources/`), su intervalo (el general o una función), si tiene
  pintor, su grupo de Ajustes y su prueba en `probar_fuentes`. `sections/registry.py` tiene la única
  lista, en el orden por defecto del panel; todo lo demás (actualización, panel, valores por defecto,
  probar_fuentes, demo) la recorre.
- **JS**: `ui/panel/sections/<id>.js` registra su pintor con `Secciones.registrar(id, {pintar})`. El
  panel recibe de Python la lista de secciones visibles en su orden, carga sus scripts y crea los
  `<section>` que falten: una sección nueva no toca `index.html` ni `panel.js`.
- **Datos neutros**: las fuentes devuelven fechas ISO locales, códigos, ids y números; el pintor los
  formatea. Los nombres propios (medios, equipos, índices, provincias) van tal cual.
- **Intervalos**: cada sección sigue el intervalo general o declara el suyo (hoy, solo el seguimiento
  de caídas). El bucle despierta cada minuto y pide las secciones vencidas según su último dato bueno
  (`actualizado_en`, en cache.json) o su último intento (en memoria, para no reintentar cada minuto una
  fuente caída). «Actualitza ara» las pide todas.

Un test (`tests/sections/test_seccion_nueva.py`) inyecta una sección de prueba y comprueba que se
actualiza, llega al panel con su pintor, toma sus valores por defecto y sale en la demo. Otro
(`test_registry.py`) exige que cada sección registrada tenga datos de demo y que los pintores JS y el
registro coincidan.

## Alternativas descartadas
- **Descubrir las secciones importando todos los módulos de `sections/`**: ahorra una línea en
  `registry.py`, pero el orden por defecto quedaría implícito y un fichero suelto se colaría en el panel.
- **Un único `panel.js` con un `switch` por id**: mantenía todo en un fichero, pero añadir una sección
  seguía tocando el panel y los tests de cada pintor necesitaban cargar el panel entero.
- **Plantillas HTML por sección servidas desde Python**: mezclaba el formato (que depende del idioma)
  con la obtención de datos, justo lo que impide cambiar de idioma sin volver a la red.

## Consecuencias
- Añadir una sección = su fuente, su `sections/<id>.py` en el registro, su pintor, sus datos de demo
  y sus tests. Con la fase 7 se añaden sus textos en `ui/i18n/`, y con la fase 8, sus controles en Ajustes.
- El formato de cache.json cambia (fechas ISO, `actualizado_en`): la caché de una versión anterior se
  descarta al arrancar, como ya se hacía con cualquier cambio de versión.
- Las secciones con estado propio en la interfaz (pestañas de noticias, «Avui/Setmana» de la agenda)
  lo guardan dentro de su pintor.
