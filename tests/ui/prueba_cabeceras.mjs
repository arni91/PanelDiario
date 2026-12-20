// Ejecuta ui/panel/cabeceras.js con elementos de mentira y escribe en stdout (JSON) lo que ha pasado.
// Lo usa tests/ui/test_cabeceras.py. Argumento: ruta de cabeceras.js.
import fs from "node:fs";
import vm from "node:vm";

const observadores = [];
class Elemento {
  constructor(etiqueta = "div", clases = []) {
    this.etiqueta = etiqueta; this.clases = new Set(clases); this.hijos = []; this.atributos = {};
    this.textContent = ""; this.className = clases.join(" "); this.padre = null; this.tabIndex = -1; this.id = "";
    this.dataset = {}; this.clics = 0; this.escrituras = 0;
  }
  add(h) { h.padre = this; this.hijos.push(h); return h; }
  get firstElementChild() { return this.hijos[0] || null; }
  get classList() { const c = this.clases; return { contains: (x) => c.has(x) }; }
  setAttribute(k, v) { this.atributos[k] = v; }
  matches(sel) { return sel.split(",").some(s => s.trim() === this.etiqueta); }
  querySelector(sel) { return this.hijos.find(h => h.className === sel.slice(1) || h.etiqueta === sel) || this.hijos.map(h => h.querySelector(sel)).find(Boolean) || null; }
  insertBefore(nuevo, ref) { nuevo.padre = this; const i = ref ? this.hijos.indexOf(ref) : -1; if (i < 0) this.hijos.push(nuevo); else this.hijos.splice(i, 0, nuevo); return nuevo; }
  remove() { this.padre.hijos = this.padre.hijos.filter(h => h !== this); }
  click() { this.clics++; }
  closest(sel) { return this.casa(sel) ? this : null; }
  casa(sel) {
    if (sel === "[role=button][aria-expanded]") return this.atributos.role === "button" && "aria-expanded" in this.atributos;
    if (sel === "[data-url][tabindex]") return "url" in this.dataset && this.tabIndex >= 0;
    return false;
  }
}
Object.defineProperty(Elemento.prototype, "textContent", {
  get() { return this._t || ""; }, set(v) { this._t = v; this.escrituras++; },
});

const ctx = vm.createContext({
  console, window: {}, document: { createElement: (e) => new Elemento(e) },
  MutationObserver: class { constructor(fn) { this.fn = fn; observadores.push(this); } observe() {} },
});
vm.runInContext(fs.readFileSync(process.argv[2], "utf8"), ctx);
const C = ctx.window.Cabeceras;
const r = {};

// preparar: el estado abierto/cerrado sigue a la clase «plegada»
const card = new Elemento("section", ["plegada"]); const cab = card.add(new Elemento("h3"));
C.preparar(card);
r.plegada = { role: cab.atributos.role, expandida: cab.atributos["aria-expanded"], tab: cab.tabIndex };
card.clases.delete("plegada"); C.preparar(card);
r.abierta = cab.atributos["aria-expanded"];
const conBoton = new Elemento("section"); conBoton.add(new Elemento("button")); C.preparar(conBoton);
r.boton_intacto = conBoton.firstElementChild.atributos.role === undefined;

// tecla
const evento = (key, target) => ({ key, target, prevenido: false, preventDefault() { this.prevenido = true; } });
cab.atributos = { role: "button", "aria-expanded": "false" }; cab.tabIndex = 0;
cab.closest = (s) => (cab.casa(s) ? cab : null);
let alternado = null;
const e1 = evento("Enter", cab); r.enter = { hecho: C.tecla(e1, (x) => { alternado = x; }), prevenido: e1.prevenido, alterna: alternado === cab };
const e2 = evento(" ", cab); r.espacio = C.tecla(e2, () => {});
const e3 = evento("a", cab); r.otra_tecla = C.tecla(e3, () => { throw new Error("no debía llamarse"); });
const hijo = new Elemento("span"); hijo.closest = () => cab;   // un elemento dentro de la cabecera: no es la cabecera
r.dentro = C.tecla(evento("Enter", hijo), () => { throw new Error("no debía llamarse"); });
const titular = new Elemento("div"); titular.dataset.url = "https://example.com"; titular.tabIndex = 0;
titular.closest = (s) => (titular.casa(s) ? titular : null);
const e4 = evento("Enter", titular); r.titular = { hecho: C.tecla(e4, () => {}), clics: titular.clics, prevenido: e4.prevenido };

// resumen: se inserta antes de «fa X min», se actualiza solo si cambia, se quita sin texto
const s2 = new Elemento("section"); const h3 = s2.add(new Elemento("h3")); const hace = h3.add(new Elemento("span", ["hace"]));
let texto = "18°";
const def = { resumen: () => texto };
C.resumen(s2, def, { x: 1 });
const el = h3.querySelector(".resumen");
r.resumen = { texto: el.textContent, antes_de_hace: h3.hijos.indexOf(el) < h3.hijos.indexOf(hace) };
const escrituras = el.escrituras; C.resumen(s2, def, { x: 1 }); r.sin_reescribir = el.escrituras === escrituras;
texto = "19°"; C.resumen(s2, def, { x: 1 }); r.actualizado = h3.querySelector(".resumen").textContent;
texto = ""; C.resumen(s2, def, { x: 1 }); r.quitado = h3.querySelector(".resumen") === null;
texto = "20°"; C.resumen(s2, def, null); r.sin_datos = h3.querySelector(".resumen") === null;
C.resumen(s2, { resumen: () => { throw new Error("falla"); } }, { x: 1 }); r.error_contenido = true;

// vigilar: una sola vez por tarjeta, y al cambiar sus hijos se vuelve a aplicar
const s3 = new Elemento("section"); let veces = 0;
C.vigilar(s3, () => veces++); C.vigilar(s3, () => veces++);
r.observadores = observadores.length;
observadores[0].fn(); r.reaplicado = veces;

process.stdout.write(JSON.stringify(r));
