"""Ajustes de las caídas: el widget de orden no ofrece las caídas y el de
valores seguidos avisa del que se ha quedado sin lista (ui/settings/widgets/)."""

import json
import re
from pathlib import Path
from typing import Any

from panel_diario.settings import esquema
from tests.ui.pintores import UI, evaluar, requiere_node, texto

pytestmark = requiere_node

# DOM y Widgets mínimos: el widget pinta en `el.innerHTML`; ctx lee y escribe en `__cfg`
STUB = """
var document = { addEventListener() {}, removeEventListener() {} };
var Widgets = { def: {}, registrar(n, d) { this.def[n] = d; } };
var Niveles = { editor() {} };
var __el = { innerHTML: "", isConnected: true, querySelectorAll() { return []; } };
"""


def _pintar(tmp_path: Path, widget: str, ruta: str, cfg: dict[str, Any]) -> str:
    """El HTML que deja el widget con esa config (la preparación, en ficheros: la línea de órdenes
    de Windows no admite los textos enteros)."""
    stub = tmp_path / "stub.js"
    stub.write_text(STUB, encoding="utf-8")
    textos = json.loads((UI / "i18n" / "ca.json").read_text(encoding="utf-8"))
    ini = {"esquema": esquema.esquema(), "mercados": {}}
    llamada = tmp_path / "llamada.js"
    llamada.write_text(
        f"""
      I18n.usar("ca", {json.dumps(textos)});
      var __cfg = {json.dumps(cfg)};
      var __valor = (r) => r.split(".").reduce((d, k) => (d || {{}})[k], __cfg);
      Widgets.def[{json.dumps(widget)}].pintar(__el, {{
        campo: {{ ruta: {json.dumps(ruta)} }}, ini: {json.dumps(ini)}, memoria: {{}},
        valor: __valor, poner() {{}} }});""",
        encoding="utf-8",
    )
    ficheros = [stub, UI / "common" / "util.js", UI / "common" / "i18n.js"]
    ficheros += [UI / "settings" / "widgets" / f"{widget}.js", llamada]
    return str(evaluar(ficheros, "__el.innerHTML"))


def test_el_orden_no_ofrece_las_caidas(tmp_path: Path) -> None:
    html = _pintar(tmp_path, "orden", "secciones", {"secciones": {"orden": ["drawdown", "etf"], "ocultas": []}})
    ids = re.findall(r'data-ver="([^"]+)"', html)
    assert "drawdown" not in ids and ids[0] == "etf" and "noticias" in ids


def test_un_seguido_sin_lista_se_avisa(tmp_path: Path) -> None:
    cfg = {
        "etf": {"valores": [{"simbolo": "A.DE"}]},
        "drawdown": {"seguidos": [{"simbolo": "A.DE"}, {"simbolo": "PERDIDO.DE"}]},
    }
    t = texto(_pintar(tmp_path, "seguidos", "drawdown.seguidos", cfg))
    assert "PERDIDO.DE" in t and t.count("A.DE") >= 1
    assert "PERDIDO.DE" not in texto(
        _pintar(tmp_path, "seguidos", "drawdown.seguidos", {**cfg, "drawdown": {"seguidos": [{"simbolo": "A.DE"}]}})
    )
