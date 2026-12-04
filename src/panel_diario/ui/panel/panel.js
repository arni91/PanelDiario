let D = null;
let mostradoEn = 0;

// --- Puente con Python (o datos de demostración en un navegador normal) ---
function api() {
  if (window.pywebview && window.pywebview.api) return window.pywebview.api;
  return {
    obtener: async () => window.__DEMO__ || {},
    refrescar: async () => true,
    abrir: async (u) => { window.open(u, "_blank"); return true; },
    marcar_leido: async () => true,
    ocultar: async () => true,
  };
}


// --- Render ---
function pintarFecha() {
  const f = new Date().toLocaleDateString("ca-ES", { weekday: "long", day: "numeric", month: "long" });
  document.getElementById("fecha").textContent = f;
}

function pintarPie() {
  const pie = document.getElementById("pie");
  const caidas = (D && D.fuentes_caidas) || [];
  const err = (D && D.errores) || {};
  const partes = [];
  const falta = Object.keys((D && D.sin_configurar) || {});
  // config.json escrit per una versió més nova de l'aplicació: no es toca (spec 002, RF-8)
  if (D && D.config_futura) partes.push(`<span class="aviso-f" title="config.json és d'una versió més nova del Panel Diario: no es modifica i es fa servir el que s'entén.">⚠ configuració d'una versió més nova</span>`);
  if (falta.length) partes.push(`<span title="Sense configurar: ${esc(falta.join(", "))}.\nOmple-ho a config.json (instruccions al README).">⚙ ${falta.length} ${falta.length === 1 ? "secció" : "seccions"} per configurar</span>`);
  if (caidas.length) {
    const lista = caidas.map(c => `${c.fuente} (${c.categoria}): ${c.error}`).join("\n");
    partes.push(`<span class="aviso-f" title="${esc(lista)}">⚠ ${caidas.length} ${caidas.length === 1 ? "font no respon" : "fonts no responen"}</span>`);
  }
  const nombres = { tiempo: "temps", avisos: "avisos", esports: "esports", borsa: "borsa", drawdown: "el teu ETF", noticias: "notícies", agenda: "agenda", aire: "aire i pol·len", llum: "llum", carburants: "carburants", plans: "plans" };
  const fallos = Object.keys(err).map(k => nombres[k] || k);
  if (fallos.length) partes.push(`<span class="aviso-f" title="${esc(Object.entries(err).map(([k, v]) => k + ": " + v).join("\n"))}">⚠ sense actualitzar: ${esc(fallos.join(", "))}</span>`);
  pie.innerHTML = (partes.length ? partes.join(" · ") : "Tot en ordre")
    + `<span style="margin-left:auto">v${esc((D && D.version) || "?")}</span>`;
}

// --- Registro de pintores (spec 002): cada ui/panel/sections/<id>.js llama a
// Secciones.registrar(id, { pintar(el, datos, error) }). El panel los carga según la lista de
// secciones que le da Python, así que una sección nueva no toca este fichero ni index.html.
const Secciones = {
  pintores: {},
  registrar(id, def) { this.pintores[id] = def; },
};
window.Secciones = Secciones;

const pintoresCargados = {};
function cargarPintor(id) {
  if (!pintoresCargados[id]) {
    pintoresCargados[id] = new Promise((listo) => {
      const s = document.createElement("script");
      s.src = `sections/${encodeURIComponent(id)}.js`;
      s.onload = listo;
      s.onerror = () => { console.error(`No s'ha pogut carregar el pintor de ${id}`); listo(); };
      document.head.appendChild(s);
    });
  }
  return pintoresCargados[id];
}

// Crea las <section> que falten, las pone en el orden de config.json y marca las ocultas.
// Sin lista (navegador sin Python) se queda el orden del HTML.
let ordenAplicado = "";
async function prepararSecciones() {
  const orden = (D && D.secciones_orden) || null;
  if (!orden) return [];
  await Promise.all(orden.filter(x => x.pintor).map(x => cargarPintor(x.id)));
  const clave = orden.map(x => x.id).join(",");
  const main = document.querySelector("main");
  if (clave !== ordenAplicado) {
    for (const { id } of orden) {
      let el = document.getElementById(id);
      if (!el) {
        el = document.createElement("section");
        el.className = "card plegada";
        el.id = id;
      }
      main.appendChild(el);   // appendChild mueve la que ya existe: queda en orden
    }
    ordenAplicado = clave;
  }
  const sinConfig = (D && D.sin_configurar) || {};
  const visibles = new Set(orden.map(x => x.id).filter(id => !(id in sinConfig)));
  main.querySelectorAll(":scope > section.card").forEach(el => el.classList.toggle("oculta", !visibles.has(el.id)));
  return orden;
}

