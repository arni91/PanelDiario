# Tareas — Spec 002, Cimientos (6.0.0)
Cada casilla, con sus tests en verde, lint, tipos y privacidad antes del commit. Entre paréntesis, los RF que cubre.

## 0. Preparación
- [ ] Rama `release/6.0.0` desde `main`, con `spec/002-cimientos` (spec, plan y tareas) juntada.
- [ ] Fixture `tests/fixtures/config_5x.json`: config real de 5.10 anonimizado, revisado con `check_privacy.py`.

## 1. Red (`feat/network-retries`)
- [ ] Sesión por hilo y sesión TLS compatible en `comun` (RF-34).
- [ ] Reintentos 429/5xx/conexión, sin reintento en otros 4xx, `Retry-After`, plazo por `ContextVar`, sin URL en logs (RF-35).

## 2. Actualización (`refactor/update-pool`)
- [ ] `Estado.empezar()`/`terminar()` con el lock (RF-38).
- [ ] Pool con plazo de ronda de 90 s; rezagados = fallo sin bloquear (RF-37).
- [ ] `actualizado_en` por sección en el estado y en cache.json.

## 3. Config versionada (`feat/config-version`)
- [ ] `config_version`, marco de migraciones y copia `config.json.v<N>.bak` (RF-4, RF-5, RF-6).
- [ ] `defaults()` y `valor()` (RF-7).
- [ ] Versión futura: no se escribe, aviso en el pie (RF-8). JSON inválido como hoy (RF-9).

## 4. Registro en Python (`refactor/section-registry`)
- [ ] Contrato `Seccion` y `registry` (RF-1).
- [ ] Una por una al registro: tiempo, avisos, agenda, plans, borsa, drawdown, llum, aire, carburants, esports, noticias.
- [ ] `state`, `probar_fuentes` y demo recorren el registro; validación y «sin configurar» (RF-3).
- [ ] Intervalo declarado por sección y planificador por minuto (RF-36, RF-40).

## 5. Registro en el panel (`refactor/panel-sections`)
- [ ] Prueba de carga dinámica de `<script>` en WebView2 con `--demo`.
- [ ] `ui/panel/sections/<id>.js` por sección; contenedores en el orden de config.
- [ ] Test de la sección de prueba (RF-2) y decisión en `docs/decisiones/0001-registro-de-secciones.md`.

## 6. Traductor fuera y avisos (`feat/alerts-cap`)
- [ ] Borrar traductor, su config, su opción y su trampa (RF-17).
- [ ] Limpieza de sus ficheros al arrancar (RF-18).
- [ ] Avisos con detalle CAP: tipo, nivel, evento y descripción por idioma; caídas y tipo desconocido (RF-19 a RF-22).

## 7. Idiomas (`feat/i18n`)
- [ ] `ui/i18n/{ca,es,en}.json`, `i18n.py`, `ui/common/i18n.js`; tests de claves y variables (RF-12).
- [ ] Sección a sección: datos neutros desde la fuente y textos con `t()` (RF-11), con `--demo` tras cada una.
- [ ] Bandeja, errores de config, catálogos, píldora (RF-11).
- [ ] Formatos de fecha y número (RF-13).
- [ ] Idioma de Windows y por defecto inglés (RF-14); pestañas traducibles (RF-16).
- [ ] Cambio de idioma en caliente: ventanas y bandeja (RF-15).
- [ ] Test de cadenas sueltas fuera de `t()`.

## 8. Ajustes (`feat/settings-window`)
- [ ] Ventana con menú lateral y renderizador de campos simples (RF-23).
- [ ] Widgets a partir del asistente: ciudad, medios y pestañas, equipos, iCal, intereses, niveles de caídas.
- [ ] Grupo Secciones: mostrar/ocultar y arrastrar; ocultas sin red (RF-25, RF-26).
- [ ] Guardar con validación y aplicación en caliente; errores por campo; aviso de cambios sin guardar (RF-27 a RF-29).
- [ ] Test: cada clave tiene control (RF-24).
- [ ] Bandeja y pie; «Obre config.json» en Avanzado (RF-30, RF-31).
- [ ] Modo guiado con las mismas pantallas, idioma primero; una sola ventana (RF-32, RF-33). Borrar el asistente viejo.

## 9. Cierre
- [ ] Migración 1 → 2 activa y probada con el fixture (RF-10, RF-16).
- [ ] «fa X min» por sección (RF-39).
- [ ] README, docs/configuracion.md, constitución punto 6, docs/trampas.md, AGENTS.md (carpetas nuevas).
- [ ] Capturas `--demo` en ca, es y en, revisadas.
- [ ] Instalado sobre la copia real con su config de 5.10.2: migra y se ve igual salvo novedades.
- [ ] VERSION 6.0.0, spec «implementada», push y PR.
