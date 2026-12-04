// Deportes: próximos partidos y último resultado de cada equipo, y los campeonatos de motor.
// Fechas ISO locales de la fuente ("2026-11-22T14:00"): aquí, día corto y hora.
(() => {
  const rivalTxt = (p) => `${p.local ? "vs" : "@"} ${esc(p.rival)}`;
  const MOTOR = { f1: "Fórmula 1", motogp: "MotoGP" };

  function bloqueEquipo(e) {
    const [prox, ...resto] = e.proxims || [];
    let html = `<div class="equip"><b>${esc(e.nom)}</b>`;
    html += prox
      ? `<div class="partido-prox"><b>${rivalTxt(prox)}</b><div>${esc(diaCurt(prox.inicio))} · ${esc(horaDe(prox.inicio))}</div>
          <div class="c">${esc(prox.competicio)}</div></div>`
      : `<div class="nota">No hi ha propers partits publicats.</div>`;
    const sec = resto.map(p => `<div>${esc(diaCurt(p.inicio))} · ${rivalTxt(p)}</div>`);
    const u = e.ultim;
    if (u && u.gols_equip !== null && u.gols_equip !== undefined) {
      sec.push(`<div>Últim: <span class="res ${u.resultat}">${u.gols_equip}-${u.gols_rival}</span> ${rivalTxt(u)}</div>`);
    }
    if (sec.length) html += `<div class="partido-sec">${sec.join("")}</div>`;
    return html + `</div>`;
  }

  // F1 y MotoGP: próxima carrera y ganador de la última
  function bloqueMotor(id, m) {
    return `<div class="equip"><b>${MOTOR[id]}</b>
      ${m.proxim ? `<div class="partido-prox"><b>${esc(m.proxim.nom)}</b><div>${esc(diaCurt(m.proxim.fecha))}</div></div>` : ""}
      ${m.ultim ? `<div class="partido-sec"><div>Últim: ${esc(m.ultim.nom)} · 🏆 ${esc(m.ultim.guanyador)}</div></div>` : ""}</div>`;
  }

  function pintar(el, b, error) {
    if (ocultarSi(el, !b || !!b.sin_configurar)) return;
    let html = `<h3>🏅 Esports</h3>` + (b.equips || []).map(bloqueEquipo).join("");
    for (const id of ["f1", "motogp"]) if (b[id]) html += bloqueMotor(id, b[id]);
    if (error) html += `<div class="dd-aviso">⚠ Dada desactualitzada: la font d'esports no respon</div>`;
    el.innerHTML = html;
  }

  Secciones.registrar("esports", { pintar });
})();
