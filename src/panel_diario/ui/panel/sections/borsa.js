// Borsa: índices con la variación del día y listas de valores del día (llegan por su id).
(() => {
  const LLISTES = { day_gainers: "Les que més pugen", day_losers: "Les que més baixen", most_actives: "Les més negociades" };
  // Precio con separador de miles y dos decimales, al estilo catalán (12.000,00)
  const preu = (n) => Number(n).toLocaleString("ca-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  function fila(nom, detall, p, canvi) {
    const cls = canvi > 0 ? "puja" : canvi < 0 ? "baixa" : "";
    return `<span class="nom">${esc(nom)}${detall ? `<small>${esc(detall)}</small>` : ""}</span>
      <span class="preu">${p === null || p === undefined ? "" : preu(p)}</span>
      <span class="canvi ${cls}">${canvi > 0 ? "+" : ""}${coma(canvi)} %</span>`;
  }

  function pintar(el, b, error) {
    if (ocultarSi(el, !b || !!b.sin_configurar)) return;
    const indexs = (b.indexs || []).map(i => fila(i.nom, "", i.preu, i.canvi_pct)).join("");
    const llistes = (b.moviments || []).map(m => `<div class="mercat-sub">${esc(LLISTES[m.id] || m.id)}</div>
      <div class="mercat">${m.valors.map(v => fila(v.nom, v.simbol, v.preu, v.canvi_pct)).join("")}</div>`).join("");
    const hora = (b.indexs || [])[0] ? ` · ${esc(diaHora(b.indexs[0].hora))}` : "";
    el.innerHTML = `<h3>📈 Borsa${hora}</h3>
      ${indexs ? `<div class="mercat">${indexs}</div>` : ""}${llistes}
      ${error ? `<div class="dd-aviso">⚠ Dada desactualitzada: Yahoo Finance no respon</div>` : ""}`;
  }

  Secciones.registrar("borsa", { pintar });
})();
