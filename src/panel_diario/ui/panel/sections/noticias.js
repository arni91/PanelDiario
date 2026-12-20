// Noticias: pestañas de config.json (D.pestanas: id, nombre y, si mira más atrás, "filtro_periodo"
// con botones de esta semana / este mes) y los titulares de la pestaña abierta.
(() => {
  let pestana = null;   // id de la pestaña abierta; null = la primera
  let periodo = 7;
  let ultimo = { el: null, datos: null };

  const pestanas = () => (D && D.pestanas) || [];
  const actual = () => pestanas().find(p => p.id === pestana) || pestanas()[0] || null;
  // El nombre que le puso el usuario o, si no tiene, el del catálogo en el idioma elegido
  const nombrePestana = (p) => p.nombre || (t.existe("pestanas." + p.id) ? t("pestanas." + p.id) : p.id);

  // El tema lo escribe config.json: los del catálogo («Oficial», en las fuentes de IA) se traducen;
  // los propios del usuario (búsquedas de Cultura) van tal cual
  const tema = (x) => (t.existe("noticias.tema." + x) ? t("noticias.tema." + x) : x);

  function titular(n, conPeriodo, leidos) {
    // Una etiqueta por medio que lo publica (el del titular primero)
    const medios = [n.medio, ...(n.otros_medios || [])];
    // En las pestañas con periodo se muestra también el resumen de la fuente (dónde, cuándo, de qué va)
    const resumen = (conPeriodo ? n.resumen : "") || "";
    return `<div class="noti ${leidos.has(n.enlace) ? "leida" : ""}" data-url="${esc(n.enlace)}" tabindex="0" role="link"
              title="${esc(medios.join("\n"))}">
      <div class="tit">${esc(n.titulo)}</div>
      ${resumen ? `<div class="resum">${esc(resumen)}</div>` : ""}
      <div class="meta">
        ${medios.slice(0, 3).map(m => `<span class="etiqueta"><span class="medio">${esc(m)}</span></span>`).join("")}
        ${medios.length > 3 ? `<span class="chip">+${medios.length - 3}</span>` : ""}
        <span>${hace(n.ts)}</span>
        ${n.tema ? `<span class="chip tema">${esc(tema(n.tema))}</span>` : ""}
      </div>
    </div>`;
  }

  function lista(datos) {
    const p = actual();
    let items = (p && (datos || {})[p.id]) || [];
    // Las pestañas con "filtro_periodo" miran un mes atrás: se pueden filtrar por semana o mes
    const conPeriodo = !!(p && p.filtro_periodo);
    const botones = conPeriodo
      ? `<button class="mini-btn ${periodo === 7 ? "on" : ""}" data-periodo="7">${esc(t("noticias.semana"))}</button>
         <button class="mini-btn ${periodo === 30 ? "on" : ""}" data-periodo="30">${esc(t("noticias.mes"))}</button>`
      : "";
    if (conPeriodo) {
      // Filtra por fecha de publicación de la noticia (no es la fecha del evento)
      const limite = ahoraTs() - periodo * 86400;
      items = items.filter(n => !n.ts || n.ts >= limite);
    }
    const leidos = new Set((D && D.leidos) || []);
    const cuerpo = items.length
      ? items.map(n => titular(n, conPeriodo, leidos)).join("")
      : `<div class="vacio">${esc(t(conPeriodo ? "noticias.nada_periodo" : "noticias.nada"))}</div>`;
    return `<div class="periodo">${botones}</div><div class="lista">${cuerpo}</div>`;
  }

  function pintar(el, datos) {
    if (ocultarSi(el, !!(datos && datos.sin_configurar))) return;
    ultimo = { el, datos };
    const p = actual();
    const tabs = pestanas().map(x =>
      `<button class="tab ${x === p ? "on" : ""}" data-tab="${esc(x.id)}">${esc(nombrePestana(x))}</button>`).join("");
    el.innerHTML = `<h3>${esc(t("noticias.titulo"))}${spanHace("noticias")}</h3><nav class="tabs">${tabs}</nav>${lista(datos)}`;
    if (!el.dataset.escucha) {
      el.dataset.escucha = "1";
      el.addEventListener("click", alClic);
    }
  }

  function alClic(ev) {
    const boton = ev.target.closest("[data-periodo]");
    const tab = ev.target.closest("[data-tab]");
    if (!boton && !tab) return;
    if (boton) periodo = Number(boton.dataset.periodo);
    if (tab) pestana = tab.dataset.tab;
    pintar(ultimo.el, ultimo.datos);
    if (tab) ultimo.el.querySelector(".lista").scrollIntoView({ block: "nearest" });
  }

  Secciones.registrar("noticias", { pintar });
})();
