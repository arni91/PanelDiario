// Calendarios iCal (Agenda): dónde encontrar la dirección en cada servicio, las direcciones (una por
// línea) y un botón que las comprueba. Python las lee sin escribirlas nunca en el registro.
Widgets.registrar("ical", {
  pintar(el, ctx) {
    let calendario = "google";
    const nombre = (c) => c.nombre || t("ajustes.otro");
    el.innerHTML = `
      <div class="chips">${ctx.ini.calendarios.map(c =>
        `<span class="chip ${c.id === calendario ? "on" : ""}" data-cal="${c.id}">${esc(nombre(c))}</span>`).join("")}</div>
      <p class="nota" data-ayuda></p>
      <textarea data-urls placeholder="https://…">${esc((ctx.valor(ctx.campo.ruta) || []).join("\n"))}</textarea>
      <div class="fila" style="margin-top:6px"><button class="btn" data-comprobar>${esc(t("ajustes.boton.comprobar"))}</button></div>
      <div class="mensaje" data-msg></div>`;
    const q = (s) => el.querySelector(s);
    const ayuda = () => { q("[data-ayuda]").textContent = t("ajustes.ical.ayuda." + calendario); };
    const urls = () => q("[data-urls]").value.split("\n").map(s => s.trim()).filter(Boolean);
    el.querySelectorAll("[data-cal]").forEach(c => c.onclick = () => {
      calendario = c.dataset.cal;
      el.querySelectorAll("[data-cal]").forEach(x => x.classList.toggle("on", x === c));
      ayuda();
    });
    q("[data-urls]").oninput = () => ctx.poner(ctx.campo.ruta, urls());
    q("[data-comprobar]").onclick = async () => {
      const msg = q("[data-msg]");
      let eventos = 0;
      for (const u of urls()) {
        const r = await ctx.llamar(msg, "verificar_ical", u);
        if (!r) return;
        eventos += r.eventos;
      }
      msg.textContent = "✓ " + t("ajustes.ical.leidos", { n: urls().length, eventos });
      msg.className = "mensaje ok";
    };
    ayuda();
  },
});
