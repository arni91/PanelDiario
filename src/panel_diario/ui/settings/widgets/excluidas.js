// Palabras excluidas por pestaña (Noticias): un titular con alguna de ellas no sale en esa pestaña.
// Una caja por pestaña de config.json, una palabra por línea. Escribe paraules_excloses.
Widgets.registrar("excluidas", {
  pintar(el, ctx) {
    const ruta = ctx.campo.ruta;
    const pestanas = ctx.valor("pestanas") || [];
    const actual = ctx.valor(ruta) || {};
    const nombre = (p) => p.nombre || (t.existe("pestanas." + p.id) ? t("pestanas." + p.id) : p.id);
    if (!pestanas.length) { el.innerHTML = `<div class="nota">${esc(t("ajustes.excluidas.sin_pestanas"))}</div>`; return; }
    el.innerHTML = `<div class="rejilla">${pestanas.map(p => `
      <div><small class="nota">${esc(nombre(p))}</small>
        <textarea data-pestana="${esc(p.id)}" placeholder="${esc(t("ajustes.una_por_linea"))}">${esc((actual[p.id] || []).join("\n"))}</textarea></div>`).join("")}</div>`;
    el.querySelectorAll("[data-pestana]").forEach(x => x.oninput = () => {
      const nuevo = { ...(ctx.valor(ruta) || {}) };
      const palabras = x.value.split("\n").map(s => s.trim()).filter(Boolean);
      if (palabras.length) nuevo[x.dataset.pestana] = palabras; else delete nuevo[x.dataset.pestana];
      ctx.poner(ruta, nuevo);
    });
  },
});
