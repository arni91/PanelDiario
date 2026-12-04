// Caídas del ETF desde su máximo y compras extra (en % sobre la aportación habitual).
// Fechas ISO de la fuente: aquí se formatean.
(() => {
  // Colores por nivel (0 = sin caída relevante). Si hay más niveles, se repite el último.
  const COLORES_NIVEL = ["var(--up)", "#f2c94c", "#f2994a", "#eb5757", "#c81e3c"];
  const colorNivel = (i) => COLORES_NIVEL[Math.min(i, COLORES_NIVEL.length - 1)];

  function pintar(el, d, error) {
    if (ocultarSi(el, !!(d && d.sin_configurar))) return;
    if (!d) {
      el.innerHTML = `<h3>📉 Caigudes d'un ETF</h3><div class="nota">${error ? "Yahoo Finance no respon i encara no hi ha cap dada desada." : "Encara no hi ha dades."}</div>`;
      return;
    }
    const n = d.nivel;
    const niveles = d.niveles || [];
    // Barra de 0 % a -50 %: la marca indica dónde estamos (más a la derecha = más caída).
    // Los tramos de color salen de los niveles configurados, así que se adaptan si los cambias.
    const pos = (c) => Math.min(Math.max(-c / 50 * 100, 0), 100);
    const cortes = niveles.map(l => pos(l.umbral));
    const tramos = [0, ...cortes].map((desde, i) =>
      `${colorNivel(i)} ${desde}% ${i < cortes.length ? cortes[i] : 100}%`).join(", ");
    const ticks = niveles.map(l => `<span class="tick" style="left:${pos(l.umbral)}%">${l.umbral}%</span>`).join("");
    // Una casilla por nivel: "si cae X %" → "+Y %" sobre la aportación (o "toda la reserva" en el último)
    const casillas = niveles.map((l, i) => `
      <div class="dd-nivel ${l.alcanzado ? "ok" : ""}" style="${l.alcanzado ? "color:" + colorNivel(i + 1) : ""}">
        <span class="u">${l.alcanzado ? "✓ " : "si cau "}${l.umbral} %</span>
        <span class="p">${l.toda_la_reserva ? "Tot" : "+" + l.extra_pct + " %"}</span>
        <span class="e">${l.toda_la_reserva ? "tota la reserva" : "d'aportació"}</span>
      </div>`).join("");
    const actual = niveles[n - 1];
    let accion;
    if (n === 0) accion = "Tot normal: aquest mes fes la teva aportació habitual. Sense extra.";
    else if (actual.toda_la_reserva) accion = `Caiguda de ${actual.umbral} % o més: hi poses tota la reserva.`;
    else accion = `Caiguda de ${actual.umbral} % o més: aquest mes aporta un ${actual.extra_pct} % més de l'habitual.`;
    el.innerHTML = `
      <div class="dd-cab"><h3>📉 ${esc(d.nombre)}</h3>
        <span class="pr">${coma(d.precio)} ${esc(d.moneda)} · ${esc(diaHora(d.hora))}</span></div>
      <div class="dd-top">
        <div class="dd-caida" style="color:${colorNivel(n)}">${coma(d.caida, 1)} %</div>
        <div class="dd-info">des del màxim històric<br>
          Màxim: <b>${coma(d.maximo)} ${esc(d.moneda)}</b> (${esc(fechaLarga(d.fecha_maximo))})</div>
      </div>
      <div class="dd-barra" style="background:linear-gradient(90deg, ${tramos})">
        <span class="marca" style="left:${pos(d.caida)}%"></span>${ticks}</div>
      <div class="dd-niveles">${casillas}</div>
      <div class="dd-accion" style="color:${colorNivel(n)}">${accion}</div>
      ${d.desactualizado ? `<div class="dd-aviso" title="${esc(d.error || "")}">⚠ Dada desactualitzada (última: ${esc(diaHora(d.hora))})</div>` : ""}
      <div class="nota" style="margin-top:6px">Històric de ${esc(d.ticker)} des del ${esc(fechaLarga(d.primer_dato))}</div>`;
  }

  Secciones.registrar("drawdown", { pintar });
})();
