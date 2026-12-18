"""Panel Diario: widget de escritorio para Windows (tiempo, agenda, deportes, bolsa y noticias).

El arranque está en app.py; los datos de cada fuente, en sources/ (un módulo por fuente).
"""

# Versión vX.Y.Z visible abajo del panel. Sale de git (scripts/version.py, guias/versiones.md) y la
# escribe scripts/escribir_version.py en _version.py al instalar o empaquetar, no al arrancar.
try:
    from panel_diario._version import VERSION
except ImportError:  # carpeta sin generar (clon recién hecho, tests)
    VERSION = "v0.0.0-dev"
