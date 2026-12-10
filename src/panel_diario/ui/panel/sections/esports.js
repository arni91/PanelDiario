// Deportes: próximos partidos y último resultado de cada equipo, y los campeonatos de motor.
// Fechas ISO locales de la fuente ("2026-11-22T14:00"): aquí, día corto y hora.
(() => {
  const rivalTxt = (p) => `${p.local ? "vs" : "@"} ${esc(p.rival)}`;

  function bloqueEquipo(e) {
    const [prox, ...resto] = e.proxims || [];
    let html = `<div class="equip"><b>${esc(e.nom)}</b>`;
    html += prox
      ? `<div class="partido-prox"><b>${rivalTxt(prox)}</b><div class="num">${esc(diaCurt(prox.inicio))} · ${esc(horaDe(prox.inicio))}</div>
          <div class="c">${esc(prox.competicio)}</div></div>`
      : `<div class="nota">${esc(t("esports.sin_partidos"))}</div>`;
    const sec = resto.map(p => `<div>${esc(diaCurt(p.inicio))} · ${rivalTxt(p)}</div>`);
    const u = e.ultim;
    if (u && u.gols_equip !== null && u.gols_equip !== undefined) {
      sec.push(`<div>${esc(t("esports.ultimo"))} <span class="res ${u.resultat}">${u.gols_equip}-${u.gols_rival}</span> ${rivalTxt(u)}</div>`);
    }
    if (sec.length) html += `<div class="partido-sec">${sec.join("")}</div>`;
    return html + `</div>`;
  }

  // F1 y MotoGP: próxima carrera y ganador de la última
  function bloqueMotor(id, m) {
    return `<div class="equip"><b>${esc(t("esports.motor." + id))}</b>
      ${m.proxim ? `<div class="partido-prox"><b>${esc(m.proxim.nom)}</b><div class="num">${esc(diaCurt(m.proxim.fecha))}</div></div>` : ""}
      ${m.ultim ? `<div class="partido-sec"><div>${esc(t("esports.ultimo"))} ${esc(m.ultim.nom)} · 🏆 ${esc(m.ultim.guanyador)}</div></div>` : ""}</div>`;
  }

  function pintar(el, b, error) {
    if (ocultarSi(el, !b || !!b.sin_configurar)) return;
    let html = `<h3>${esc(t("esports.titulo"))}</h3>` + (b.equips || []).map(bloqueEquipo).join("");
    for (const id of ["f1", "motogp"]) if (b[id]) html += bloqueMotor(id, b[id]);
    if (error) html += avisoViejo(t("esports.fuente"));
    el.innerHTML = html;
  }

  Secciones.registrar("esports", { pintar });
})();
