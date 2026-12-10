// Iconos propios en SVG: rejilla de 24, solo trazo en currentColor (del color del
// texto), sin relleno ni peticiones de fuera; grosor y remates, de la clase .icono de tema.css.
// Los ids son los de sources/tiempo.py (datos neutros); uno desconocido sale como nuboso, nunca un hueco.
const Iconos = (() => {
  // Nube base y sus variantes: a media altura sola, más arriba con lluvia debajo, pequeña tras el sol
  const NUBE = "M6.5 18H17.5A4 4 0 0 0 16.98 10.03A5 5 0 0 0 7.03 11.04A3.5 3.5 0 0 0 6.5 18Z";
  const NUBE_ALTA = "M6.5 15H17.5A4 4 0 0 0 16.98 7.03A5 5 0 0 0 7.03 8.04A3.5 3.5 0 0 0 6.5 15Z";
  const NUBE_PEQ = "M10.2 19H19A3.2 3.2 0 0 0 18.58 12.63A4 4 0 0 0 10.62 13.43A2.8 2.8 0 0 0 10.2 19Z";
  // Sol que asoma tras la nube pequeña: solo el arco y los rayos que quedan a la vista
  const SOL_TRAS = "M9.87 11.72A3.5 3.5 0 1 1 11.98 8.84" +
    "M4.54 12.46L3.55 13.45M2.9 8.5H1.5M4.54 4.54L3.55 3.55M8.5 2.9V1.5M12.46 4.54L13.45 3.55";
  const RAYOS = "M12 2.5V4.5M12 19.5V21.5M2.5 12H4.5M19.5 12H21.5" +
    "M5.3 5.3L6.7 6.7M17.3 17.3L18.7 18.7M5.3 18.7L6.7 17.3M17.3 6.7L18.7 5.3";
  const LUNA = "M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79Z";
  const LUNA_PEQ = "M11.5 7.9A4.5 4.5 0 1 1 6.6 3 3.5 3.5 0 0 0 11.5 7.9Z";
  const copo = (x, y) => `M${x} ${y - 1.5}V${y + 1.5}M${x - 1.3} ${y - 0.75}L${x + 1.3} ${y + 0.75}` +
    `M${x - 1.3} ${y + 0.75}L${x + 1.3} ${y - 0.75}`;

  const p = (d) => `<path d="${d}"/>`;
  const DIBUJOS = {
    sol: `<circle cx="12" cy="12" r="4"/>` + p(RAYOS),
    luna: p(LUNA),
    poco_nuboso: p(SOL_TRAS) + p(NUBE_PEQ),
    poco_nuboso_noche: p(LUNA_PEQ) + p(NUBE_PEQ),
    nuboso: p(NUBE),
    niebla: p("M5 7H19M3 11H21M4 15H20M7 19H17"),
    llovizna: p(NUBE_ALTA) + p("M8 18.5V19M12 19.5V20M16 18.5V19M10 21.5V22M14 21.5V22"),
    lluvia: p(NUBE_ALTA) + p("M8.5 17.5L7.5 20.5M12.5 17.5L11.5 20.5M16.5 17.5L15.5 20.5"),
    chubascos: p(NUBE_ALTA) + p("M8 17.5L6.5 22M12 17.5L10.5 22M16 17.5L14.5 22M10 17.5L9.6 18.7M14 17.5L13.6 18.7"),
    tormenta: p(NUBE_ALTA) + p("M13 15.5L10.5 19H13.5L11 22.5"),
    nieve: p(NUBE_ALTA) + p(copo(8, 19) + copo(12, 21) + copo(16, 19)),
    viento: p("M3 9H14A3 3 0 1 0 11 6M3 15H17A3 3 0 1 1 14 18M3 12H8"),
    gota: p("M12 3.5C9 7.5 6.5 10.5 6.5 13.5A5.5 5.5 0 0 0 17.5 13.5C17.5 10.5 15 7.5 12 3.5Z"),
    salida_sol: p("M3 18H21M7 18A5 5 0 0 1 17 18M12 3V9M9.5 5.5L12 3L14.5 5.5M4.6 13.2L5.9 14M19.4 13.2L18.1 14"),
  };
  const GENERICO = "nuboso";

  // SVG en línea de un id (atributo aria-hidden: el texto de al lado ya dice lo que es)
  function svg(id) {
    const dibujo = Object.hasOwn(DIBUJOS, id) ? DIBUJOS[id] : DIBUJOS[GENERICO];
    return `<svg class="icono" viewBox="0 0 24 24" aria-hidden="true">${dibujo}</svg>`;
  }

  return { svg, IDS: Object.keys(DIBUJOS), GENERICO };
})();
