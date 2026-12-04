// Carburantes: precio medio de cada combustible cerca de casa o en la provincia.
(() => {
  const producto = (id) => (t.existe("carburants.producto." + id) ? t("carburants.producto." + id) : id);
  // La provincia llega por su código y sale en el idioma del panel (spec 003, RF-27); un nombre
  // guardado en cache.json por 6.0 sale tal cual
  const provincia = (p) => (t.existe("carburants.provincia." + p) ? t("carburants.provincia." + p) : p);
  const zona = (z) => (z && z.km ? t("carburants.zona_km", { km: z.km })
    : z && z.provincia ? t("carburants.zona_provincia", { provincia: provincia(z.provincia) }) : "");

  function pintar(el, c, error) {
    if (ocultarSi(el, !c || !!c.sin_configurar)) return;
    el.innerHTML = `<h3>⛽ ${esc(t("carburants.titulo", { zona: zona(c.zona) }))}</h3>
      <div class="gas">${c.preus.map(p => `<div><small class="muted">${esc(producto(p.id))}</small>
        <b>${p.mitjana !== null ? fmtEuros(p.mitjana) : "—"}</b></div>`).join("")}</div>
      ${error ? avisoViejo(t("carburants.fuente")) : ""}`;
  }

  Secciones.registrar("carburants", { pintar });
})();
