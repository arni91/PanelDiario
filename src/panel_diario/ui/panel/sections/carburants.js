// Carburantes: precio medio de cada combustible cerca de casa o en la provincia.
(() => {
  const NOMS = { gasolina95: "Gasolina 95", gasolina98: "Gasolina 98", diesel: "Dièsel" };
  const zonaTexto = (z) => (z && z.km ? `a menys de ${z.km} km` : z && z.provincia ? `a ${z.provincia}` : "");

  function pintar(el, c, error) {
    if (ocultarSi(el, !c || !!c.sin_configurar)) return;
    el.innerHTML = `<h3>⛽ Carburants · preu mitjà ${esc(zonaTexto(c.zona))}</h3>
      <div class="gas">${c.preus.map(p => `<div><small class="muted">${esc(NOMS[p.id] || p.id)}</small>
        <b>${p.mitjana !== null ? euros(p.mitjana) : "—"}</b></div>`).join("")}</div>
      ${error ? `<div class="dd-aviso">⚠ Dada desactualitzada: el Ministeri no respon</div>` : ""}`;
  }

  Secciones.registrar("carburants", { pintar });
})();
