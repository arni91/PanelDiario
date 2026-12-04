// Precio de la luz: ahora, el día en barras y las horas más baratas (horas y €/kWh: ya neutros).
(() => {
  // Barata (verde) por debajo del 90 % de la media del día, cara (roja) por encima del 110 %
  const color = (preu, mitjana) => preu <= mitjana * 0.9 ? "var(--up)" : preu >= mitjana * 1.1 ? "var(--down)" : "#f2c94c";

  function pintar(el, l, error) {
    if (ocultarSi(el, !l || !!l.sin_configurar)) return;
    const max = Math.max(...l.hores.map(h => h.preu));
    const ara = new Date(ahoraTs() * 1000).getHours();
    el.innerHTML = `<h3>⚡ Preu de la llum</h3>
      <div class="llum-top">
        ${l.ara !== null ? `<div class="llum-ara" style="color:${color(l.ara, l.mitjana)}">${euros(l.ara)}</div>` : ""}
        <div class="llum-txt">per kWh ara · mitjana d'avui ${euros(l.mitjana)}<br>
          Més barata a les <b>${l.min.h} h</b> (${euros(l.min.preu)}) · més cara a les <b>${l.max.h} h</b> (${euros(l.max.preu)})</div>
      </div>
      <div class="llum-barres">${l.hores.map(h => `
        <div class="${h.h === ara ? "ara" : ""}" title="${h.h} h: ${euros(h.preu)}"
          style="height:${Math.max(8, Math.round(h.preu / max * 100))}%; background:${color(h.preu, l.mitjana)}"></div>`).join("")}
      </div>
      <div class="llum-eix"><span>0 h</span><span>6 h</span><span>12 h</span><span>18 h</span><span>23 h</span></div>
      <div class="muted llum-nota">Les 3 hores més barates: ${l.barates.map(h => h + " h").join(", ")}</div>
      ${error ? `<div class="dd-aviso">⚠ Dada desactualitzada: Red Eléctrica no respon</div>` : ""}`;
  }

  Secciones.registrar("llum", { pintar });
})();
