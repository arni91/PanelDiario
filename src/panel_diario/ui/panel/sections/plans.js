// Planes de los próximos días cerca de casa. Fechas ISO e ids de interés: los textos, aquí.
(() => {
  let verTot = false;   // toda la agenda; si no, solo lo que coincide con los interesos
  let ultimo = { el: null, datos: null, error: null };

  const interes = (id) => (t.existe("plans.interes." + id) ? t("plans.interes." + id) : id);

  // "dv 13/11", "fins dg 22/11" (ya empezado) o, si empieza más adelante, "dv 13/11" y debajo
  // "fins dg 22/11": en una línea no cabe en la columna de 104 px y pisaba el título. HTML ya escapado.
  function quan(x) {
    if (x.inicio === x.fin) return esc(diaCurt(x.inicio));
    const hasta = esc(t("plans.hasta", { dia: diaCurt(x.fin) }));
    if (x.inicio <= hoyISO()) return hasta;
    return `<div>${esc(diaCurt(x.inicio))}</div><div>${hasta}</div>`;
  }

  function pintar(el, p, error) {
    ultimo = { el, datos: p, error };
    if (ocultarSi(el, !p || !!p.sin_configurar)) return;
    // Sin interesos que coincidan, «para ti» estaría vacío: se enseña toda la agenda
    const tot = verTot || !p.per_a_tu.length;
    const botones = p.per_a_tu.length
      ? `<button class="mini-btn ${tot ? "" : "on"}" data-plans="per">${esc(t("plans.para_ti"))}</button>
         <button class="mini-btn ${tot ? "on" : ""}" data-plans="tot">${esc(t("plans.todo"))}</button>` : "";
    const lista = tot ? p.tot : p.per_a_tu;
    const chips = (x) => [...(x.interessos || []).map(interes), ...(x.paraules || [])];
    const filas = lista.length ? lista.map(x => `<div class="ev plan" data-url="${esc(x.enllac)}" tabindex="0" role="link" title="${esc(x.enllac)}">
        <div class="h">${quan(x)}</div>
        <div><div class="t">${esc(x.titol)}</div>
          <div class="l">${esc(x.lloc)} · ${x.km} km${x.gratuit ? " · " + esc(t("plans.gratis")) : ""}</div>
          ${chips(x).length ? `<div class="meta">${chips(x).map(i => `<span class="chip tema">${esc(i)}</span>`).join("")}</div>` : ""}
        </div></div>`).join("")
      : `<div class="nota">${esc(t("plans.ninguno", { km: fmtNum(p.radi_km, 0), dias: p.dies }))}</div>`;
    el.innerHTML = `<div class="agenda-cab"><h3>${esc(t("plans.titulo"))} <span class="plegar-n">${lista.length}</span>${spanHace("plans")}</h3>${botones}</div>
      <div>${filas}</div>
      ${error ? avisoViejo(t("plans.fuente")) : ""}`;
  }

  // Botones para ti / todo: repintan con los últimos datos
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest && ev.target.closest("[data-plans]");
    if (!b || !ultimo.el) return;
    verTot = b.dataset.plans === "tot";
    pintar(ultimo.el, ultimo.datos, ultimo.error);
  });

  Secciones.registrar("plans", { pintar });
})();
