// Ventana de Ajustes. Pinta los grupos del esquema que manda Python:
// los campos simples aquí; los que necesitan lógica propia, en widgets/<nombre>.js. Trabaja sobre
// una copia de config.json (cfg) y al guardar la manda entera: Python valida y aplica.

// Widgets: cada widgets/<nombre>.js llama a Widgets.registrar(nombre, { pintar(el, ctx) })
const Widgets = {
  defs: {},
  registrar(nombre, def) { this.defs[nombre] = def; },
};

const Ajustes = (() => {
  let INI = null;          // lo que manda Python al abrir (ApiAjustes.inicio)
  let cfg = null;          // la config que se está editando
  let original = "";       // la de partida, para saber si hay cambios
  let modo = "ajustes";    // "ajustes" (menú lateral) o "guiat" (pasos)
  let grupo = "general";   // grupo que se ve en el modo ajustes
  let paso = 0;            // paso del modo guiado
  let alEntrar = null;     // config al entrar en el paso (para «Salta»)
  let errores = {};        // ruta -> {clave, vars}: los marca Python al guardar
  let memoria = {};        // estado de cada widget entre repintados (se olvida al recargar o saltar)

  const api = () => window.pywebview.api;
  const $ = (id) => document.getElementById(id);

  // --- La config que se edita ---
  function valor(ruta) {
    return ruta.split(".").reduce((d, k) => (d && typeof d === "object" ? d[k] : undefined), cfg);
  }
  function poner(ruta, v) {
    const partes = ruta.split(".");
    let d = cfg;
    for (const p of partes.slice(0, -1)) {
      if (!d[p] || typeof d[p] !== "object") d[p] = {};
      d = d[p];
    }
    d[partes[partes.length - 1]] = v;
    if (errores[ruta]) { delete errores[ruta]; marcarError(ruta); }
    estado("");
  }
  const hayCambios = () => JSON.stringify(cfg) !== original;
  // Vista previa de tema, acento y densidad en esta ventana, antes de guardar:
  // se aplica al elegirlos y, al abrir o descartar, vuelve a lo guardado
  const APARIENCIA = Object.keys(Apariencia.VALORES);
  const previsualizar = () => Apariencia.aplicar(document, Object.fromEntries(APARIENCIA.map(k => [k, cfg[k]])));
  const copia = (x) => JSON.parse(JSON.stringify(x));

  // Texto de un error {clave, vars} de Python
  const textoError = (e) => (e ? t(e.clave, e.vars || {}) : "");
  // Texto de una opción: su clave de ui/i18n o su nombre propio
  const textoOpcion = (o) => (o.clave ? t(o.clave) : o.texto);

  function estado(texto, tipo) {
    const el = $("estado");
    el.textContent = texto || (hayCambios() ? t("ajustes.estado.cambios") : "");
    el.className = "estado " + (tipo || "");
  }

  // Llama a Python desde un widget: enseña «Comprovant…» y el error en `msg`; devuelve los datos o null
  async function llamar(msg, metodo, ...args) {
    if (msg) { msg.textContent = t("ajustes.comprobando"); msg.className = "mensaje"; }
    const r = await api()[metodo](...args);
    if (!r.ok) {
      if (msg) { msg.textContent = textoError(r.error); msg.className = "mensaje error"; }
      return null;
    }
    if (msg) { msg.textContent = ""; msg.className = "mensaje"; }
    return r.datos;
  }

  // Lo que recibe cada widget
  const ctx = (campo) => ({
    campo, ini: INI, api, valor, poner, llamar, textoError, textoOpcion,
    memoria: (memoria[campo.ruta] = memoria[campo.ruta] || {}),
    repintar: () => pintarContenido(),
  });

  // --- Campos ---
  const etiqueta = (ruta) => t("ajustes.campo." + ruta);
  const ayuda = (ruta) => (t.existe("ajustes.ayuda." + ruta) ? `<div class="ayuda">${esc(t("ajustes.ayuda." + ruta))}</div>` : "");

  function htmlCampo(c) {
    const v = valor(c.ruta);
    const id = "c-" + c.ruta.replace(/\W/g, "_");
    let control = "";
    if (c.tipo === "bool") {
      return `<div class="campo" data-campo="${esc(c.ruta)}"><label class="opcion">
        <input type="checkbox" id="${id}" ${v ? "checked" : ""}><b>${esc(etiqueta(c.ruta))}</b></label>
        ${ayuda(c.ruta)}<div class="error"></div></div>`;
    }
    if (c.tipo === "entero") {
      control = `<input type="number" id="${id}" value="${esc(v ?? "")}" min="${c.min ?? ""}" max="${c.max ?? ""}" step="1">`;
    } else if (c.tipo === "texto") {
      control = `<input type="text" id="${id}" value="${esc(v ?? "")}">`;
    } else if (c.tipo === "opcion" && c.opciones.some(o => o.muestra)) {
      // Acento: una muestra de su color por opción (en el tema que se ve), no un desplegable
      control = `<div class="chips-acento" id="${id}" role="radiogroup">${c.opciones.map(o =>
        `<button type="button" class="chip-acento" role="radio" data-valor="${esc(o.valor)}" aria-checked="${o.valor === v}">
          <span class="muestra-acento" data-acento="${esc(o.muestra)}"></span>${esc(textoOpcion(o))}</button>`).join("")}</div>`;
    } else if (c.tipo === "opcion") {
      const ops = c.opciones.some(o => o.valor === v) ? c.opciones : [{ valor: v ?? "", texto: "-" }, ...c.opciones];
      control = `<select id="${id}">${ops.map(o =>
        `<option value="${esc(o.valor)}" ${o.valor === v ? "selected" : ""}>${esc(textoOpcion(o))}</option>`).join("")}</select>`;
    } else if (c.tipo === "lista" && c.opciones) {
      const elegidos = new Set(v || []);
      let grupoAnterior = null;
      control = `<div class="rejilla" id="${id}">${c.opciones.map(o => {
        const grupo = o.grupo_clave ? t(o.grupo_clave) : o.grupo;
        const g = grupo && grupo !== grupoAnterior ? `<div class="grupo" style="grid-column:1/-1">${esc(grupo)}</div>` : "";
        grupoAnterior = grupo;
        return g + `<label class="opcion"><input type="checkbox" value="${esc(o.valor)}" ${elegidos.has(o.valor) ? "checked" : ""}>
          <b>${esc(textoOpcion(o))}</b></label>`;
      }).join("")}</div>`;
    } else if (c.tipo === "lista") {
      control = `<textarea id="${id}" placeholder="${esc(t("ajustes.una_por_linea"))}">${esc((v || []).join("\n"))}</textarea>`;
    } else if (c.tipo.startsWith("widget:")) {
      control = `<div class="widget" id="${id}"></div>`;
    }
    return `<div class="campo" data-campo="${esc(c.ruta)}"><label class="titulo" for="${id}">${esc(etiqueta(c.ruta))}</label>
      ${control}${ayuda(c.ruta)}<div class="error"></div></div>`;
  }

  // Une cada control con su clave de cfg
  function conectar(c) {
    const el = document.getElementById("c-" + c.ruta.replace(/\W/g, "_"));
    if (!el) return;
    if (c.tipo === "bool") el.onchange = () => poner(c.ruta, el.checked);
    else if (c.tipo === "entero") el.oninput = () => poner(c.ruta, el.value === "" ? null : Number(el.value));
    else if (c.tipo === "texto") el.oninput = () => poner(c.ruta, el.value);
    else if (c.tipo === "opcion" && c.opciones.some(o => o.muestra)) {
      el.querySelectorAll(".chip-acento").forEach(b => b.onclick = () => {
        poner(c.ruta, b.dataset.valor);
        el.querySelectorAll(".chip-acento").forEach(x => x.setAttribute("aria-checked", String(x === b)));
        previsualizar();
      });
    } else if (c.tipo === "opcion") {
      el.onchange = async () => {
        poner(c.ruta, el.value);
        if (c.ruta === "idioma") await cambiarIdioma(el.value);
        if (APARIENCIA.includes(c.ruta)) previsualizar();
      };
    } else if (c.tipo === "lista" && c.opciones) {
      el.onchange = () => poner(c.ruta, [...el.querySelectorAll("input:checked")].map(x => x.value));
    } else if (c.tipo === "lista") {
      el.oninput = () => poner(c.ruta, el.value.split("\n").map(s => s.trim()).filter(Boolean));
    } else if (c.tipo.startsWith("widget:")) {
      const w = Widgets.defs[c.tipo.slice(7)];
      if (w) w.pintar(el, ctx(c));
    }
    marcarError(c.ruta);
  }

  function marcarError(ruta) {
    const caja = document.querySelector(`[data-campo="${CSS.escape(ruta)}"]`);
    if (!caja) return;
    caja.classList.toggle("con-error", !!errores[ruta]);
    caja.querySelector(".error").textContent = textoError(errores[ruta]);
  }

  // --- Grupos y pasos ---
  const grupoDef = (id) => INI.esquema.grupos.find(g => g.id === id);
  // En el modo guiado el idioma es un paso propio (el primero): sale solo y no en «General»
  function camposDe(id) {
    if (id === "idioma") return grupoDef("general").campos.filter(c => c.ruta === "idioma");
    const campos = grupoDef(id).campos;
    return modo === "guiat" && id === "general" ? campos.filter(c => c.ruta !== "idioma") : campos;
  }
  const grupoActual = () => (modo === "guiat" ? INI.esquema.pasos[paso] : grupo);
  // Grupos con algún error: el punto rojo del menú
  const grupoConError = (id) => camposDe(id).some(c => errores[c.ruta]);

  function pintarMenu() {
    $("menu").innerHTML = INI.esquema.grupos.map(g => `<button data-grupo="${g.id}" class="${g.id === grupo ? "on" : ""}">
      ${esc(t("ajustes.grupo." + g.id))}${grupoConError(g.id) ? `<span class="punto"></span>` : ""}</button>`).join("");
    $("menu").querySelectorAll("[data-grupo]").forEach(b => b.onclick = () => { grupo = b.dataset.grupo; pintar(); });
  }

  function pintarContenido() {
    const id = grupoActual();
    const intro = t.existe("ajustes.intro." + id) ? `<p class="intro">${esc(t("ajustes.intro." + id))}</p>` : "";
    const campos = camposDe(id);
    let html = `<h2>${esc(t("ajustes.grupo." + id))}</h2>${intro}`;
    if (id === "avanzado") {
      html += `<div class="campo"><button class="btn" id="btn-config">${esc(t("ajustes.avanzado.abrir"))}</button>
        <div class="nota">${esc(t("ajustes.avanzado.nota"))}</div></div>`;
    }
    // Campos de cada sección bajo su nombre, si el grupo junta varias (Casa, Mercados)
    let seccionAnterior = null;
    for (const c of campos) {
      const s = seccionDe(c.ruta);
      if (s && s !== seccionAnterior && seccionesDe(id).length > 1) html += `<h3 class="seccion">${esc(mayus(t("seccion." + s)))}</h3>`;
      seccionAnterior = s;
      html += htmlCampo(c);
    }
    $("contenido").innerHTML = html;
    campos.forEach(conectar);
    if ($("btn-config")) $("btn-config").onclick = () => api().abrir_config();
    $("contenido").scrollTop = 0;
  }
  // La sección de un campo: la primera parte de su ruta, si es de una sección de ese grupo
  const seccionesDe = (id) => INI.esquema.secciones.filter(s => s.grupo === id && camposSeccion(s.id).length);
  const camposSeccion = (sid) => (INI.esquema.campos_por_seccion || {})[sid] || [];
  const seccionDe = (ruta) => {
    const s = INI.esquema.secciones.find(x => camposSeccion(x.id).includes(ruta));
    return s ? s.id : null;
  };

  function pintar() {
    document.body.className = "modo-" + modo + (modo === "guiat" && paso === INI.esquema.pasos.length - 1 ? " ultimo" : "");
    $("titulo").textContent = t(modo === "guiat" ? "ajustes.titulo_guiado" : "ajustes.titulo");
    document.title = t("ajustes.titulo_ventana");
    if (modo === "guiat") {
      $("progreso").innerHTML = INI.esquema.pasos.map((_, i) => `<span class="${i <= paso ? "hecho" : ""}"></span>`).join("");
      $("btn-enrere").disabled = paso === 0;
    } else {
      pintarMenu();
    }
    I18n.aplicar(document);
    pintarContenido();
    estado("");
  }

  // --- Idioma: cambia la ventana al momento, antes de guardar (el panel, al guardar) ---
  async function cambiarIdioma(idioma) {
    const r = await api().textos(idioma);
    I18n.usar(r.idioma, r.textos);
    pintar();
  }

  // --- Guardar ---
  async function guardar() {
    $("btn-desar").disabled = true;
    estado(t("ajustes.guardando"));
    const r = await api().guardar(cfg);
    $("btn-desar").disabled = false;
    if (!r.ok) {
      errores = r.errores || {};
      const n = Object.keys(errores).length;
      if (n) {
        // Lleva al primer grupo (o paso) con errores
        const ids = modo === "guiat" ? INI.esquema.pasos : INI.esquema.grupos.map(g => g.id);
        const primero = ids.find(grupoConError);
        if (primero) { if (modo === "guiat") paso = ids.indexOf(primero); else grupo = primero; }
        pintar();
        estado(t("ajustes.estado.errores", { n }), "error");
      } else {
        estado(textoError(r.error), "error");
      }
      return false;
    }
    cfg = r.datos;
    original = JSON.stringify(cfg);
    errores = {};
    if (modo === "guiat") {
      modo = "ajustes";
      $("contenido").innerHTML = `<h2>✓ ${esc(t("ajustes.guiado.hecho"))}</h2><p class="intro">${esc(t("ajustes.guiado.hecho_detalle"))}</p>`;
      document.body.className = "modo-ajustes";
      $("titulo").textContent = t("ajustes.titulo");
      pintarMenu();
    }
    estado(t("ajustes.estado.guardado"), "ok");
    return true;
  }

  // --- Modo guiado: siguiente, atrás y «Salta» (deshace lo cambiado en ese paso) ---
  function irAPaso(n) {
    paso = Math.max(0, Math.min(INI.esquema.pasos.length - 1, n));
    alEntrar = copia(cfg);
    pintar();
  }
  function saltar() {
    const antes = cfg.idioma;
    cfg = copia(alEntrar);
    memoria = {};
    previsualizar();
    if (cfg.idioma !== antes) cambiarIdioma(cfg.idioma);
    irAPaso(paso + 1);
  }

  // --- Cerrar: con cambios sin guardar, pregunta ---
  function pedirCierre() {
    if (!INI || !hayCambios()) { api().cerrar(); return true; }
    $("dialogo").classList.remove("oculto");
    return true;
  }
  async function descartarYCerrar() {
    $("dialogo").classList.add("oculto");
    cfg = JSON.parse(original);
    errores = {};
    memoria = {};
    previsualizar();
    if (I18n.idioma !== INI.idioma) await cambiarIdioma(INI.idioma);
    api().cerrar();
  }

  // --- Abrir: desde la bandeja, el pie del panel o la primera vez ---
  async function cargar() {
    INI = await api().inicio();
    cfg = copia(INI.cfg);
    original = JSON.stringify(cfg);
    errores = {};
    memoria = {};
    previsualizar();
    modo = INI.modo;
    grupo = INI.grupo || "general";
    const r = await api().textos(INI.idioma);
    I18n.usar(r.idioma, r.textos);
    irAPaso(0);
  }
  async function abrir(nuevoModo, nuevoGrupo) {
    if (!INI || !hayCambios()) { await cargar(); return true; }
    // Con cambios sin guardar se conservan: solo se va al grupo pedido
    if (nuevoGrupo && modo === "ajustes") { grupo = nuevoGrupo; pintar(); }
    return true;
  }

  function arrancar() {
    $("btn-desar").onclick = guardar;
    $("btn-tancar").onclick = pedirCierre;
    $("btn-seguent").onclick = () => irAPaso(paso + 1);
    $("btn-enrere").onclick = () => irAPaso(paso - 1);
    $("btn-saltar").onclick = saltar;
    $("dlg-seguir").onclick = () => $("dialogo").classList.add("oculto");
    $("dlg-descartar").onclick = descartarYCerrar;
    $("dlg-desar").onclick = async () => { $("dialogo").classList.add("oculto"); if (await guardar()) api().cerrar(); };
    // Enlaces externos: en el navegador, no dentro de la ventana
    document.addEventListener("click", (ev) => {
      const a = ev.target.closest && ev.target.closest("[data-url]");
      if (a) api().abrir(a.dataset.url);
    });
    window.abrir = abrir;
    window.pedirCierre = pedirCierre;
    let iniciado = false;
    const iniciar = () => { if (!iniciado) { iniciado = true; cargar(); } };
    window.addEventListener("pywebviewready", iniciar);
    if (window.pywebview && window.pywebview.api && window.pywebview.api.inicio) iniciar();
  }

  return { arrancar, valor, poner };
})();

// Arranca cuando ya se han cargado todos los scripts (también los widgets, que van después)
document.addEventListener("DOMContentLoaded", () => Ajustes.arrancar());
