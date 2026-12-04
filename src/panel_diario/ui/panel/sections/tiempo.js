// Tiempo: actual, próximas 12 horas y 6 días. Los datos llegan neutros (códigos WMO y fechas ISO
// locales); los textos se ponen aquí.
(() => {
  const WMO = {
    0: "Serè", 1: "Gairebé serè", 2: "Parcialment ennuvolat", 3: "Ennuvolat", 45: "Boira", 48: "Boira gebradora",
    51: "Plugim feble", 53: "Plugim", 55: "Plugim intens", 56: "Plugim gelat", 57: "Plugim gelat",
    61: "Pluja feble", 63: "Pluja", 65: "Pluja forta", 66: "Pluja gelada", 67: "Pluja gelada forta",
    71: "Neu feble", 73: "Neu", 75: "Neu forta", 77: "Calamarsa fina", 80: "Ruixats febles", 81: "Ruixats",
    82: "Ruixats forts", 85: "Ruixats de neu", 86: "Ruixats de neu forts", 95: "Tempesta",
    96: "Tempesta amb calamarsa", 99: "Tempesta forta amb calamarsa",
  };
  const texto = (codigo) => WMO[codigo] || "—";

  function pintar(el, t) {
    if (!t) { el.innerHTML = `<h3>🌤 Temps</h3><div class="vacio">Encara no hi ha dades del temps.</div>`; return; }
    el.innerHTML = `<h3>🌤 Temps</h3>
      <div class="tiempo-top">
        <div class="ico">${t.icono}</div>
        <div class="temp">${t.temp}°</div>
        <div class="desc">
          <b>${esc(texto(t.codigo))}</b>
          <span>Sensació ${t.sensacion}° · Vent ${t.viento} km/h</span><br>
          <span>${esc(t.lugar)} · ☀ ${horaDe(t.salida_sol)}–${horaDe(t.puesta_sol)}</span>
        </div>
      </div>
      <div class="horas">
        ${t.horas.map(h => `
          <div class="hora">
            <div class="muted">${horaDe(h.hora).slice(0, 2)}h</div>
            <div class="i">${h.icono}</div>
            <div class="t">${h.temp}°</div>
            <div class="barra"><div style="height:${Math.max(2, Math.round(h.lluvia / 100 * 22))}px; opacity:${h.lluvia ? .85 : .2}"></div></div>
            <div class="p">${h.lluvia ? h.lluvia + "%" : ""}</div>
          </div>`).join("")}
      </div>
      <div class="dias">
        ${t.dias.map(d => `
          <div class="dia" title="${esc(texto(d.codigo))}">
            <div class="n">${esc(esHoy(d.fecha) ? "Avui" : diaSemana(d.fecha))}</div>
            <div class="i">${d.icono}</div>
            <div><span class="mx">${d.max}°</span> <span class="mn">${d.min}°</span></div>
            <div class="p">${d.lluvia ? "💧" + d.lluvia + "%" : "&nbsp;"}</div>
          </div>`).join("")}
      </div>`;
  }

  Secciones.registrar("tiempo", { pintar });
})();
