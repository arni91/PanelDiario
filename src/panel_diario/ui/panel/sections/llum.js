// Precio de la luz: ahora, el día en barras y las horas más baratas (horas y €/kWh: ya neutros).
(() => {
  // Barata por debajo del 90 % de la media del día, cara por encima del 110 %: niveles de tema.css
  const color = (preu, mitjana) =>
    preu <= mitjana * 0.9 ? "var(--nivel-1)" : preu >= mitjana * 1.1 ? "var(--nivel-5)" : "var(--nivel-3)";
  const hora = (h) => t("fecha.hora_corta", { h });

  function pintar(el, l, error) {
    if (ocultarSi(el, !l || !!l.sin_configurar)) return;
    const max = Math.max(...l.hores.map(h => h.preu));
    const ara = new Date(ahoraTs() * 1000).getHours();
    // Solo números en las variables: el texto de llum.extremos lleva su propio <b>
    const extremos = t("llum.extremos", {
      h_min: hora(l.min.h), preu_min: fmtEuros(l.min.preu), h_max: hora(l.max.h), preu_max: fmtEuros(l.max.preu),
    });
    el.innerHTML = `<h3>${esc(t("llum.titulo"))}</h3>
      <div class="llum-top">
        ${l.ara !== null ? `<div class="llum-ara" style="color:${color(l.ara, l.mitjana)}">${fmtEuros(l.ara)}</div>` : ""}
        <div class="llum-txt">${esc(t("llum.ahora", { mitjana: fmtEuros(l.mitjana) }))}<br>${extremos}</div>
      </div>
      <div class="llum-barres">${l.hores.map(h => `
        <div class="${h.h === ara ? "ara" : ""}" title="${esc(hora(h.h))}: ${fmtEuros(h.preu)}"
          style="height:${Math.max(8, Math.round(h.preu / max * 100))}%; background:${color(h.preu, l.mitjana)}"></div>`).join("")}
      </div>
      <div class="llum-eix">${[0, 6, 12, 18, 23].map(h => `<span>${esc(hora(h))}</span>`).join("")}</div>
      <div class="muted llum-nota">${esc(t("llum.baratas", { horas: l.barates.map(hora).join(", ") }))}</div>
      ${error ? avisoViejo("Red Eléctrica") : ""}`;
  }

  // Cabecera plegada: el precio de esta hora
  function resumen(l) {
    return l.ara === null || l.ara === undefined ? "" : t("llum.resumen", { precio: fmtEuros(l.ara) });
  }

  Secciones.registrar("llum", { pintar, resumen });
})();
