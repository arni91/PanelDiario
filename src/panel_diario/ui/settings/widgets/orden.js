// Orden y visibilidad de las secciones: lista que se ordena arrastrando (drag and drop de
// HTML5, sin librerías) o con las flechas, y una casilla para mostrar u ocultar cada sección.
// Escribe secciones.orden (todas las de tarjeta, en su orden) y secciones.ocultas.
Widgets.registrar("orden", {
  pintar(el, ctx) {
    // Solo las que tienen tarjeta: las caídas salen dentro de su lista
    const ids = ctx.ini.esquema.secciones.filter(s => s.tarjeta !== false).map(s => s.id);
    const guardado = (ctx.valor("secciones.orden") || []).filter(id => ids.includes(id));
    let orden = [...new Set([...guardado, ...ids])];   // las que faltan (nuevas), al final
    let ocultas = new Set(ctx.valor("secciones.ocultas") || []);
    let arrastrada = null;

    const guardar = () => {
      ctx.poner("secciones.orden", [...orden]);
      ctx.poner("secciones.ocultas", orden.filter(id => ocultas.has(id)));
    };
    const mover = (de, a) => {
      if (a < 0 || a >= orden.length || de === a) return;
      const [id] = orden.splice(de, 1);
      orden.splice(a, 0, id);
      guardar(); pintar();
    };

    function pintar() {
      el.innerHTML = `<div class="orden">${orden.map((id, i) => `
        <div class="opcion" draggable="true" data-i="${i}">
          <span class="asa" aria-hidden="true"></span>
          <input type="checkbox" data-ver="${esc(id)}" ${ocultas.has(id) ? "" : "checked"} title="${esc(t("ajustes.orden.mostrar"))}">
          <b style="flex:1">${esc(mayus(t("seccion." + id)))}</b>
          <button class="btn mini" data-arriba="${i}" title="${esc(t("ajustes.orden.subir"))}" ${i === 0 ? "disabled" : ""}>↑</button>
          <button class="btn mini" data-abajo="${i}" title="${esc(t("ajustes.orden.bajar"))}" ${i === orden.length - 1 ? "disabled" : ""}>↓</button>
        </div>`).join("")}</div>`;
      el.querySelectorAll("[data-ver]").forEach(x => x.onchange = () => {
        if (x.checked) ocultas.delete(x.dataset.ver); else ocultas.add(x.dataset.ver);
        guardar();
      });
      el.querySelectorAll("[data-arriba]").forEach(b => b.onclick = () => mover(Number(b.dataset.arriba), Number(b.dataset.arriba) - 1));
      el.querySelectorAll("[data-abajo]").forEach(b => b.onclick = () => mover(Number(b.dataset.abajo), Number(b.dataset.abajo) + 1));
      el.querySelectorAll("[draggable]").forEach(fila => {
        fila.ondragstart = (ev) => { arrastrada = Number(fila.dataset.i); fila.classList.add("arrastrando"); ev.dataTransfer.effectAllowed = "move"; };
        fila.ondragend = () => { fila.classList.remove("arrastrando"); arrastrada = null; };
        fila.ondragover = (ev) => { ev.preventDefault(); fila.classList.add("encima"); };
        fila.ondragleave = () => fila.classList.remove("encima");
        fila.ondrop = (ev) => {
          ev.preventDefault();
          fila.classList.remove("encima");
          if (arrastrada !== null) mover(arrastrada, Number(fila.dataset.i));
        };
      });
    }
    pintar();
  },
});
