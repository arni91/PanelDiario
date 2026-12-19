"""Rutas del proyecto y lectura de config.json (la configuración personal, fuera de git).

Si config.json falta o está mal escrito, cargar_config() lanza ConfigError con un mensaje
claro en catalán (lo ve el usuario) y el panel no arranca. Si es de una versión de formato
anterior, lo migra (config_migrations.py) y lo reescribe, con una copia del original antes.
"""

from __future__ import annotations

import copy
import json
import logging
import os
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from panel_diario import config_migrations as migraciones
from panel_diario import i18n
from panel_diario.sources import comun

log = logging.getLogger("panel")

PAQUETE = Path(__file__).resolve().parent  # carpeta del paquete: ui/ y demo.json
# config.json vive en la raíz del proyecto (src/panel_diario -> src -> raíz), donde lo edita cada uno.
# Funciona porque uv instala el proyecto en modo editable: el código se ejecuta desde esta carpeta.
CONFIG = PAQUETE.parents[1] / "config.json"
# Plantilla pública: la base cuando aún no hay config.json (primera vez)
EJEMPLO = PAQUETE.parents[1] / "config.example.json"
# Datos que genera el panel al funcionar (caché, posición de la píldora, log)
DATOS_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PanelDiario"
DATOS_DIR.mkdir(parents=True, exist_ok=True)
CACHE = DATOS_DIR / "cache.json"
POSICION = DATOS_DIR / "posicion_widget.json"


class ConfigError(Exception):
    """config.json falta o no se puede leer: el panel no puede arrancar."""


# Valores por defecto de las claves generales; los de cada sección salen de su definición
# (registro de secciones). Una clave que falta en config.json toma el valor de aquí.
DEFAULTS_GENERALES: dict[str, Any] = {
    "ficha_escritorio": {"activa": True, "modo": "escritorio"},
    "actualizar_minutos": 30,
    "atajo_teclado": "ctrl+alt+n",
    # Apariencia: sin migración, el defecto si falta
    "tema": "auto",
    "acento": "salvia",
    "densidad": "comoda",
}

# Valores admitidos de la apariencia, el primero el de por defecto. Los mismos ids en
# ui/common/apariencia.js (VALORES) y en ui/common/tema.css (lo comprueba tests/ui/test_diseno.py).
APARIENCIA: dict[str, tuple[str, ...]] = {
    "tema": ("auto", "claro", "oscuro"),
    "acento": ("salvia", "azul", "bermellon", "prusia", "botella", "ocre", "ciruela"),
    "densidad": ("comoda", "compacta"),
}


def apariencia(cfg: dict) -> dict[str, str]:
    """Tema, acento y densidad para las páginas; un valor que no existe (config.json editado a
    mano) da el de por defecto (Ajustes lo marca como error de opción)."""
    return {k: v if (v := cfg.get(k)) in admitidos else admitidos[0] for k, admitidos in APARIENCIA.items()}


def defaults() -> dict[str, Any]:
    """Todos los valores por defecto: los generales y los de cada sección del registro (copia)."""
    from panel_diario.sections import registry  # aquí y no arriba: el registro importa las fuentes

    todos = copy.deepcopy(DEFAULTS_GENERALES)
    for s in registry.SECCIONES:
        todos.update(copy.deepcopy(dict(s.claves)))
    return todos


_FALTA = object()


def _buscar(d: Any, partes: list[str]) -> Any:
    for parte in partes:
        if not isinstance(d, dict) or parte not in d:
            return _FALTA
        d = d[parte]
    return d


def valor(cfg: dict, ruta: str) -> Any:
    """El valor de una clave ("ficha_escritorio.modo"), o su valor por defecto si falta (o None)."""
    partes = ruta.split(".")
    v = _buscar(cfg, partes)
    if v is _FALTA:
        v = _buscar(defaults(), partes)
    return None if v is _FALTA else v


def es_de_version_futura(cfg: dict) -> bool:
    """config.json escrito por una versión más nueva de la aplicación (no se modifica)."""
    try:
        return migraciones.version_de(cfg) > migraciones.VERSION_FORMATO
    except migraciones.VersionInvalida:
        return False


