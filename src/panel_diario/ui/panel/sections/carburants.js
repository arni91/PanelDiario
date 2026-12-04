// Carburantes: precio medio de cada combustible cerca de casa o en la provincia.
(() => {
  const producto = (id) => (t.existe("carburants.producto." + id) ? t("carburants.producto." + id) : id);
  // El nombre de la provincia es un nombre propio: llega tal cual
  const zona = (z) => (z && z.km ? t("carburants.zona_km", { km: z.km })
    : z && z.provincia ? t("carburants.zona_provincia", { provincia: z.provincia }) : "");

  function pintar(el, c, error) {
    if (ocultarSi(el, !c || !!c.sin_configurar)) return;
    el.innerHTML = `<h3>⛽ ${esc(t("carburants.titulo", { zona: zona(c.zona) }))}</h3>
      <div class="gas">${c.preus.map(p => `<div><small class="muted">${esc(producto(p.id))}</small>
        <b>${p.mitjana !== null ? fmtEuros(p.mitjana) : "—"}</b></div>`).join("")}</div>
      ${error ? avisoViejo(t("carburants.fuente")) : ""}`;
  }

  Secciones.registrar("carburants", { pintar });
})();
