# Tareas — Spec 002, Cimientos (6.0.0)
Cada casilla, con sus tests en verde, lint, tipos y privacidad antes del commit. Entre paréntesis, los RF que cubre.

## 0. Preparación
- [x] Rama `release/6.0.0` desde `main`, con `spec/002-cimientos` (spec, plan y tareas) juntada.
- [x] Fixture `tests/fixtures/config_5x.json`: config real de 5.10 anonimizado, revisado con `check_privacy.py`.

## 1. Red (`feat/network-retries`)
- [x] Sesión por hilo y sesión TLS compatible en `comun` (RF-34).
- [x] Reintentos 429/5xx/conexión, sin reintento en otros 4xx, `Retry-After`, plazo por `ContextVar`, sin URL en logs (RF-35).

## 2. Actualización (`refactor/update-pool`)
- [x] `Estado.empezar()`/`terminar()` con el lock (RF-38).
- [x] Pool con plazo de ronda de 90 s; rezagados = fallo sin bloquear (RF-37).
- [x] `actualizado_en` por sección en el estado y en cache.json.

## 3. Config versionada (`feat/config-version`)
- [x] `config_version`, marco de migraciones y copia `config.json.v<N>.bak` (RF-4, RF-5, RF-6).
- [x] `defaults()` y `valor()` (RF-7).
- [x] Versión futura: no se escribe, aviso en el pie (RF-8). JSON inválido como hoy (RF-9).

## 4. Registro, infraestructura (`refactor/section-registry`)
- [x] Contrato `Seccion` y `registry` (RF-1); adaptador temporal para las secciones aún sin migrar.
- [x] `state`, `probar_fuentes` y demo recorren el registro; validación y «sin configurar» (RF-3).
- [x] Prueba de carga dinámica de `<script>` en WebView2 con `--demo`; cargador de pintores `ui/panel/sections/<id>.js`.
- [x] Contenedores del panel creados en el orden de config.

## 5. Fuera el traductor (`feat/remove-translator`)
- [x] Borrar traductor, su config, su opción y su trampa (RF-17).
- [x] Limpieza de sus ficheros al arrancar (RF-18).

## 6. Secciones una a una (`refactor/sections-<id>`)
Cada sección en un solo paso: definición en el registro, fuente con datos neutros (fechas ISO, códigos, números), pintor `ui/panel/sections/<id>.js` que los formatea (textos aún en catalán), demo neutra, tests y `--demo`.
- [x] tiempo
- [x] avisos, con detalle CAP: tipo, nivel, evento y descripción por idioma; caídas y tipo desconocido (RF-19 a RF-22)
- [x] agenda
- [x] plans
- [x] borsa
- [x] drawdown
- [x] llum
- [x] aire
- [x] carburants
- [x] esports (con F1 y MotoGP)
- [x] noticias
- [x] Quitar el adaptador temporal; test de la sección de prueba (RF-2; Ajustes, modo guiado y textos lo amplían en las fases 7 y 8).
- [x] Intervalo declarado por sección y planificador por minuto (RF-36, RF-40).
- [x] Decisión en `docs/decisiones/0001-registro-de-secciones.md`.

## 7. Idiomas (`feat/i18n`)
- [x] `ui/i18n/{ca,es,en}.json`, `i18n.py`, `ui/common/i18n.js`; tests de claves y variables (RF-12).
- [x] Textos del panel y de cada pintor de sección con `t()`/`data-t` (RF-11), con `--demo` tras cada ventana.
- [x] Bandeja, errores de config, catálogos, píldora (RF-11).
- [x] Formatos de fecha y número según el idioma (RF-13).
- [x] Idioma de Windows y por defecto inglés (RF-14); pestañas traducibles (RF-16).
- [x] Cambio de idioma en caliente: ventanas y bandeja (RF-15); lo dispara el guardado de Ajustes (fase 8).
- [x] Test de cadenas sueltas fuera de `t()` (panel, píldora, bandeja; Ajustes entra en la fase 8).

## 8. Ajustes (`feat/settings-window`)
- [x] Ventana con menú lateral y renderizador de campos simples (RF-23).
- [x] Widgets a partir del asistente: ciudad, medios y pestañas, equipos, iCal, intereses, niveles de caídas.
- [x] Grupo Secciones: mostrar/ocultar y arrastrar; ocultas sin red (RF-25, RF-26).
- [x] Guardar con validación y aplicación en caliente; errores por campo; aviso de cambios sin guardar (RF-27 a RF-29).
- [x] Test: cada clave tiene control (RF-24).
- [x] Bandeja y pie; «Obre config.json» en Avanzado (RF-30, RF-31).
- [x] Modo guiado con las mismas pantallas, idioma primero; una sola ventana (RF-32, RF-33). Borrar el asistente viejo.

## 9. Cierre
- [x] Migración 1 → 2 activa y probada con el fixture (RF-10, RF-16). Copia `config.json.v1.bak` idéntica byte a byte.
- [x] «fa X min» por sección (RF-39); en las cabeceras con botones o con el precio del ETF, debajo del título.
- [x] README, docs/configuracion.md, constitución punto 6, docs/trampas.md, AGENTS.md (carpetas nuevas).
- [x] Capturas `--demo` en ca, es y en, revisadas (panel, píldora, Ajustes y modo guiado, con búsqueda de textos de otro idioma: solo nombres propios). En el README, las de ca.
- [x] Vuelta a 5.10.2 documentada (README): `git checkout v5.10.2` en la copia, restaurar `config.json.v1.bak` como `config.json` (se pierde lo cambiado en 6.0) e `instalar.bat`.
- [x] Vuelta a 5.10.2 probada en un clon temporal con el config del fixture: instalar 6.0, migrar, volver y comprobar que 5.10.2 arranca con su config (con el panel real cerrado: comparten la carpeta de datos).
  - [x] Sin ventanas, con APPDATA propio: 6.0 migra y deja la copia v1 exacta; tras `git checkout v5.10.2` y restaurar la copia, 5.10.2 lee el config original tal cual, descarta la caché de 6.0 y pasan sus 341 tests.
  - [x] Arranque con ventanas, con el panel real cerrado (5.10.2 es de instancia única): «Arrancando Panel Diario 5.10.2», descarta la caché de 6.0 y abre el panel sin errores.
- [ ] Instalado sobre la copia real con su config de 5.10.2: migra y se ve igual salvo novedades.
- [x] VERSION 6.0.0, spec «implementada», push y PR.
