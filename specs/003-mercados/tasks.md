# Tareas — Spec 003, Mercados (6.1.0)
Cada casilla, con sus tests en verde, lint, tipos y privacidad antes del commit. Entre paréntesis, los RF que cubre.

## 0. Preparación
- [x] Rama `release/6.1.0` desde `main`, con la spec, el plan y las tareas juntados.

## 1. Fuente Yahoo en bloque (`feat/yahoo-batch`)
- [x] `cotizaciones` en lotes de 20 con minigráfico de 7 días y cierre anterior; ausentes omitidos (RF-2, RF-5, RF-6, RF-11).
- [x] Caché de ronda compartida entre las cuatro listas (RF-6).
- [x] `del_dia` con los ids de EE. UU., España y ETF; fallo omitido (RF-8 a RF-10).
- [x] `buscar` por tipo; cripto con preferencia por EUR (RF-13, RF-16).

## 2. Catálogos (`feat/markets-catalog`)
- [x] Índices (sin Bitcoin), acciones, ETF y cripto con símbolo de TradingView, comprobados con peticiones reales (RF-12, RF-15).
- [x] `tradingview_de` por sufijo y bolsa (RF-17).
- [x] `probar_fuentes` comprueba todo el catálogo.

## 3. Listas en el panel (`feat/market-lists`)
- [x] Secciones `indices`, `acciones`, `etf`, `cripto` con fábrica común; `borsa` fuera (RF-1, RF-7).
- [x] Pintor común, minigráfico SVG propio y clic a TradingView (RF-2 a RF-4).
- [x] demo.json y textos en ca, es y en.

## 4. Seguimiento de caídas de varios valores (en `feat/market-lists`)
- [x] Caché por símbolo; histórico con cierres diarios; caché de 6.0 descartada (RF-21).
- [x] Un bloque por seguido en el panel (RF-19, RF-20, RF-22).

## 5. Ajustes (en `feat/market-lists`)
- [x] `widget:valores`: catálogo, búsqueda, orden, quitar, nombre propio y TradingView (RF-14 a RF-18).
- [x] Listas del día como opciones (RF-8, RF-9).
- [x] `widget:seguidos` con niveles por valor; limpieza al guardar (RF-19, casos límite).
- [x] Paso Mercados del modo guiado.

## 6. Migración y plantilla (en `feat/market-lists`: las fases 3 a 6 dependen unas de otras y no pasan los tests por separado)
- [x] Migración 2 → 3 (RF-23, RF-24) con tests de 6.0 → 6.1 y 5.x → 6.1.
- [x] `config.example.json` en versión 3 con los valores de RF-25.

## 7. Pendientes de 6.0 (`fix/6.0-leftovers`)
- [x] Noticias: reintento con la identificación propia ante un 403 (RF-26).
- [x] Provincias de carburantes en el idioma de la interfaz (RF-27).
- [x] Mensaje final de `instalar.bat` (RF-28).

## 8. Cierre
- [x] README, docs/configuracion.md, docs/fonts.md, docs/trampas.md si hace falta.
- [x] Capturas `--demo` en ca, es y en, revisadas.
- [x] VERSION 6.1.0 en `release/6.1.0`; parar antes del push y el PR.
- [ ] Tras fusionar: copia real con su config de 6.0 (migra y se ve igual más los minigráficos).
