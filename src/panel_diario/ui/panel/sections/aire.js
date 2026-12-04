// Calidad del aire (índice europeo) y polen de hoy. Llegan tramos e ids: los nombres, aquí.
(() => {
  const QUALITAT = ["Bona", "Acceptable", "Moderada", "Dolenta", "Molt dolenta", "Extremadament dolenta"];
  const COLORES = ["var(--up)", "#8bd17c", "#f2c94c", "#f2994a", "#eb5757", "#a33ea1"];
  const POLLEN = {
    grass_pollen: "Gramínies", olive_pollen: "Olivera", birch_pollen: "Bedoll", alder_pollen: "Vern",
    mugwort_pollen: "Artemísia", ragweed_pollen: "Ambròsia",
  };
  const NIVELL_POLLEN = ["", "baix", "moderat", "alt"];

  function pintar(el, a, error) {
    if (ocultarSi(el, !a || !!a.sin_configurar)) return;
    const pollen = a.pollen.length
      ? a.pollen.map(p => `${esc(POLLEN[p.id] || p.id)} <b>${esc(NIVELL_POLLEN[p.nivell] || "")}</b> <span class="muted">(${coma(p.valor, 0)} grans/m³)</span>`).join(" · ")
      : `<span class="muted">res destacable avui</span>`;
    el.innerHTML = `<h3>🌿 Aire i pol·len</h3>
      <div class="aire-fila"><span class="punt" style="background:${COLORES[a.nivell] || COLORES[0]}"></span>
        Qualitat de l'aire: <b>${esc(QUALITAT[a.nivell] || "—")}</b> <span class="muted">(índex ${a.ica})</span></div>
      <div class="aire-fila">Pol·len: ${pollen}</div>
      ${error ? `<div class="dd-aviso">⚠ Dada desactualitzada: Open-Meteo no respon</div>` : ""}`;
  }

  Secciones.registrar("aire", { pintar });
})();