def cargar_config(ruta: Path = CONFIG, escribir_migracion: bool = True) -> dict:
    """Lee y valida config.json (o la plantilla). Lanza ConfigError con el motivo en el idioma de
    config.json o, si no se puede leer, en el de Windows.

    Si es de una versión de formato anterior, lo migra; con `escribir_migracion`, antes copia el
    original a config.json.v<N>.bak (sin pisar una copia anterior) y después escribe el migrado.
    """
    if not ruta.exists():
        raise ConfigError(i18n.t("config.no_existe", idioma=i18n.por_defecto()))
    texto = ruta.read_text(encoding="utf-8")
    try:
        cfg = json.loads(texto)
    except json.JSONDecodeError as ex:
        textos = {"linea": ex.lineno, "columna": ex.colno, "motivo": ex.msg}
        raise ConfigError(i18n.t("config.json_invalido", idioma=i18n.por_defecto(), **textos)) from ex
    if not isinstance(cfg, dict):
        raise ConfigError(i18n.t("config.no_es_objeto", idioma=i18n.por_defecto()))
    try:
        version = migraciones.version_de(cfg)
    except migraciones.VersionInvalida as ex:
        raise ConfigError(i18n.t("config.version_invalida", idioma=i18n.idioma_de(cfg), valor=ex)) from ex
    if version > migraciones.VERSION_FORMATO:
        log.warning(
            "config.json es de una versión de formato más nueva (%d > %d): no se modifica",
            version,
            migraciones.VERSION_FORMATO,
        )
        return cfg
    if version < migraciones.VERSION_FORMATO:
        cfg = migraciones.migrar(cfg)
        log.info("config.json migrado de la versión de formato %d a la %d", version, migraciones.VERSION_FORMATO)
        # La plantilla pública nunca se reescribe: se migra solo en memoria, la cargue quien la cargue
        if escribir_migracion and ruta.resolve() != EJEMPLO.resolve():
            copia = ruta.with_name(f"{ruta.name}.v{version}.bak")
            # Copia exacta (bytes, no texto: en Windows cambiaría los saltos de línea), para volver a
            # la versión anterior con solo copiarla encima. La primera es la buena: no se pisa.
            if not copia.exists():
                copia.write_bytes(ruta.read_bytes())
            guardar_config(cfg, ruta)
    return cfg


# Ficheros de datos que dejaron versiones anteriores y ya no usa nadie: el traductor de noticias
# (memoria de traducciones y pausa tras un bloqueo), que se quitó en 6.0.
OBSOLETOS = ("traduccions.json", "traductor_pausa.json")


def borrar_ficheros_obsoletos(datos_dir: Path = DATOS_DIR) -> None:
    """Borra los ficheros de OBSOLETOS. Si no existen o no se pueden borrar (OneDrive los tiene
    abiertos), sigue sin error: se vuelve a intentar en el arranque siguiente."""
    for nombre in OBSOLETOS:
        try:
            (datos_dir / nombre).unlink(missing_ok=True)
        except OSError as ex:
            log.info("No se puede borrar %s (se reintentará al arrancar): %s", nombre, ex)


def aplicar_zona_horaria(cfg: dict) -> None:
    """Fija la zona horaria de las fechas que se muestran (ubicacion.zona_horaria, p. ej. "Europe/Madrid").

    Sin valor se queda la de por defecto (comun.TZ). Un nombre que no existe es un error de
    config.json: mejor avisar al arrancar que mostrar horas equivocadas.
    """
    nombre = (cfg.get("ubicacion") or {}).get("zona_horaria")
    if not nombre:
        return
    try:
        comun.TZ = ZoneInfo(nombre)
    except (ZoneInfoNotFoundError, ValueError) as ex:
        raise ConfigError(i18n.t("config.zona_horaria", idioma=i18n.idioma_de(cfg), nombre=nombre)) from ex


def guardar_config(cfg: dict, ruta: Path = CONFIG) -> None:
    """Escribe config.json (lo usa Ajustes). Antes copia el anterior a config.json.bak."""
    if ruta.exists():
        ruta.with_name(ruta.name + ".bak").write_text(ruta.read_text(encoding="utf-8"), encoding="utf-8")
    ruta.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
