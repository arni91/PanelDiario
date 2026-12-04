// Medios y pestañas (Noticias): los medios del catálogo por bloque y grupo, los propios (con su RSS
// comprobado), las pestañas del catálogo y los temas propios (Google Noticias). Con cada cambio,
// Python rehace pestanas, fuentes, medios_triats y los límites por pestaña (settings/news.py).
// Si no se toca, config.json se queda como estaba (también las fuentes editadas a mano).
Widgets.registrar("medios", {
  pintar(el, ctx) {
    const ini = ctx.ini;
    const act = ini.noticias_actuales;
    // Lo elegido se recuerda al cambiar de grupo y volver (ctx.memoria)
    const st = ctx.memoria.st = ctx.memoria.st || {
      medios: new Set(act.medios), propios: [...act.propios],
      seccions: new Set(act.seccions), temes: [...act.temes],
    };
    const todos = ini.grupos_medios.flatMap(g => g.medios);
    const lengua = (c) => (t.existe("ajustes.lengua." + c) ? t("ajustes.lengua." + c) : c);
    const pestana = (id) => t("pestanas." + id);
    const cobertura = (sec) => {
      const n = todos.filter(m => st.medios.has(m.nombre) && m.seccions.includes(sec)).length
        + (sec === "portades" ? st.propios.length : 0);
      return n ? t("ajustes.medios.cobertura", { n }) : t("ajustes.medios.sin_cobertura");
    };

    el.innerHTML = `<div data-medios></div>
      <div class="grupo">${esc(t("ajustes.medios.propio"))}</div>
      <div class="opciones" data-propios></div>
      <div class="fila" style="margin-top:6px">
        <input type="text" data-nom placeholder="${esc(t("ajustes.medios.nombre"))}" style="flex:.6">
        <input type="text" data-rss placeholder="https://…/feed">
        <button class="btn" data-anadir>${esc(t("ajustes.medios.anadir"))}</button></div>
      <h4 class="bloc">${esc(t("ajustes.medios.pestanas"))}</h4>
      <div class="opciones" data-pestanas></div>
      <div class="grupo">${esc(t("ajustes.medios.temas"))}</div>
      <div class="opciones" data-temas></div>
      <div class="fila" style="margin-top:6px"><input type="text" data-tema placeholder="${esc(t("ajustes.medios.tema_placeholder"))}">
        <button class="btn" data-anadir-tema>${esc(t("ajustes.boton.anadir"))}</button></div>
      <div class="mensaje" data-msg></div>`;
    const q = (s) => el.querySelector(s);
    const msg = q("[data-msg]");

    // Python rehace la parte de noticias de config.json con lo elegido
    async function rehacer() {
      const r = await ctx.llamar(msg, "noticias",
        { medios: [...st.medios], propios: st.propios }, { seccions: [...st.seccions], temes: st.temes });
      if (!r) return;
      Object.entries(r).forEach(([ruta, v]) => ctx.poner(ruta, v));
    }

    function pintarMedios() {
      let bloque = null;
      q("[data-medios]").innerHTML = ini.grupos_medios.map(g => {
        const cab = g.bloc !== bloque ? `<h4 class="bloc">${esc(t("medios.bloque." + g.bloc))}</h4>` : "";
        bloque = g.bloc;
        return cab + `<div class="grupo">${esc(t("medios.grupo." + g.id))}</div><div class="rejilla">${g.medios.map(m => `
          <label class="opcion"><input type="checkbox" data-medio value="${esc(m.nombre)}" ${st.medios.has(m.nombre) ? "checked" : ""}>
            <b>${esc(m.nombre)}</b><small>${esc(lengua(m.idioma))}</small></label>`).join("")}</div>`;
      }).join("");
      el.querySelectorAll("[data-medio]").forEach(x => x.onchange = () => {
        st.medios[x.checked ? "add" : "delete"](x.value);
        pintarPestanas();
        rehacer();
      });
    }

    function pintarPropios() {
      q("[data-propios]").innerHTML = st.propios.map((m, i) => `
        <div class="opcion on"><b>${esc(m.nombre)}</b><small style="flex:1">${esc(m.url)}</small>
          <button class="btn mini" data-quitar="${i}">${esc(t("ajustes.boton.quitar"))}</button></div>`).join("");
      q("[data-propios]").querySelectorAll("[data-quitar]").forEach(x => x.onclick = () => {
        st.propios.splice(Number(x.dataset.quitar), 1); pintarPropios(); pintarPestanas(); rehacer();
      });
    }

    function pintarPestanas() {
      q("[data-pestanas]").innerHTML = ini.pestanas_catalogo.map(id => `
        <label class="opcion"><input type="checkbox" data-seccio value="${esc(id)}" ${st.seccions.has(id) ? "checked" : ""}>
          <b>${esc(pestana(id))}</b><small>${esc(cobertura(id))}</small></label>`).join("");
      el.querySelectorAll("[data-seccio]").forEach(x => x.onchange = () => {
        st.seccions[x.checked ? "add" : "delete"](x.value); rehacer();
      });
    }

    function pintarTemas() {
      q("[data-temas]").innerHTML = st.temes.map((tema, i) => `
        <div class="opcion on"><b>${esc(tema)}</b><small style="flex:1">${esc(t("ajustes.medios.tema_propio"))}</small>
          <button class="btn mini" data-quitar-tema="${i}">${esc(t("ajustes.boton.quitar"))}</button></div>`).join("");
      q("[data-temas]").querySelectorAll("[data-quitar-tema]").forEach(x => x.onclick = () => {
        st.temes.splice(Number(x.dataset.quitarTema), 1); pintarTemas(); rehacer();
      });
    }

    // Un medio propio: se comprueba su RSS antes de añadirlo (va a Portades)
    q("[data-anadir]").onclick = async () => {
      const nombre = q("[data-nom]").value.trim(), url = q("[data-rss]").value.trim();
      if (!nombre) { msg.textContent = t("ajustes.medios.falta_nombre"); msg.className = "mensaje error"; return; }
      const r = await ctx.llamar(msg, "verificar_rss", url);
      if (!r) return;
      st.propios.push({ nombre, url });
      q("[data-nom]").value = ""; q("[data-rss]").value = "";
      pintarPropios(); pintarPestanas();
      await rehacer();
      msg.textContent = "✓ " + t("ajustes.medios.rss_ok", { medio: nombre, n: r.titulares, ejemplo: r.ejemplo });
      msg.className = "mensaje ok";
    };
    const anadirTema = () => {
      const texto = q("[data-tema]").value.trim();
      if (!texto) return;
      st.temes.push(texto);
      q("[data-tema]").value = "";
      pintarTemas(); rehacer();
    };
    q("[data-anadir-tema]").onclick = anadirTema;
    q("[data-tema]").onkeydown = (e) => { if (e.key === "Enter") anadirTema(); };

    pintarMedios(); pintarPropios(); pintarPestanas(); pintarTemas();
  },
});
