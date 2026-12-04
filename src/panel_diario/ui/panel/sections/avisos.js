// Avisos meteorológicos: el título se compone en el idioma elegido con el tipo y el nivel del aviso
// (RF-19); el detalle es la descripción original en el idioma más cercano (RF-20).
(() => {
  // Idiomas de MeteoAlarm por orden de preferencia para cada idioma del panel (para España publica
  // castellano e inglés, sin catalán)
  const CERCANOS = { ca: ["es", "en"], es: ["es", "en"], en: ["en", "es"] };

  // El texto en el idioma disponible más cercano al del panel; si no, el primero que haya
  function cercano(textos) {
    textos = textos || {};
    for (const l of CERCANOS[I18n.idioma] || []) if (textos[l]) return textos[l];
    return Object.values(textos)[0] || "";
  }

  function titulo(a) {
    const nivel = t.existe("avisos.nivel." + a.nivel) ? t("avisos.nivel." + a.nivel) : a.nivel;
    if (t.existe("avisos.tipo." + a.tipo)) return mayus(t("avisos.con_tipo", { nivel, tipo: t("avisos.tipo." + a.tipo) }));
    // Tipo desconocido (RF-21) o sin detalle (RF-22): el evento original
    const evento = cercano(a.evento);
    return mayus(evento ? t("avisos.con_evento", { nivel, evento }) : t("avisos.solo_nivel", { nivel }));
  }

  function pintar(el, avisos) {
    if (!avisos || !avisos.length) { el.innerHTML = ""; el.style.display = "none"; return; }
    // Plegable como las demás secciones: la cabecera dice cuántos hay aunque esté plegada
    el.innerHTML = `<h3>⚠️ ${esc(t("avisos.titulo", { n: avisos.length }))}</h3><div class="avisos-lista">` + avisos.map(a => {
      const cuando = a.futuro ? t("avisos.desde", { cuando: cuandoTexto(a.inicio) })
        : a.fin ? t("avisos.hasta", { cuando: cuandoTexto(a.fin) }) : "";
      const detalle = cercano(a.descripcion);
      return `<div class="aviso ${esc(a.nivel)}">⚠️ ${esc(titulo(a))} · ${esc(a.zona)}${cuando ? " · " + esc(cuando) : ""}
        ${detalle ? `<div class="aviso-detalle">${esc(detalle)}</div>` : ""}</div>`;
    }).join("") + "</div>";
    el.style.display = "";
  }

  Secciones.registrar("avisos", { pintar });
})();
