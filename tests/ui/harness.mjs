// Ejecuta un pintor de sección de ui/panel/sections/ fuera del navegador, para los tests de Python.
// Entrada (stdin, JSON): { ficheros: [rutas a cargar en orden], id, datos, error, D }.
// Salida (stdout, JSON): { html, display } del elemento pintado.
import fs from "node:fs";
import vm from "node:vm";

const e = JSON.parse(fs.readFileSync(0, "utf8"));
// document mínimo: algunos pintores escuchan clics en sus botones al cargar
const ctx = vm.createContext({ console, document: { addEventListener() {} } });
vm.runInContext(
  `var D = ${JSON.stringify(e.D || {})};
   var Secciones = { pintores: {}, registrar(id, def) { this.pintores[id] = def; } };`,
  ctx,
);
for (const f of e.ficheros) vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
ctx.__el = { innerHTML: "", style: {}, dataset: {} };
ctx.__args = [e.datos, e.error];
vm.runInContext(`Secciones.pintores[${JSON.stringify(e.id)}].pintar(__el, ...__args)`, ctx);
process.stdout.write(JSON.stringify({ html: ctx.__el.innerHTML, display: ctx.__el.style.display ?? "" }));
