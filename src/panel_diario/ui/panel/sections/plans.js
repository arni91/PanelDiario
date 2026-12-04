// Planes de los próximos días cerca de casa. Fechas ISO e ids de interés: los textos, aquí.
(() => {
  const INTERESSOS = {
    lgtbi: "LGTBIQ+", electronica: "Música electrònica", performance: "Performance", drag: "Drag i cabaret",
    feminisme: "Feminisme", reivindicatiu: "Reivindicatiu", underground: "Underground i experimental",
    art_contemporani: "Art contemporani",
  };
  let verTot = false;   // toda la agenda; si no, solo lo que coincide con los interesos
  let ultimo = { el: null, datos: null, error: null };

  function diaCurt(fecha) {
    const [, m, d] = fecha.split("-").map(Number);
    return `${diaSemana(fecha)} ${d}/${m}`;
  }

  // "dv 13/11", "fins dg 22/11" (ya empezado) o "dv 13/11 – dg 22/11"
  function quan(x) {
    if (x.inicio === x.fin) return diaCurt(x.inicio);
    if (x.inicio <= hoyISO()) return "fins " + diaCurt(x.fin);
    return `${diaCurt(x.inicio)} – ${diaCurt(x.fin)}`;
  }

  function pintar(el, p, error) {
    ultimo = { el, datos: p, error };
    if (ocultarSi(el, !p || !!p.sin_configurar)) return;
    // Sin interesos que coincidan, «Per a tu» estaría vacío: se enseña toda la agenda
    const tot = verTot || !p.per_a_tu.length;
    const botones = p.per_a_tu.length
      ? `<button class="mini-btn ${tot ? "" : "on"}" data-plans="per">Per a tu</button>
         <button class="mini-btn ${tot ? "on" : ""}" data-plans="tot">Tot</button>` : "";
    const lista = tot ? p.tot : p.per_a_tu;
    const chips = (x) => [...(x.interessos || []).map(i => INTERESSOS[i] || i), ...(x.paraules || [])];
    const filas = lista.length ? lista.map(x => `<div class="ev plan" data-url="${esc(x.enllac)}" title="${esc(x.enllac)}">
        <div class="h">${esc(quan(x))}</div>
        <div><div class="t">${esc(x.titol)}</div>
          <div class="l">${esc(x.lloc)} · ${x.km} km${x.gratuit ? " · gratuït" : ""}</div>
          ${chips(x).length ? `<div class="meta">${chips(x).map(i => `<span class="chip tema">${esc(i)}</span>`).join("")}</div>` : ""}
        </div></div>`).join("")
      : `<div class="nota">No hi ha plans a menys de ${coma(p.radi_km, 0)} km els propers ${p.dies} dies.</div>`;
    el.innerHTML = `<div class="agenda-cab"><h3>🎭 Plans a prop <span class="plegar-n">${lista.length}</span></h3>${botones}</div>
      <div>${filas}</div>
      ${error ? `<div class="dd-aviso">⚠ Dada desactualitzada: l'Agenda Cultural no respon</div>` : ""}`;
  }

  // Botones Per a tu / Tot: repintan con los últimos datos
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest && ev.target.closest("[data-plans]");
    if (!b || !ultimo.el) return;
    verTot = b.dataset.plans === "tot";
    pintar(ultimo.el, ultimo.datos, ultimo.error);
  });

  Secciones.registrar("plans", { pintar });
})();
