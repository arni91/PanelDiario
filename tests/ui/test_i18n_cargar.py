"""I18n.cargar (ui/common/i18n.js) con un arranque lento del puente con Python (6.2.1).

En 6.2.0, si window.pywebview tardaba más de 800 ms, el panel arrancaba con el puente de navegador,
que da textos vacíos; eso dejaba fijado el idioma y ya no se pedían nunca los textos reales: el panel
real enseñaba las claves ("tiempo.titulo") y no tenía datos hasta reiniciarlo. Ahora app.py abre el
panel con «#app» y, dentro de la aplicación, panel.js espera siempre a pywebviewready.
"""

from __future__ import annotations

import json
import re
import subprocess

from tests.ui.pintores import NODE, RAIZ, UI, requiere_node

SCRIPT = """
const fs = require("node:fs"), vm = require("node:vm");
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
vm.runInContext(`(async () => {
  const vacio = { textos: async () => ({ idioma: "ca", textos: {} }) };
  const real = { textos: async () => ({ idioma: "ca", textos: { "tiempo.titulo": "Temps" } }) };
  await I18n.cargar(vacio, "ca");
  const recarga = await I18n.cargar(real, "ca");
  return JSON.stringify({ recarga, texto: t("tiempo.titulo") });
})()`, ctx).then(r => process.stdout.write(r));
"""


@requiere_node
def test_textos_vacios_no_impiden_cargar_los_reales() -> None:
    assert NODE
    salida = subprocess.run(
        [NODE, "-e", SCRIPT, str(UI / "common" / "i18n.js")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    r = json.loads(salida)
    assert r == {"recarga": True, "texto": "Temps"}


def test_dentro_de_la_app_se_espera_siempre_al_puente() -> None:
    app = (RAIZ / "src" / "panel_diario" / "app.py").read_text(encoding="utf-8")
    panel = (UI / "panel" / "panel.js").read_text(encoding="utf-8")
    assert '"index.html") + "#app"' in app
    assert 'const EN_APP = location.hash === "#app";' in panel
    # Ningún temporizador decide si hay puente con Python: solo el indicador #app
    assert not re.search(r"setTimeout\([^)]*pywebview", panel)
