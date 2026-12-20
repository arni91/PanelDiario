// Agenda (calendarios iCal): hoy o los próximos días. Los eventos llegan con fechas ISO locales.
(() => {
  let verSemana = false;   // mostrar los próximos días además de hoy
  let ultimo = { el: null, datos: null, error: null };

  function etiquetaDia(fecha) {
    if (esHoy(fecha)) return mayus(t("fecha.hoy"));
    if (esManana(fecha)) return mayus(t("fecha.manana"));
    return diaCurt(fecha);
  }

  function pintar(el, a, error) {
    ultimo = { el, datos: a, error };
    const cab = (botones) => `<div class="agenda-cab"><h3>${esc(t("agenda.titulo"))}${spanHace("agenda")}</h3>${botones}
      <button class="mini-btn" data-url="https://calendar.google.com/calendar/r">${esc(t("agenda.abrir"))}</button></div>`;
    const nota = (clave) => `<div class="nota">${esc(t(clave))}</div>`;
    el.style.display = "";
    if (!a) {
      el.innerHTML = cab("") + nota(error ? "agenda.no_responde" : "panel.sin_datos");
      return;
    }
    const botones = `<button class="mini-btn ${verSemana ? "" : "on"}" data-agenda="hoy">${esc(mayus(t("fecha.hoy")))}</button>
                     <button class="mini-btn ${verSemana ? "on" : ""}" data-agenda="semana">${esc(t("agenda.semana"))}</button>`;
    const lista = (a.eventos || []).filter(e => verSemana || esHoy(e.fecha));
    if (!lista.length) {
      el.innerHTML = cab(botones) + nota(verSemana ? "agenda.nada_dias" : "agenda.nada_hoy");
      return;
    }
    let html = "", diaActual = null;
    for (const e of lista) {
      if (verSemana && e.fecha !== diaActual) { diaActual = e.fecha; html += `<div class="dia-cab">${esc(etiquetaDia(e.fecha))}</div>`; }
      const horaFin = horaDe(e.fin);
      const titulo = e.titulo || t("agenda.sin_titulo");
      html += `<div class="ev">
        <div class="h">${esc(e.todo_el_dia ? t("agenda.todo_el_dia") : horaDe(e.inicio))}</div>
        <div><div class="t" title="${esc(titulo)}">${esc(titulo)}</div>
          ${e.lugar || horaFin ? `<div class="l">${horaFin ? esc(t("agenda.hasta", { hora: horaFin })) : ""}${e.lugar && horaFin ? " · " : ""}${
            e.enlace ? `<a data-url="${esc(e.enlace)}" title="${esc(e.enlace)}">${esc(e.lugar)}</a>` : esc(e.lugar)}</div>` : ""}
        </div></div>`;
    }
    el.innerHTML = cab(botones) + html;
  }

  // Botones de hoy / semana: repintan con los últimos datos
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest && ev.target.closest("[data-agenda]");
    if (!b || !ultimo.el) return;
    verSemana = b.dataset.agenda === "semana";
    pintar(ultimo.el, ultimo.datos, ultimo.error);
  });

  // Cabecera plegada: la próxima cita de hoy (hora y título) o que no queda nada
  function resumen(a) {
    const ahora = new Date(ahoraTs() * 1000);
    const hhmm = `${String(ahora.getHours()).padStart(2, "0")}:${String(ahora.getMinutes()).padStart(2, "0")}`;
    const hoy = (a.eventos || []).filter(e => esHoy(e.fecha));
    const siguiente = hoy.filter(e => e.todo_el_dia || horaDe(e.inicio) >= hhmm)
      .sort((x, y) => (x.todo_el_dia ? "" : horaDe(x.inicio)).localeCompare(y.todo_el_dia ? "" : horaDe(y.inicio)))[0];
    if (!siguiente) return t("agenda.resumen_nada");
    const titulo = siguiente.titulo || t("agenda.sin_titulo");
    return siguiente.todo_el_dia ? titulo : `${horaDe(siguiente.inicio)} ${titulo}`;
  }

  Secciones.registrar("agenda", { pintar, resumen });
})();
