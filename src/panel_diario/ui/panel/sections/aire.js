// Calidad del aire (índice europeo) y polen de hoy. Llegan tramos e ids: los nombres, aquí.
(() => {
  // Un color por tramo del índice europeo (0 = bona): la escala de niveles de tema.css
  const COLORES = ["var(--nivel-1)", "var(--nivel-2)", "var(--nivel-3)", "var(--nivel-4)", "var(--nivel-5)", "var(--nivel-6)"];
  const nombre = (prefijo, id) => (t.existe(prefijo + id) ? t(prefijo + id) : String(id));

  function pintar(el, a, error) {
    if (ocultarSi(el, !a || !!a.sin_configurar)) return;
    const pollen = a.pollen.length
      ? a.pollen.map(p => `${esc(nombre("aire.tipo.", p.id))} <b>${esc(nombre("aire.pollen_nivel.", p.nivell))}</b>
          <span class="muted">(${esc(t("aire.granos", { n: fmtNum(p.valor, 0) }))})</span>`).join(" · ")
      : `<span class="muted">${esc(t("aire.nada"))}</span>`;
    el.innerHTML = `<h3>${esc(t("aire.titulo"))}</h3>
      <div class="aire-fila"><span class="punt" style="background:${COLORES[a.nivell] || COLORES[0]}"></span>
        ${esc(t("aire.calidad"))}: <b>${esc(nombre("aire.nivel.", a.nivell))}</b>
        <span class="muted">(${esc(t("aire.indice", { n: a.ica }))})</span></div>
      <div class="aire-fila">${esc(t("aire.pollen"))}: ${pollen}</div>
      ${error ? avisoViejo("Open-Meteo") : ""}`;
  }

  Secciones.registrar("aire", { pintar });
})();
