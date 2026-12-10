<p align="center">
  <img src="docs/social-preview.png" alt="Panel Diario: weather, markets, news and sports in one desktop widget that stays out of your way">
</p>

# Panel Diario

A Windows desktop widget that brings the day's essentials into one glanceable panel with a newspaper layout, in light or dark: weather and official alerts, calendar, nearby cultural events, markets, electricity and fuel prices, air quality, sports and news from a catalogue of 106 outlets. A small pill on the desktop shows the temperature; one click opens the panel.

[![CI](https://github.com/arni91/PanelDiario/actions/workflows/ci.yml/badge.svg)](https://github.com/arni91/PanelDiario/actions/workflows/ci.yml)

## Demo

<p align="center">
  <img src="docs/capturas/panel.png" width="31%" alt="Panel in the light theme with weather alerts, hourly and six-day forecast, and air quality and pollen">
  <img src="docs/capturas/panel-oscuro.png" width="31%" alt="The same panel in the dark theme">
</p>
<p align="center">
  <img src="docs/capturas/panel-mercados.png" width="31%" alt="ETF list with two of today's top-mover lists in USD and, at the end of the card, the drawdown of a tracked ETF">
  <img src="docs/capturas/panel-plans.png" width="31%" alt="Nearby events for you, each tagged with its interests">
  <img src="docs/capturas/panel-noticias.png" width="31%" alt="Folded sections and news by tab, including the topic tabs">
</p>
<p align="center">
  <img src="docs/capturas/ajustes.png" width="48%" alt="Settings window, General group with theme, accent colour and density">
  <img src="docs/capturas/ajustes-plans.png" width="48%" alt="Settings window, Events group with interests grouped by family">
</p>

Top: alerts, weather and air quality in the light theme and the dark one. Middle: the ETF list with today's top movers and, at the end of its card, the drawdown of a tracked ETF; nearby events tagged with their interests; folded sections and news by tab. Below, Settings with the appearance options and the interests grouped by family. Taken with `--demo`: invented data, no network, and a fixed clock (today at 10:30). The interface is in Catalan, Spanish or English (shown here in Catalan); each headline stays in its outlet's language.

Every section folds, and the panel opens with all of them folded: the headers alone tell you whether there is an alert or how many events are nearby.

Appearance (Settings › General, applied without a restart): **theme** automatic (follows the Windows app mode), light or dark; **accent colour** blue (the default), vermilion, Prussian blue, bottle green, ochre or plum; **density** comfortable or compact. Weather icons and charts are drawn in the same style; the fonts, Newsreader and IBM Plex Mono, ship with the app, so nothing is loaded from the internet.

| Section | What it shows | Data source |
|---|---|---|
| Weather and alerts | Now, next hours, six days, official warnings | Open-Meteo, MeteoAlarm |
| Calendar | Today's and this week's events | Any iCal calendar (Google, Outlook, iCloud) |
| Nearby events | Exhibitions, concerts, talks, family and outdoor plans within a set radius; 45 interests in 8 families (music, stage, arts and letters, family, traditions and festivities, learning, out and about, causes and values) put yours first | Agenda Cultural de Catalunya (open data) |
| Air and pollen | European air quality index and today's pollen | Open-Meteo |
| Electricity | Hourly price today, current and average price, the three cheapest hours and the most expensive one | Red Eléctrica (PVPC) |
| Fuel | Average price of petrol 95, 98 and diesel near home | Spanish Ministry of Industry |
| Indices, Stocks, ETFs, Crypto | Four lists of your own, picked from a catalogue of the most traded or searched: price, day change and a one-week sparkline; a click opens the chart on TradingView. Stocks, ETFs and crypto can add today's top movers (crypto ones in USD, with the currency on each row) | Yahoo Finance |
| Drawdowns | Inside the market list that holds each tracked asset, at the end of its card: its fall from the all-time high (daily closes) and how much extra to contribute at each level, as a % of your usual amount | Yahoo Finance |
| Sports | Upcoming matches (up to three) and last result of chosen teams, Formula 1 and MotoGP | ESPN, motogp.com |
| News | 106 outlets in tabs: news (Catalonia, Spain, Europe, world) and topics, from economy, technology and AI labs' announcements to health, climate, motoring, gaming, film and series, music, and travel and food | RSS, Google News |

## How it works

```mermaid
flowchart LR
    subgraph Internet
        APIs["Public APIs<br/>and RSS feeds"]
    end
    subgraph Python
        comun["sources/comun.get<br/>single HTTP entry"]
        sources["sources/*<br/>one module per source"]
        state["state.py<br/>parallel refresh,<br/>last good value"]
        app["app.py<br/>windows, bridge,<br/>refresh loop"]
        sections["sections/*<br/>one definition<br/>per section"]
        settings["settings/*<br/>schema, checks"]
    end
    subgraph Disk
        config[("config.json<br/>personal, not in git")]
        cache[("cache.json")]
    end
    subgraph UI["WebView2 (HTML/CSS/JS)"]
        pill["Pill"]
        panel["Panel"]
        aj["Settings"]
    end
    APIs --> comun --> sources --> sections --> state
    state <--> cache
    config --> state
    state --> app
    app <-->|js_api| panel
    app <-->|js_api| pill
    aj <-->|js_api| settings --> config
    sections --> settings
```

- **Refresh.** Each section has its own interval: the general `actualizar_minutos` (30 by default, never under 10) or one of its own (drawdowns). The four market lists share one batched request per refresh (up to 20 symbols per call). Every minute `state.py` asks the sections that are due, each in its own thread; hidden sections are never fetched. A source that fails raises; its section keeps the last good value, its header says how long ago that value is, and the panel footer names the sections that could not refresh (and counts news feeds that are down).
- **Sections.** Each section is defined once in `sections/`: how it gets its data, which keys it needs, how it is validated, its interval and its Settings fields. `sections/registry.py` holds the list and the default order; the panel paints each one with its own script in `ui/panel/sections/`.
- **Sources.** Each module in `sources/` turns one API into neutral data (numbers, codes, dates), never HTML or text in a given language. All network traffic goes through `comun.get`, so tests replace that single function and never touch the internet. A source that is turned off or missing its settings (iCal URL, location…) returns a "not configured" marker and the panel hides it.
- **Cache.** The latest data is saved to `cache.json`, so the panel shows something before the first refresh. A cache written by another version is dropped, because a section may have changed format.
- **Windows.** `app.py` creates three pywebview windows (pill, panel, Settings) and exposes a Python API to their JavaScript through `js_api`. pystray adds the tray icon and its menu, and a global hotkey (`atajo_teclado`, Ctrl+Alt+N in the default config) toggles the panel. Win32 calls through `ctypes` handle placement across monitors.
- **Settings.** One window with a side menu (general, sections, news, calendar, events, sports, markets, home, alerts, advanced), built from the fields each section declares. The first time it opens in guided mode, step by step, and every step can be skipped. Values are checked before saving (a wrong one is marked on its field) and applied at once, without a restart. A `config.json` from an older version is upgraded on start (`config_version`), keeping a copy of the original.
- **Languages.** Interface texts live in `ui/i18n/{ca,es,en}.json`, shared by Python and JavaScript. The first time, the panel takes the Windows language if it is one of the three, and English otherwise.

## Tech stack

| Technology | Used for | Why | Alternative ruled out |
|---|---|---|---|
| Python 3.12 | Sources, state, windows, settings | Readable, rich standard library, good HTTP and feed tooling | - |
| pywebview (WebView2) | The three windows | Lightweight, uses the WebView2 already in Windows, styled with CSS | Electron (heavy), Tkinter (dated look) |
| HTML, CSS and JavaScript, no framework | Pill, panel and Settings UI | Three small views need no build step or dependency tree | A front-end framework |
| Newsreader and IBM Plex Mono (bundled WOFF) | Text and figures | An editorial serif and a monospace for numbers, offline and identical on every PC | System fonts (Segoe UI) |
| pystray, keyboard, ctypes (Win32) | Tray icon, global hotkey, window placement | Native desktop behaviour without extra services | - |
| requests, feedparser, icalendar | HTTP, RSS and CAP alerts, calendars | Mature libraries for each format | - |
| uv with `uv.lock` | Environment and dependencies | Reproducible and fast; downloads Python itself | pip + requirements |
| ruff, mypy, pytest | Lint and format, types, tests | One fast tool per job | flake8 + black + isort |
| pre-commit and GitHub Actions | Local and CI checks | Same pinned versions locally and in CI | Separate hook versions |

## Key decisions

- **A failing source never breaks the panel**: it keeps its last good value and the footer reports it, because a dashboard that empties on a network blip is worse than one that is a few minutes old.
- **All network traffic goes through one function** (`comun.get`), so the whole test suite runs offline by replacing it in one place.
- **Personal settings live only in `config.json`** (and its backup), outside git and written by Settings; runtime data stays in `%APPDATA%`; in `--demo` the panel reads the invented `demo.json` (never the real cache) and Settings starts from the public `config.example.json` and saves nothing to disk, so screenshots never show real settings.
- **Sections, tabs, teams and texts come from `config.json`**, never hard-coded: the panel is configured, not edited.
- **CI runs on Windows**, not Linux, because the code and its tests use the Win32 API.

Product principles: [docs/principles.md](docs/principles.md). Known pitfalls with pywebview, Win32 and uv: [docs/trampas.md](docs/trampas.md) (in Spanish).

## Quality

- **Tests**: pytest with the network mocked, laid out like `src/` (sources, sections, catalog, settings, desktop, state, app, translations and UI file references).
- **Lint, format and types**: ruff and mypy, with type hints required on every function.
- **Privacy check**: `scripts/check_privacy.py` blocks key-shaped strings and a local list of personal terms in every commit, because the repository is public.
- **CI** on every pull request and push to `main` (Windows): privacy check, ruff (lint and format), mypy and pytest. pre-commit runs ruff, mypy and the privacy check before every commit.

## Getting started

**[Download the latest release](https://github.com/arni91/PanelDiario/releases/latest)** (`PanelDiario-X.Y.Z.zip`)

Requirements: Windows 10 or 11 and [uv](https://docs.astral.sh/uv/) (`winget install astral-sh.uv`). uv downloads Python. With Smart App Control on, install the signed official Python first (`winget install Python.Python.3.12`); `instalar.bat` uses it when it finds it.

1. [Download](https://github.com/arni91/PanelDiario/releases/latest) the latest release (`PanelDiario-X.Y.Z.zip`) and unzip it, or `git clone` the repository.
2. Run **`instalar.bat`**: it installs the dependencies, creates the shortcuts and opens the panel. If the folder is inside OneDrive (Desktop or Documents synced, for example), the Python environment goes to `%LOCALAPPDATA%\PanelDiario\venv` instead of `.venv`, because OneDrive cannot sync uv's `.lock` file.
3. Follow the guided Settings. Click the pill to open the panel, drag it to move it; ⚙ in the panel reopens Settings. Full `config.json` reference: [docs/configuracion.md](docs/configuracion.md) (in Spanish).

Updating from a `.zip`: close the panel (tray icon → exit), unzip the new release over the same folder (replace the files) and run `instalar.bat` again. Your `config.json` lives in that folder and the `.zip` doesn't include one, so your settings stay. uv is still needed.

Going back to 5.10.2: version 6.0 upgrades `config.json` the first time it starts and keeps the original as `config.json.v1.bak`. To return, close the panel (tray icon → exit), run `git checkout v5.10.2` in the folder (or download that release), copy `config.json.v1.bak` over `config.json` and run `instalar.bat` again. Changes made in 6.0 Settings are lost.

Development:

```bash
uv sync                                      # dependencies and dev tools
uv run python -m pre_commit install          # checks before every commit
uv run python -m panel_diario --demo         # UI with invented data, no internet
uv run python -m panel_diario --demo --asistente --idioma en   # guided Settings, in English
uv run python -m pytest                      # tests
uv run python -m ruff check && uv run python -m mypy
uv run python scripts/check_privacy.py       # privacy check
```

## Status

Closed and in maintenance: 6.3.0 is the last feature release. All sections above, Settings and the tray work daily on Windows 11. From here on, changes are limited to keeping data sources working when an upstream API or feed changes.

## License

[MIT](LICENSE). The bundled fonts, [Newsreader](https://github.com/productiontype/Newsreader) and [IBM Plex Mono](https://github.com/IBM/plex), are under the SIL Open Font License 1.1; their licence files sit next to them in `src/panel_diario/ui/common/fuentes/`.
