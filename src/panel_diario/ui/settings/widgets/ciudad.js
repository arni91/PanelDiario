// Ciudad (General): ejemplos de un clic o búsqueda libre en Open-Meteo. Al elegirla, Python dice
// qué más cambia: los avisos de MeteoAlarm de su país y provincia y la provincia de los carburantes.
Widgets.registrar("ciudad", {
  pintar(el, ctx) {
    let lugares = [];
    const actual = () => (ctx.valor("ubicacion") || {}).nombre || "";
    el.innerHTML = `
      <div class="nota" data-actual></div>
      <div class="chips">${ctx.ini.ciudades.map(c => {
        const nombre = t("ajustes.ciudad.lugar." + c);
        return `<span class="chip" data-ciudad="${esc(nombre)}">${esc(nombre)}</span>`;
      }).join("")}
        <span class="chip" data-ciudad="">${esc(t("ajustes.otro"))}</span></div>
      <div class="fila oculto" data-otra style="margin-top:8px">
        <input type="text" data-texto placeholder="${esc(t("ajustes.ciudad.placeholder"))}">
        <button class="btn" data-buscar>${esc(t("ajustes.boton.buscar"))}</button></div>
      <div class="opciones" data-lugares></div><div class="mensaje" data-msg></div>`;
    const q = (s) => el.querySelector(s);
    const msg = q("[data-msg]");
    const pintarActual = () => {
      q("[data-actual]").textContent = actual() ? t("ajustes.ciudad.actual", { ciudad: actual() }) : "";
    };

    async function elegir(lugar) {
      const cambios = await ctx.llamar(msg, "lugar", lugar, ctx.valor("avisos_meteo") || {});
      if (!cambios) return;
      Object.entries(cambios).forEach(([ruta, v]) => ctx.poner(ruta, v));
      pintarActual();
      pintarLugares(lugar);
    }

    function pintarLugares(elegido) {
      q("[data-lugares]").innerHTML = lugares.map((l, i) => `
        <div class="opcion ${elegido === l ? "on" : ""}" data-lugar="${i}">
          <b>${esc(l.nombre)}</b><small>${esc([l.provincia, l.region, l.pais].filter(Boolean).join(" · "))}</small></div>`).join("");
      el.querySelectorAll("[data-lugar]").forEach(x => x.onclick = () => elegir(lugares[Number(x.dataset.lugar)]));
    }

    // Busca y elige la primera (la más poblada); si no es la buena, se elige otra de la lista
    async function buscar(texto) {
      const r = await ctx.llamar(msg, "buscar_lugar", texto, I18n.idioma);
      if (!r) return;
      lugares = r;
      if (!r.length) { msg.textContent = t("ajustes.ciudad.ninguna"); msg.className = "mensaje error"; pintarLugares(null); return; }
      await elegir(r[0]);
    }

    el.querySelectorAll("[data-ciudad]").forEach(chip => chip.onclick = () => {
      el.querySelectorAll("[data-ciudad]").forEach(x => x.classList.toggle("on", x === chip));
      const otra = !chip.dataset.ciudad;
      q("[data-otra]").classList.toggle("oculto", !otra);
      if (otra) q("[data-texto]").focus(); else buscar(chip.dataset.ciudad);
    });
    q("[data-buscar]").onclick = () => buscar(q("[data-texto]").value);
    q("[data-texto]").onkeydown = (e) => { if (e.key === "Enter") buscar(q("[data-texto]").value); };
    pintarActual();
  },
});
