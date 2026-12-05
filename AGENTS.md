# AGENTS.md — Panel Diario
Widget de escritorio para Windows: una píldora con el tiempo que, al hacer clic, despliega un panel con avisos, agenda (iCal), planes cerca de casa (Cataluña), bolsa, ETF propio, luz, aire y polen, carburantes, deportes, F1/MotoGP y noticias por pestañas. La ventana de Ajustes (en modo guiado la primera vez) escribe config.json. Interfaz en catalán, castellano o inglés.

## Stack y estructura
- Python 3.12 + pywebview (ventanas píldora, panel y Ajustes) + pystray. Interfaz HTML/CSS/JS sin framework, unida a Python por el puente js_api. uv, ruff, mypy, pytest, pre-commit y GitHub Actions (windows-latest: el código y sus tests usan la API de Windows).
- `src/panel_diario/`: app.py (arranque, ventanas, puente y bucle), config.py y config_migrations.py (versión de formato), state.py (último dato bueno, caché e intervalos), i18n.py, `sections/` (cada sección definida una sola vez: datos, claves, validación, intervalo y campos de Ajustes; `registry.py`, la lista y el orden), `sources/` (una fuente por módulo, datos neutros; red solo por `comun.get`), `catalog/` (datos públicos: medios, mercados, deportes, carburantes, intereses), `settings/` (Ajustes: esquema, comprobaciones y puente), `desktop/` (Windows: bandeja y win32), `ui/<ventana>/` (.html, .css y .js separados; `common/` compartido; `panel/sections/` un pintor por sección; `settings/widgets/` los controles con lógica propia), `ui/i18n/` (textos ca, es y en, para Python y JS), demo.json y probar_fuentes.py.
- `tests/` replica el árbol de `src/`. `docs/`: configuracion.md (referencia de config.json), fonts.md (RSS descartados), trampas.md, decisiones/ (por qué de las decisiones de arquitectura) y capturas/. `scripts/generar_logo.py` dibuja el logo (única fuente).
- `docs/constitution.md`: principios del producto. `specs/NNN-nombre/spec.md`: qué y por qué de cada funcionalidad (skill `sdd`).

## Comandos (en la raíz)
- Tests: `uv run python -m pytest` (red simulada, sin internet)
- Lint, formato y tipos: `uv run python -m ruff check` · `uv run python -m ruff format` · `uv run python -m mypy`
- Ejecutar: `uv run python -m panel_diario [--consola] [--demo] [--asistente] [--idioma ca|es|en]` · Instalar o reiniciar: `instalar.bat` (`/silencioso` sin pausas)
- Revisión de privacidad: `uv run python scripts/check_privacy.py` (también en pre-commit y en la CI) · Fuentes reales: `uv run python -m panel_diario.probar_fuentes`

## Convenciones
- Nombres en inglés; comentarios y documentación en castellano, salvo el README, en inglés; textos de usuario en `ui/i18n/{ca,es,en}.json`, nunca fijos en el código (lo vigila tests/test_cadenas_sueltas.py).
- Un módulo por responsabilidad, con cabecera de 1-3 líneas; type hints; comentarios del porqué.
- Ramas desde `main`, juntadas en local en la `release/X.Y.Z` de su versión; un push y un PR por versión (los cambios del propio CI, en un PR aparte). VERSION en `src/panel_diario/__init__.py` (visible al pie del panel): sube una vez, en su `release/X.Y.Z`; al fusionarla, etiqueta `vX.Y.Z`.
- Si cambia config.json o la arquitectura: README y docs/configuracion.md al día.
- Capturas solo con `--demo`, recortando cada ventana y revisándolas antes de guardarlas.
- Skills en `.agents/skills/` con copia idéntica en `.claude/skills/`: se cambian las dos.

## Reglas de dominio y trampas
- Una fuente caída nunca rompe el panel: lanza excepción y state.py conserva el último dato bueno (aviso en el pie). Sin su clave, devuelve `{"sin_clave"/"sin_url"/"sin_configurar": True}` y la interfaz la oculta.
- Noticias en su idioma, sin traducir. Pestañas, equipos y textos salen de config.json, nunca fijos en el código.
- Una sección nueva: `sections/<id>.py` (con sus `campos`), `ui/panel/sections/<id>.js`, sus textos en los tres idiomas y su dato en demo.json; nada más (docs/decisiones/0001).
- RSS: comprobar que responde con noticias recientes antes de añadirlo; los descartados, a docs/fonts.md.
- Repositorio público: lo personal (claves, URLs iCal, ubicación, importes, gustos) vive solo en config.json, sus copias `config.json*.bak` y `.privado/`. Demo, tests y capturas con datos inventados.
- Un fallo se reproduce primero con un test; si solo se ve con ventanas reales, se prueba con `--demo` y se apunta en docs/trampas.md.
- **Lee `docs/trampas.md` antes de tocar pywebview, Win32, uv, .bat o las peticiones con secretos en la URL.**

## Antes de tocar nada
- Lee la spec activa y, si existe, `.privado/memoria.md` (fuera de git). Lo que no esté en la spec se pregunta; la spec se cambia antes que el código.
- No des nada por hecho sin comprobarlo: tests, lint, tipos y revisión de privacidad en verde antes de cada commit; si cambia la interfaz, arranca `--demo` y comprueba la ventana afectada.

## Límites
- ✅ Siempre: los comandos de arriba en verde antes de cada commit; subir VERSION en la `release/X.Y.Z`.
- ⚠️ Pregunta antes: dependencias nuevas, fuentes de datos nuevas, cambios en el formato de config.json o de cache.json.
- 🚫 Nunca: datos personales en ficheros versionados; saltarse pre-commit; editar `CLAUDE.md` (solo importa `@AGENTS.md`); loguear `str(ex)` de una petición con secretos en la URL.
