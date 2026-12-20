// Ejecuta un pintor de sección de ui/panel/sections/ fuera del navegador, para los tests de Python.
// Entrada (stdin, JSON): { ficheros: [rutas a cargar en orden], id, datos, error, D, idioma, textos, clics }.
// "clics": [{ atributo: "data-tab", valor: "x" }, ...], clics en elementos con ese data-* tras pintar
// (los oye el elemento pintado o document, como en el panel).
// Salida (stdout, JSON): { html, display } del elemento pintado, y su resumen de cabecera si lo tiene.
import fs from "node:fs";
import vm from "node:vm";

const e = JSON.parse(fs.readFileSync(0, "utf8"));
// document mínimo: algunos pintores escuchan clics en sus botones al cargar
const oyentes = [];
const documento = { addEventListener(tipo, fn) { if (tipo === "click") oyentes.push(fn); } };
const ctx = vm.createContext({ console, document: documento });
vm.runInContext(
  `var D = ${JSON.stringify(e.D || {})};
   var Secciones = { pintores: {}, registrar(id, def) { this.pintores[id] = def; } };`,
  ctx,
);
for (const f of e.ficheros) vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
ctx.__i18n = [e.idioma || "ca", e.textos || {}];
vm.runInContext("I18n.usar(...__i18n)", ctx);
ctx.__el = {
  innerHTML: "", style: {}, dataset: {},
  addEventListener(tipo, fn) { if (tipo === "click") oyentes.push(fn); },
  querySelector() { return { scrollIntoView() {} }; },
};
ctx.__args = [e.datos, e.error];
vm.runInContext(`Secciones.pintores[${JSON.stringify(e.id)}].pintar(__el, ...__args)`, ctx);
for (const { atributo, valor } of e.clics || []) {
  // El elemento pulsado: closest() solo encuentra el selector de su propio atributo
  const clave = atributo.replace(/^data-/, "").replace(/-(\w)/g, (_, c) => c.toUpperCase());
  const objetivo = { dataset: { [clave]: valor } };
  const target = { closest: (sel) => (sel.includes(`[${atributo}]`) ? objetivo : null) };
  for (const fn of oyentes) fn({ target });
}
// Resumen de la cabecera plegada: solo si el pintor lo tiene y hay datos (como hace el panel)
const salida = { html: ctx.__el.innerHTML, display: ctx.__el.style.display ?? "" };
if (vm.runInContext(`!!Secciones.pintores[${JSON.stringify(e.id)}].resumen`, ctx) && e.datos) {
  salida.resumen = vm.runInContext(`Secciones.pintores[${JSON.stringify(e.id)}].resumen(__args[0])`, ctx);
}
process.stdout.write(JSON.stringify(salida));
