// Editor de niveles de caídas: «si cae X % → aporta Y % de más» o «toda la reserva». Lo usa cada
// valor seguido (widgets/seguidos.js). Python los limpia al guardar (caídas negativas, ordenadas).
const Niveles = (() => {
  const POR_DEFECTO = [{ caida: -10, extra_pct: 50 }, { caida: -20, extra_pct: 100 },
    { caida: -30, extra_pct: 200 }, { caida: -40, toda_la_reserva: true }];

  // Pinta en `el` los niveles `lista` (o los de por defecto) y llama a alCambiar con la lista nueva
  function editor(el, lista, alCambiar) {
    const niveles = (lista && lista.length ? lista : POR_DEFECTO).map(n => ({ ...n }));
    const guardar = () => alCambiar(niveles.map(n => ({ ...n })));

    function pintar() {
      el.innerHTML = `<div class="niveles">
        <small class="nota">${esc(t("ajustes.niveles.caida"))}</small><small class="nota">${esc(t("ajustes.niveles.extra"))}</small>
        <small class="nota">${esc(t("ajustes.niveles.reserva"))}</small><span></span>
        ${niveles.map((n, i) => `
          <input type="number" data-caida="${i}" value="${esc(Math.abs(n.caida))}" min="1" max="99">
          <input type="number" data-extra="${i}" value="${esc(n.extra_pct ?? "")}" min="0" max="1000" ${n.toda_la_reserva ? "disabled" : ""}>
          <input type="checkbox" data-reserva="${i}" ${n.toda_la_reserva ? "checked" : ""}>
          <button class="btn mini" data-quitar="${i}">${esc(t("ajustes.boton.quitar"))}</button>`).join("")}
        </div>
        <button class="btn mini" data-anadir style="margin-top:6px">${esc(t("ajustes.niveles.anadir"))}</button>`;
      el.querySelectorAll("[data-caida]").forEach(x => x.oninput = () => {
        niveles[Number(x.dataset.caida)].caida = -Math.abs(Number(x.value)); guardar();
      });
      el.querySelectorAll("[data-extra]").forEach(x => x.oninput = () => {
        niveles[Number(x.dataset.extra)].extra_pct = Number(x.value); guardar();
      });
      el.querySelectorAll("[data-reserva]").forEach(x => x.onchange = () => {
        const n = niveles[Number(x.dataset.reserva)];
        if (x.checked) { n.toda_la_reserva = true; delete n.extra_pct; } else { delete n.toda_la_reserva; n.extra_pct = 100; }
        guardar(); pintar();
      });
      el.querySelectorAll("[data-quitar]").forEach(x => x.onclick = () => {
        niveles.splice(Number(x.dataset.quitar), 1); guardar(); pintar();
      });
      el.querySelector("[data-anadir]").onclick = () => {
        const ultima = niveles.length ? niveles[niveles.length - 1].caida : 0;
        niveles.push({ caida: Math.max(-90, ultima - 10), extra_pct: 100 }); guardar(); pintar();
      };
    }
    pintar();
  }

  return { editor, POR_DEFECTO };
})();
