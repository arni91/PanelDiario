// Avisos meteorológicos: el título se compone con el tipo y el nivel del aviso (MeteoAlarm no los
// publica en catalán); el detalle es la descripción original en el idioma más cercano.
(() => {
  const TIPOS = {
    1: "vent", 2: "neu i gel", 3: "tempestes", 4: "boira", 5: "calor", 6: "fred", 7: "fenòmens costaners",
    8: "risc d'incendi", 9: "allaus", 10: "pluja", 12: "inundacions", 13: "pluja i inundacions",
  };
  const NIVELL = { amarillo: "groc", naranja: "taronja", rojo: "vermell" };
  const IDIOMA = "ca";
  const CERCANOS = { ca: ["es", "en"], es: ["es", "en"], en: ["en", "es"] };

  // El texto en el idioma disponible más cercano al del panel; si no, el primero que haya
  function cercano(textos) {
    textos = textos || {};
    for (const l of CERCANOS[IDIOMA] || []) if (textos[l]) return textos[l];
    return Object.values(textos)[0] || "";
  }

  function titulo(a) {
    const nivell = NIVELL[a.nivel] || a.nivel;
    if (TIPOS[a.tipo]) return `Avís ${nivell} per ${TIPOS[a.tipo]}`;
    const ev = cercano(a.evento);
    return ev ? `Avís ${nivell}: ${ev}` : `Avís ${nivell}`;
  }

  function cuandoTexto(iso) {
    if (!iso) return "";
    const dia = esHoy(iso) ? "avui" : esManana(iso) ? "demà" : diaSemana(iso);
    return `${dia} ${horaDe(iso)}`;
  }

  function pintar(el, avisos) {
    if (!avisos || !avisos.length) { el.innerHTML = ""; el.style.display = "none"; return; }
    // Plegable como las demás secciones: la cabecera dice cuántos hay aunque esté plegada
    el.innerHTML = `<h3>⚠️ Avisos meteorològics (${avisos.length})</h3><div class="avisos-lista">` + avisos.map(a => {
      const cuando = a.futuro ? "des de " + cuandoTexto(a.inicio) : a.fin ? "fins " + cuandoTexto(a.fin) : "";
      const detalle = cercano(a.descripcion);
      return `<div class="aviso ${esc(a.nivel)}">⚠️ ${esc(titulo(a))} · ${esc(a.zona)}${cuando ? " · " + esc(cuando) : ""}
        ${detalle ? `<div class="aviso-detalle">${esc(detalle)}</div>` : ""}</div>`;
    }).join("") + "</div>";
    el.style.display = "";
  }

  Secciones.registrar("avisos", { pintar });
})();
