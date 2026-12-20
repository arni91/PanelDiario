let D = null;

// --- Puente con Python (o datos de demostración en un navegador normal) ---
// app.py abre el panel con «#app»: dentro de la aplicación se espera siempre al puente de verdad y
// el de navegador no se usa nunca. Antes, si pywebview tardaba más de 800 ms en llegar, el panel
// arrancaba con el de navegador y se quedaba con las claves y sin datos (6.2.1).
const EN_APP = location.hash === "#app";
function api() {
  if (EN_APP || (window.pywebview && window.pywebview.api)) return window.pywebview.api;
  return {
    obtener: async () => window.__DEMO__ || {},
    refrescar: async () => true,
    abrir: async (u) => { window.open(u, "_blank"); return true; },
    textos: async () => ({ idioma: "ca", textos: {} }),
    marcar_leido: async () => true,
    ocultar: async () => true,
  };
}


// --- Render ---
function pintarFecha() {
  const f = new Date().toLocaleDateString(I18n.locale(), { weekday: "long", day: "numeric", month: "long" });
  document.getElementById("fecha").textContent = f;
}

function pintarPie() {
  const pie = document.getElementById("pie");
  const caidas = (D && D.fuentes_caidas) || [];
  const err = (D && D.errores) || {};
  const partes = [];
  const falta = Object.keys((D && D.sin_configurar) || {});
  const nombres = (ids) => ids.map(id => (t.existe("seccion." + id) ? t("seccion." + id) : id)).join(", ");
  // Un error es la clave de un texto ("error.plazo") o el mensaje técnico de la fuente, tal cual
  const textoError = (v) => (t.existe(v) ? t(v) : v);
  // config.json escrito por una versión más nueva de la aplicación: no se toca
  if (D && D.config_futura) {
    partes.push(`<span class="aviso-f" title="${esc(t("pie.config_futura_detalle"))}">⚠ ${esc(t("pie.config_futura"))}</span>`);
  }
  if (falta.length) {
    const detalle = t("pie.por_configurar_detalle", { secciones: nombres(falta) });
    // Un clic lleva a Ajustes, al grupo de la primera sección pendiente
    partes.push(`<span data-ajustes="${esc(falta[0])}" title="${esc(detalle)}">⚙ ${esc(t("pie.por_configurar", { n: falta.length }))}</span>`);
  }
  if (caidas.length) {
    const lista = caidas.map(c => `${c.fuente} (${c.categoria}): ${c.error}`).join("\n");
    partes.push(`<span class="aviso-f" title="${esc(lista)}">⚠ ${esc(t("pie.fuentes_caidas", { n: caidas.length }))}</span>`);
  }
  const fallos = Object.keys(err);
  if (fallos.length) {
    const detalle = Object.entries(err).map(([k, v]) => `${k}: ${textoError(v)}`).join("\n");
    partes.push(`<span class="aviso-f" title="${esc(detalle)}">⚠ ${esc(t("pie.sin_actualizar", { secciones: nombres(fallos) }))}</span>`);
  }
  pie.innerHTML = (partes.length ? partes.join(" · ") : esc(t("pie.todo_en_orden")))
    + `<span class="version" style="margin-left:auto">${esc((D && D.version) || "?")}</span>`;
}

// --- Registro de pintores: cada ui/panel/sections/<id>.js llama a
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
  // Todas ocultas en Ajustes: un mensaje en vez de un panel vacío
  document.getElementById("todas-ocultas").classList.toggle("oculta", orden.length > 0);
  return orden;
}

// «fa X min» junto al título de la sección: cuánto hace de su último dato bueno
function marcarHace(id) {
  const titulo = document.querySelector(`#${CSS.escape(id)} h3`);
  const texto = haceISO(((D && D.actualizado_en) || {})[id]);
  if (!titulo || !texto) return;
  let el = titulo.querySelector(".hace");
  if (!el) { el = document.createElement("span"); el.className = "hace"; titulo.appendChild(el); }
  el.textContent = texto;
}

// Resumen de una línea en la cabecera plegada: lo calcula el pintor (resumen(datos)), si lo tiene.
function marcarResumen(id, datos) {
  const titulo = document.querySelector(`#${CSS.escape(id)} h3`);
  const def = Secciones.pintores[id];
  if (!titulo || !def || !def.resumen) return;
  let texto = "";
  try { texto = (datos && def.resumen(datos)) || ""; } catch (ex) { console.error(`Resum ${id}:`, ex); }
  let el = titulo.querySelector(".resumen");
  if (!texto) { if (el) el.remove(); return; }
  if (!el) {
    el = document.createElement("span");
    el.className = "resumen";
    titulo.insertBefore(el, titulo.querySelector(".hace"));   // antes de «fa X min»; sin él, al final
  }
  el.textContent = texto;
}