// Pinta una sección sin que un fallo suyo (p. ej. datos con un formato inesperado) deje sin pintar
// las demás: el error va a la consola y la sección se queda con un aviso.
function pintarSeguro(id, fn) {
  try {
    fn();
  } catch (ex) {
    console.error(`Secció ${id}:`, ex);
    const el = id in Secciones.pintores && document.getElementById(id);
    if (el) { el.style.display = ""; el.innerHTML = `<div class="dd-aviso">⚠ No s'ha pogut mostrar aquesta secció</div>`; }
  }
}

async function cargar() {
  D = await api().obtener();
  const s = (D && D.secciones) || {};
  const err = (D && D.errores) || {};
  const orden = await prepararSecciones();
  pintarFecha();
  document.getElementById("actualizado").textContent = D && D.actualizado ? "Act. " + D.actualizado : "";
  document.getElementById("btn-ref").classList.toggle("girando", !!(D && D.actualizando));
  for (const { id } of orden) {
    const p = Secciones.pintores[id];
    if (p) pintarSeguro(id, () => p.pintar(document.getElementById(id), s[id], err[id]));
  }
  pintarSeguro("pie", pintarPie);
  clearTimeout(temporizador);
  if (D && D.actualizando) temporizador = setTimeout(cargar, 2500);
}
let temporizador = null;

// --- Secciones plegables: al abrir el panel están todas plegadas y se despliegan con un clic en su
// cabecera (el primer elemento de la tarjeta). Lo abierto se marca en la <section>, que no se
// repinta, así que sobrevive a las actualizaciones; al volver a abrir el panel, todo plegado otra vez.
function plegarTodas() {
  document.querySelectorAll("main > section.card").forEach(c => c.classList.add("plegada"));
}

function alternarSeccion(objetivo) {
  const card = objetivo.closest("main > section.card");
  if (!card || !card.firstElementChild || !card.firstElementChild.contains(objetivo)) return false;
  if (objetivo.closest("button, a, [data-url]")) return false;   // los botones de la cabecera hacen lo suyo
  card.classList.toggle("plegada");
  return true;
}

// --- Eventos ---
document.addEventListener("click", async (ev) => {
  if (alternarSeccion(ev.target)) return;
  if (ev.target.closest("[data-tab], [data-periodo]")) return;   // pestañas de noticias: su pintor
  const link = ev.target.closest("[data-url]");
  if (link && link.dataset.url) {
    await api().abrir(link.dataset.url);
    link.classList.add("leida");
    if (D) { D.leidos = D.leidos || []; D.leidos.push(link.dataset.url); }
  }
});
document.getElementById("btn-ref").addEventListener("click", async () => {
  document.getElementById("btn-ref").classList.add("girando");
  await api().refrescar();
  setTimeout(cargar, 1500);
});
document.getElementById("btn-cerrar").addEventListener("click", () => api().ocultar());
document.addEventListener("keydown", (e) => { if (e.key === "Escape") api().ocultar(); });
// Se oculta al hacer clic fuera (Python ignora la pérdida de foco justo después de abrirlo)
window.addEventListener("blur", () => {
  if (arrastrando) return;
  const a = api();
  if (a.ocultar_por_foco) a.ocultar_por_foco(); else if (Date.now() - mostradoEn > 600) a.ocultar();
});

// --- Arrastre propio: mantiene el punto agarrado bajo el cursor (se autocorrige con cualquier escalado) ---
let arrastrando = false;
function hacerArrastrable(el) {
  let agarre = null, ocupado = false, ultimo = null;
  el.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    agarre = { x: e.clientX, y: e.clientY }; arrastrando = true;
    el.setPointerCapture(e.pointerId); e.preventDefault();
  });
  el.addEventListener("pointermove", (e) => { if (agarre) { ultimo = e; empujar(); } });
  const fin = () => { agarre = null; ultimo = null; arrastrando = false; };
  el.addEventListener("pointerup", fin);
  el.addEventListener("pointercancel", fin);
  async function empujar() {
    if (ocupado || !agarre || !ultimo) return;
    const dx = Math.round(ultimo.clientX - agarre.x), dy = Math.round(ultimo.clientY - agarre.y);
    ultimo = null;
    if (!dx && !dy) return;
    const a = api();
    if (!a.mover_rel) return;
    ocupado = true;
    try { await a.mover_rel(dx, dy); } catch (_) {}
    ocupado = false;
  }
}
document.querySelectorAll(".arrastre").forEach(hacerArrastrable);

window.alMostrar = () => { mostradoEn = Date.now(); plegarTodas(); cargar(); };

let iniciado = false;
function iniciar() {
  if (iniciado) return;
  iniciado = true;
  mostradoEn = Date.now();
  plegarTodas();
  cargar();
  setInterval(() => { if (document.hasFocus()) cargar(); }, 60000);
}
// Arranca cuando el puente con Python está listo (sus métodos pueden llegar después que window.pywebview)
window.addEventListener("pywebviewready", iniciar);
if (window.pywebview && window.pywebview.api && window.pywebview.api.obtener) iniciar();
// En un navegador normal (sin Python) arranca con los datos de demostración
setTimeout(() => { if (!window.pywebview) iniciar(); }, 800);
