// Cabeceras de las secciones plegables: el resumen de una línea que deja el pintor, el manejo con
// teclado (Tab, Enter, Espacio) y el estado abierto/cerrado para lectores de pantalla. Trabaja sobre
// la <section> y no toca variables globales, para poder probarse con elementos de mentira.
const Cabeceras = {
  // Resumen de una línea en la cabecera plegada: lo calcula el pintor (resumen(datos)), si lo tiene.
  resumen(card, def, datos) {
    const titulo = card.querySelector("h3");
    if (!titulo || !def || !def.resumen) return;
    let texto = "";
    try { texto = (datos && def.resumen(datos)) || ""; } catch (ex) { console.error(`Resum ${card.id}:`, ex); }
    let el = titulo.querySelector(".resumen");
    if (!texto) { if (el) el.remove(); return; }
    if (!el) {
      el = document.createElement("span");
      el.className = "resumen";
      titulo.insertBefore(el, titulo.querySelector(".hace"));   // antes de «fa X min»; sin él, al final
    }
    if (el.textContent !== texto) el.textContent = texto;
  },

  // La cabecera es un botón para teclado y lector de pantalla, y dice si está abierta
  preparar(card) {
    const cab = card.firstElementChild;
    if (!cab || cab.matches("button, a")) return;
    cab.tabIndex = 0;
    cab.setAttribute("role", "button");
    cab.setAttribute("aria-expanded", String(!card.classList.contains("plegada")));
  },

  // Enter o Espacio sobre una cabecera enfocada la pliega o despliega (alternar(elemento)); sobre un
  // titular o plan enfocado, lo abre como el clic. Devuelve true si la tecla era para esto.
  tecla(ev, alternar) {
    if (ev.key !== "Enter" && ev.key !== " ") return false;
    const cab = ev.target.closest && ev.target.closest("[role=button][aria-expanded]");
    if (cab && cab === ev.target) { ev.preventDefault(); alternar(cab); return true; }
    const link = ev.target.closest && ev.target.closest("[data-url][tabindex]");
    if (link && link === ev.target) { ev.preventDefault(); link.click(); return true; }
    return false;
  },

  // Agenda y Planes repintan su tarjeta entera al pulsar sus botones, sin pasar por cargar(): al
  // cambiar sus hijos directos se vuelve a poner lo de la cabecera (aplicar es idempotente: solo
  // toca atributos y el interior del título, así que no se llama a sí misma).
  vigilar(card, aplicar) {
    if (card.__vigilada) return;
    card.__vigilada = true;
    new MutationObserver(() => aplicar()).observe(card, { childList: true });
  },
};
window.Cabeceras = Cabeceras;