// La cabecera es un botón para teclado y lector de pantalla: Tab, Enter o Espacio, y dice si está abierta
function prepararCabecera(id) {
  const card = document.getElementById(id);
  const cab = card && card.firstElementChild;
  if (!cab || cab.matches("button, a")) return;
  cab.tabIndex = 0;
  cab.setAttribute("role", "button");
  cab.setAttribute("aria-expanded", String(!card.classList.contains("plegada")));
}

// Pinta una sección sin que un fallo suyo (p. ej. datos con un formato inesperado) deje sin pintar
// las demás: el error va a la consola y la sección se queda con un aviso.
function pintarSeguro(id, fn) {
  try {
    fn();
  } catch (ex) {
    console.error(`Secció ${id}:`, ex);
    const el = id in Secciones.pintores && document.getElementById(id);
    if (el) { el.style.display = ""; el.innerHTML = `<div class="dd-aviso">⚠ ${esc(t("panel.no_se_muestra"))}</div>`; }
  }
}

async function cargar() {
  D = await api().obtener();
  // Textos del idioma elegido: al arrancar y cuando cambia en Ajustes
  if (await I18n.cargar(api(), D && D.idioma)) I18n.aplicar(document);
  Apariencia.aplicar(document, D && D.apariencia);  // tema, acento y densidad
  const s = (D && D.secciones) || {};
  const err = (D && D.errores) || {};
  const orden = await prepararSecciones();
  pintarFecha();
  document.getElementById("actualizado").textContent = D && D.actualizado ? t("panel.actualizado", { hora: D.actualizado }) : "";
  document.getElementById("btn-ref").classList.toggle("girando", !!(D && D.actualizando));
  for (const { id } of orden) {
    const p = Secciones.pintores[id];
    if (p) pintarSeguro(id, () => p.pintar(document.getElementById(id), s[id], err[id]));
    marcarHace(id);
    marcarResumen(id, s[id]);
    prepararCabecera(id);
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
  document.querySelectorAll("main > section.card").forEach(c => { c.classList.add("plegada"); prepararCabecera(c.id); });
}

function alternarSeccion(objetivo) {
  const card = objetivo.closest("main > section.card");
  if (!card || !card.firstElementChild || !card.firstElementChild.contains(objetivo)) return false;
  if (objetivo.closest("button, a, [data-url]")) return false;   // los botones de la cabecera hacen lo suyo
  card.classList.toggle("plegada");
  prepararCabecera(card.id);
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
// Ajustes: el botón ⚙ del pie, el aviso «N per configurar» y el enlace de «todas ocultas»
document.getElementById("btn-ajustes").addEventListener("click", () => api().ajustes());
document.addEventListener("click", (ev) => {
  const a = ev.target.closest && ev.target.closest("[data-ajustes], [data-ajustes-grupo]");
  if (a) api().ajustes(a.dataset.ajustes || null, a.dataset.ajustesGrupo || null);
});
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape") { api().ocultar(); return; }
  if (ev.key !== "Enter" && ev.key !== " ") return;
  // Cabecera de sección enfocada: pliega o despliega. Titular o plan enfocado: se abre, como con el clic.
  const cab = ev.target.closest && ev.target.closest("[role=button][aria-expanded]");
  if (cab && cab === ev.target) { ev.preventDefault(); alternarSeccion(cab); return; }
  const link = ev.target.closest && ev.target.closest("[data-url][tabindex]");
  if (link && link === ev.target) { ev.preventDefault(); link.click(); }
});
// El panel se queda abierto al perder el foco: solo se cierra con la ✕, Escape, la píldora o el atajo.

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

window.alMostrar = () => { plegarTodas(); cargar(); };

let iniciado = false;
function iniciar() {
  if (iniciado) return;
  iniciado = true;
  plegarTodas();
  cargar();
  setInterval(() => { if (!document.hidden) cargar(); }, 60000);
}
// Dentro de la aplicación arranca cuando el puente con Python está listo (sus métodos pueden llegar
// después que window.pywebview); en un navegador normal, ya, con los datos de demostración
if (EN_APP) {
  window.addEventListener("pywebviewready", iniciar);
  if (window.pywebview && window.pywebview.api && window.pywebview.api.obtener) iniciar();
} else {
  iniciar();
}
