// Seguimiento de caídas (spec 003): un bloque por valor seguido, con su caída desde el máximo y la
// compra extra que toca (en % sobre la aportación habitual). Fechas ISO de la fuente: aquí se formatean.
(() => {
  // Colores por nivel (0 = sin caída relevante). Si hay más niveles, se repite el último.
  const COLORES_NIVEL = ["var(--up)", "#f2c94c", "#f2994a", "#eb5757", "#c81e3c"];
  const colorNivel = (i) => COLORES_NIVEL[Math.min(i, COLORES_NIVEL.length - 1)];

  function bloque(d) {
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
        <span class="u">${l.alcanzado ? `✓ ${l.umbral} %` : esc(t("drawdown.si_cae", { u: l.umbral }))}</span>
        <span class="p">${l.toda_la_reserva ? esc(t("drawdown.todo")) : "+" + l.extra_pct + " %"}</span>
        <span class="e">${esc(t(l.toda_la_reserva ? "drawdown.toda_reserva" : "drawdown.de_aportacion"))}</span>
      </div>`).join("");
    const actual = niveles[n - 1];
    let accion;
    if (n === 0) accion = t("drawdown.normal");
    else if (actual.toda_la_reserva) accion = t("drawdown.reserva", { u: actual.umbral });
    else accion = t("drawdown.extra", { u: actual.umbral, extra: actual.extra_pct });
    return `<div class="dd-valor">
      <div class="dd-cab"><h4>${esc(d.nombre)}</h4>
        <span class="pr">${fmtNum(d.precio)} ${esc(d.moneda)} · ${esc(diaHora(d.hora))}</span></div>
      <div class="dd-top">
        <div class="dd-caida" style="color:${colorNivel(n)}">${fmtNum(d.caida, 1)} %</div>
        <div class="dd-info">${esc(t("drawdown.desde_maximo"))}<br>
          ${esc(t("drawdown.maximo"))}: <b>${fmtNum(d.maximo)} ${esc(d.moneda)}</b> (${esc(fechaLarga(d.fecha_maximo))})</div>
      </div>
      <div class="dd-barra" style="background:linear-gradient(90deg, ${tramos})">
        <span class="marca" style="left:${pos(d.caida)}%"></span>${ticks}</div>
      <div class="dd-niveles">${casillas}</div>
      <div class="dd-accion" style="color:${colorNivel(n)}">${esc(accion)}</div>
      ${d.desactualizado ? `<div class="dd-aviso" title="${esc(d.error || "")}">⚠ ${esc(t("drawdown.desactualizado", { hora: diaHora(d.hora) }))}</div>` : ""}
      <div class="nota" style="margin-top:6px">${esc(t("drawdown.historico", { ticker: d.ticker, fecha: fechaLarga(d.primer_dato) }))}</div>
      </div>`;
  }

  function pintar(el, d, error) {
    if (ocultarSi(el, !!(d && d.sin_configurar))) return;
    const titulo = `<h3>📉 ${esc(t("drawdown.titulo"))}</h3>`;
    if (!d) {
      el.innerHTML = `${titulo}<div class="nota">${esc(t(error ? "drawdown.sin_dato" : "panel.sin_datos"))}</div>`;
      return;
    }
    el.innerHTML = titulo + (d.valores || []).map(bloque).join("") + (error ? avisoViejo("Yahoo Finance") : "");
  }

  Secciones.registrar("drawdown", { pintar });
})();
