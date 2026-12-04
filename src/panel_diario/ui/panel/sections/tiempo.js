// Tiempo: actual, próximas 12 horas y 6 días. Los datos llegan neutros (códigos WMO y fechas ISO
// locales); los textos salen de tiempo.codigo.<n> en el idioma elegido.
(() => {
  const texto = (codigo) => (t.existe("tiempo.codigo." + codigo) ? t("tiempo.codigo." + codigo) : "—");
  const titulo = () => `<h3>🌤 ${esc(t("tiempo.titulo"))}</h3>`;

  function pintar(el, d) {
    if (!d) { el.innerHTML = titulo() + `<div class="vacio">${esc(t("tiempo.sin_datos"))}</div>`; return; }
    el.innerHTML = titulo() + `
      <div class="tiempo-top">
        <div class="ico">${d.icono}</div>
        <div class="temp">${d.temp}°</div>
        <div class="desc">
          <b>${esc(texto(d.codigo))}</b>
          <span>${esc(t("tiempo.detalle", { sensacion: d.sensacion, viento: d.viento }))}</span><br>
          <span>${esc(d.lugar)} · ☀ ${horaDe(d.salida_sol)}–${horaDe(d.puesta_sol)}</span>
        </div>
      </div>
      <div class="horas">
        ${d.horas.map(h => `
          <div class="hora">
            <div class="muted">${horaDe(h.hora).slice(0, 2)}h</div>
            <div class="i">${h.icono}</div>
            <div class="t">${h.temp}°</div>
            <div class="barra"><div style="height:${Math.max(2, Math.round(h.lluvia / 100 * 22))}px; opacity:${h.lluvia ? .85 : .2}"></div></div>
            <div class="p">${h.lluvia ? h.lluvia + "%" : ""}</div>
          </div>`).join("")}
      </div>
      <div class="dias">
        ${d.dias.map(x => `
          <div class="dia" title="${esc(texto(x.codigo))}">
            <div class="n">${esc(esHoy(x.fecha) ? mayus(t("fecha.hoy")) : diaSemana(x.fecha))}</div>
            <div class="i">${x.icono}</div>
            <div><span class="mx">${x.max}°</span> <span class="mn">${x.min}°</span></div>
            <div class="p">${x.lluvia ? "💧" + x.lluvia + "%" : "&nbsp;"}</div>
          </div>`).join("")}
      </div>`;
  }

  Secciones.registrar("tiempo", { pintar });
})();
