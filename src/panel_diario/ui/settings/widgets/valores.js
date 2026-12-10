// Valores de una lista de mercado: los elegidos (orden, quitar, nombre
// propio y símbolo de TradingView), el catálogo en chips por grupo y la búsqueda en Yahoo (botón o
// Intro). Escribe <lista>.valores; avisa a widgets/seguidos.js de cada cambio.
Widgets.registrar("valores", {
  pintar(el, ctx) {
    const ruta = ctx.campo.ruta;
    const lista = ruta.split(".")[0];
    const catalogo = (ctx.ini.mercados || {})[lista] || [];
    const m = ctx.memoria;
    m.nombres = m.nombres || {};      // nombres de la búsqueda (no se guardan: no son propios)
    m.resultados = m.resultados || null;
    let valores = (ctx.valor(ruta) || []).map(v => ({ ...v }));

    const delCatalogo = (s) => catalogo.find(c => c.simbolo === s);
    const nombreCatalogo = (c) => (c.clave ? t(c.clave) : c.nombre);
    const nombre = (v) => {
      const c = delCatalogo(v.simbolo);
      return v.nombre || (c ? nombreCatalogo(c) : m.nombres[v.simbolo]) || v.simbolo;
    };
    const tradingview = (v) => v.tradingview || (delCatalogo(v.simbolo) || {}).tradingview || "";

    function guardar() {
      ctx.poner(ruta, valores.map(v => ({ ...v })));
      document.dispatchEvent(new CustomEvent("mercados:valores"));
    }
    function anadir(v) {
      if (!valores.some(x => x.simbolo === v.simbolo)) valores.push(v);
      guardar(); pintar();
    }
    function quitar(simbolo) {
      valores = valores.filter(x => x.simbolo !== simbolo);
      guardar(); pintar();
    }

    function htmlFila(v, i) {
      const tv = tradingview(v);
      const sinDatos = (m.sinDatos || []).includes(v.simbolo);
      const editando = m.editando === v.simbolo;
      return `<div class="valor-fila${sinDatos ? " caido" : ""}">
        <span class="nom"><b>${esc(nombre(v))}</b> <small>${esc(v.simbolo)}${tv ? "" : " · " + esc(t("ajustes.valores.sin_tradingview"))}</small>
          ${sinDatos ? `<small class="aviso">${esc(t("ajustes.valores.sin_datos"))}</small>` : ""}</span>
        <button class="btn mini" data-subir="${i}" ${i === 0 ? "disabled" : ""} title="${esc(t("ajustes.valores.subir"))}">↑</button>
        <button class="btn mini" data-bajar="${i}" ${i === valores.length - 1 ? "disabled" : ""} title="${esc(t("ajustes.valores.bajar"))}">↓</button>
        <button class="btn mini${editando ? " on" : ""}" data-editar="${esc(v.simbolo)}" title="${esc(t("ajustes.valores.editar"))}"><span class="marca-editar" aria-hidden="true"></span></button>
        <button class="btn mini" data-quitar="${esc(v.simbolo)}">${esc(t("ajustes.boton.quitar"))}</button>
      </div>${editando ? `<div class="valor-edicion">
        <label>${esc(t("ajustes.valores.nombre_propio"))}<input type="text" data-nombre value="${esc(v.nombre || "")}" placeholder="${esc(nombre({ simbolo: v.simbolo }))}"></label>
        <label>${esc(t("ajustes.valores.tradingview"))}<input type="text" data-tv value="${esc(v.tradingview || "")}" placeholder="${esc(tradingview({ simbolo: v.simbolo }) || "BME:SAN")}"></label>
      </div>` : ""}`;
    }

    function htmlCatalogo() {
      let grupoAnterior = null, html = "";
      for (const c of catalogo) {
        if (c.grupo_clave !== grupoAnterior) {
          html += `${grupoAnterior ? "</div>" : ""}<div class="nota">${esc(t(c.grupo_clave))}</div><div class="chips">`;
          grupoAnterior = c.grupo_clave;
        }
        const on = valores.some(v => v.simbolo === c.simbolo);
        html += `<button class="chip${on ? " on" : ""}" data-chip="${esc(c.simbolo)}" title="${esc(c.simbolo)}">${esc(nombreCatalogo(c))}</button>`;
      }
      return html + (grupoAnterior ? "</div>" : "");
    }

    function htmlResultados() {
      if (!m.resultados) return "";
      if (!m.resultados.length) return `<div class="nota">${esc(t("ajustes.valores.sin_resultados"))}</div>`;
      return `<div class="opciones">${m.resultados.map((r, i) => {
        const ya = valores.some(v => v.simbolo === r.simbolo);
        return `<div class="opcion"><span><b>${esc(r.nombre)}</b> <small>${esc(r.simbolo)}${r.bolsa ? " · " + esc(r.bolsa) : ""}</small></span>
          <span class="espacio"></span><button class="btn mini" data-resultado="${i}" ${ya ? "disabled" : ""}>${esc(t("ajustes.boton.anadir"))}</button></div>`;
      }).join("")}</div>`;
    }

    function pintar() {
      el.innerHTML = `
        <div class="valores-lista">${valores.length ? valores.map(htmlFila).join("") : `<div class="nota">${esc(t("ajustes.valores.vacia"))}</div>`}</div>
        <details class="catalogo"${m.catalogoAbierto ? " open" : ""}><summary>${esc(t("ajustes.valores.catalogo"))}</summary>${htmlCatalogo()}</details>
        <div class="fila" style="margin-top:8px">
          <input type="text" data-buscar value="${esc(m.texto || "")}" placeholder="${esc(t("ajustes.valores.buscar_placeholder"))}">
          <button class="btn" data-boton-buscar>${esc(t("ajustes.boton.buscar"))}</button></div>
        <div class="mensaje" data-msg></div>${htmlResultados()}`;
      const q = (s) => el.querySelector(s);
      const todos = (s, fn) => el.querySelectorAll(s).forEach(fn);

      todos("[data-subir]", b => b.onclick = () => {
        const i = Number(b.dataset.subir); [valores[i - 1], valores[i]] = [valores[i], valores[i - 1]]; guardar(); pintar();
      });
      todos("[data-bajar]", b => b.onclick = () => {
        const i = Number(b.dataset.bajar); [valores[i + 1], valores[i]] = [valores[i], valores[i + 1]]; guardar(); pintar();
      });
      todos("[data-editar]", b => b.onclick = () => {
        m.editando = m.editando === b.dataset.editar ? null : b.dataset.editar; pintar();
      });
      todos("[data-quitar]", b => b.onclick = () => quitar(b.dataset.quitar));
      todos("[data-chip]", b => b.onclick = () => {
        const c = delCatalogo(b.dataset.chip);
        if (valores.some(v => v.simbolo === c.simbolo)) quitar(c.simbolo); else anadir({ simbolo: c.simbolo });
      });
      todos("[data-resultado]", b => b.onclick = () => {
        const r = m.resultados[Number(b.dataset.resultado)];
        m.nombres[r.simbolo] = r.nombre;
        // TradingView, solo si no lo da el catálogo; vacío si la bolsa no se conoce
        anadir(delCatalogo(r.simbolo) || !r.tradingview ? { simbolo: r.simbolo } : { simbolo: r.simbolo, tradingview: r.tradingview });
      });
      const editar = (campo, clave) => {
        const x = q(campo);
        if (!x) return;
        x.oninput = () => {
          const v = valores.find(y => y.simbolo === m.editando);
          if (x.value.trim()) v[clave] = x.value; else delete v[clave];
          guardar();
        };
      };
      editar("[data-nombre]", "nombre");
      editar("[data-tv]", "tradingview");
      q("details").ontoggle = () => { m.catalogoAbierto = q("details").open; };

      const msg = q("[data-msg]");
      async function buscar() {
        m.texto = q("[data-buscar]").value;
        const r = await ctx.llamar(msg, "buscar_valor", m.texto, lista);
        if (r === null) return;
        m.resultados = r;
        pintar();
      }
      q("[data-boton-buscar]").onclick = buscar;
      q("[data-buscar]").onkeydown = (e) => { if (e.key === "Enter") buscar(); };
    }

    // Los que Yahoo ya no da (fusión, exclusión de bolsa), marcados para quitarlos: una vez por apertura
    if (!m.comprobado && valores.length) {
      m.comprobado = true;
      ctx.llamar(null, "valores_sin_datos", valores.map(v => v.simbolo)).then(r => {
        if (r && r.length) { m.sinDatos = r; if (el.isConnected) pintar(); }
      });
    }
    pintar();
  },
});
