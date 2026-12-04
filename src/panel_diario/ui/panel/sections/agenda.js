// Agenda (calendarios iCal): hoy o los próximos días. Los eventos llegan con fechas ISO locales.
(() => {
  let verSemana = false;   // mostrar los próximos días además de hoy
  let ultimo = { el: null, datos: null, error: null };

  function etiquetaDia(fecha) {
    if (esHoy(fecha)) return "Avui";
    if (esManana(fecha)) return "Demà";
    const [, m, d] = fecha.split("-").map(Number);
    return `${diaSemana(fecha)} ${d}/${m}`;
  }

  function pintar(el, a, error) {
    ultimo = { el, datos: a, error };
    const cab = (botones) => `<div class="agenda-cab"><h3>📅 Agenda</h3>${botones}
      <button class="mini-btn" data-url="https://calendar.google.com/calendar/r">Obre Calendar ↗</button></div>`;
    el.style.display = "";
    if (!a) {
      el.innerHTML = cab("") + `<div class="nota">${error ? "Google Calendar no respon ara." : "Encara no hi ha dades."}</div>`;
      return;
    }
    const botones = `<button class="mini-btn ${verSemana ? "" : "on"}" data-agenda="hoy">Avui</button>
                     <button class="mini-btn ${verSemana ? "on" : ""}" data-agenda="semana">Setmana</button>`;
    const lista = (a.eventos || []).filter(e => verSemana || esHoy(e.fecha));
    if (!lista.length) {
      el.innerHTML = cab(botones) + `<div class="nota">${verSemana ? "Res els propers dies." : "Avui no tens res al calendari."}</div>`;
      return;
    }
    let html = "", diaActual = null;
    for (const e of lista) {
      if (verSemana && e.fecha !== diaActual) { diaActual = e.fecha; html += `<div class="dia-cab">${esc(etiquetaDia(e.fecha))}</div>`; }
      const horaFin = horaDe(e.fin);
      html += `<div class="ev">
        <div class="h">${e.todo_el_dia ? "Tot el dia" : esc(horaDe(e.inicio))}</div>
        <div><div class="t" title="${esc(e.titulo || "(sense títol)")}">${esc(e.titulo || "(sense títol)")}</div>
          ${e.lugar || horaFin ? `<div class="l">${horaFin ? "fins a les " + esc(horaFin) : ""}${e.lugar && horaFin ? " · " : ""}${
            e.enlace ? `<a data-url="${esc(e.enlace)}" title="${esc(e.enlace)}">${esc(e.lugar)}</a>` : esc(e.lugar)}</div>` : ""}
        </div></div>`;
    }
    el.innerHTML = cab(botones) + html;
  }

  // Botones Avui / Setmana: repintan con los últimos datos
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest && ev.target.closest("[data-agenda]");
    if (!b || !ultimo.el) return;
    verSemana = b.dataset.agenda === "semana";
    pintar(ultimo.el, ultimo.datos, ultimo.error);
  });

  Secciones.registrar("agenda", { pintar });
})();
