// Tiempo: actual, próximas 12 horas y 6 días. Los datos llegan neutros (códigos WMO y fechas ISO
// locales, ids de icono); los textos salen de tiempo.codigo.<n> en el idioma elegido y los dibujos,
// de ui/common/iconos.js.
(() => {
  const texto = (codigo) => (t.existe("tiempo.codigo." + codigo) ? t("tiempo.codigo." + codigo) : "-");
  const titulo = () => `<h3>${esc(t("tiempo.titulo"))}</h3>`;

  // La hora de ahora (la del reloj del panel, o la fija de la demo): se marca con contorno y su barra
  // de lluvia en acento, no solo con color
  const esAhora = (iso) => Number(horaDe(iso).slice(0, 2)) === new Date(ahoraTs() * 1000).getHours() && esHoy(iso);

  function pintar(el, d) {
    if (!d) { el.innerHTML = titulo() + `<div class="vacio">${esc(t("tiempo.sin_datos"))}</div>`; return; }
    el.innerHTML = titulo() + `
      <div class="tiempo-top">
        <div class="ico">${Iconos.svg(d.icono)}</div>
        <div class="temp">${d.temp}°</div>
        <div class="desc">
          <b>${esc(texto(d.codigo))}</b>
          <span>${esc(t("tiempo.detalle", { sensacion: d.sensacion, viento: d.viento }))}</span><br>
          <span>${esc(d.lugar)} · ${Iconos.svg("salida_sol")} ${horaDe(d.salida_sol)}-${horaDe(d.puesta_sol)}</span>
        </div>
      </div>
      <div class="horas">
        ${d.horas.map(h => `
          <div class="hora${esAhora(h.hora) ? " ahora" : ""}">
            <div class="muted">${horaDe(h.hora).slice(0, 2)}h</div>
            <div class="i">${Iconos.svg(h.icono)}</div>
            <div class="t">${h.temp}°</div>
            <div class="barra"><div class="${h.lluvia ? "" : "cero"}" style="height:${Math.max(2, Math.round(h.lluvia / 100 * 22))}px"></div></div>
            <div class="p">${h.lluvia ? h.lluvia + "%" : ""}</div>
          </div>`).join("")}
      </div>
      <div class="dias">
        ${d.dias.map(x => `
          <div class="dia" title="${esc(texto(x.codigo))}">
            <div class="n">${esc(esHoy(x.fecha) ? mayus(t("fecha.hoy")) : diaSemana(x.fecha))}</div>
            <div class="i">${Iconos.svg(x.icono)}</div>
            <div><span class="mx">${x.max}°</span> <span class="mn">${x.min}°</span></div>
            <div class="p">${x.lluvia ? Iconos.svg("gota") + x.lluvia + "%" : "&nbsp;"}</div>
          </div>`).join("")}
      </div>`;
  }

  // Cabecera plegada: temperatura y, si en las próximas horas hay lluvia probable, su porcentaje
  function resumen(d) {
    const lluvia = Math.max(0, ...(d.horas || []).slice(0, 6).map(h => h.lluvia || 0));
    return lluvia >= 30
      ? t("tiempo.resumen_lluvia", { temp: d.temp, lluvia })
      : t("tiempo.resumen", { temp: d.temp, estado: texto(d.codigo) });
  }

  Secciones.registrar("tiempo", { pintar, resumen });
})();
