// Borsa: índices con la variación del día y listas de valores del día (llegan por su id).
(() => {
  // Los índices con nombre propio llegan tal cual; los genéricos (oro, euro/dólar...) se traducen
  const nombreIndice = (i) => (t.existe("borsa.indice." + i.simbol) ? t("borsa.indice." + i.simbol) : i.nom);
  const lista = (id) => (t.existe("borsa.lista." + id) ? t("borsa.lista." + id) : id);

  function fila(nom, detall, p, canvi) {
    const cls = canvi > 0 ? "puja" : canvi < 0 ? "baixa" : "";
    return `<span class="nom">${esc(nom)}${detall ? `<small>${esc(detall)}</small>` : ""}</span>
      <span class="preu">${p === null || p === undefined ? "" : fmtNum(p)}</span>
      <span class="canvi ${cls}">${canvi > 0 ? "+" : ""}${fmtNum(canvi)} %</span>`;
  }

  function pintar(el, b, error) {
    if (ocultarSi(el, !b || !!b.sin_configurar)) return;
    const indexs = (b.indexs || []).map(i => fila(nombreIndice(i), "", i.preu, i.canvi_pct)).join("");
    const llistes = (b.moviments || []).map(m => `<div class="mercat-sub">${esc(lista(m.id))}</div>
      <div class="mercat">${m.valors.map(v => fila(v.nom, v.simbol, v.preu, v.canvi_pct)).join("")}</div>`).join("");
    const hora = (b.indexs || [])[0] ? ` · ${esc(diaHora(b.indexs[0].hora))}` : "";
    el.innerHTML = `<h3>📈 ${esc(t("borsa.titulo"))}${hora}</h3>
      ${indexs ? `<div class="mercat">${indexs}</div>` : ""}${llistes}
      ${error ? avisoViejo("Yahoo Finance") : ""}`;
  }

  Secciones.registrar("borsa", { pintar });
})();
