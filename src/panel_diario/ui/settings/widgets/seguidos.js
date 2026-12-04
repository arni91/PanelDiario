// Valores seguidos del seguimiento de caídas (spec 003, RF-19): los de las cuatro listas tal como
// están en la ventana, con una casilla para seguirlos y, en los seguidos, sus niveles. Un seguido
// que ya no está en ninguna lista se avisa: al guardar deja de seguirse (Python lo quita).
Widgets.registrar("seguidos", {
  pintar(el, ctx) {
    const ruta = ctx.campo.ruta;
    const LISTAS = ["indices", "acciones", "etf", "cripto"];
    const m = ctx.memoria;

    function pintar() {
      const seguidos = (ctx.valor(ruta) || []).map(s => ({ ...s }));
      const enListas = [];
      for (const l of LISTAS) {
        for (const v of ctx.valor(l + ".valores") || []) {
          if (v.simbolo && !enListas.some(x => x.simbolo === v.simbolo)) enListas.push({ ...v, lista: l });
        }
      }
      const catalogo = (s) => Object.values(ctx.ini.mercados || {}).flat().find(c => c.simbolo === s);
      const nombre = (v) => {
        const c = catalogo(v.simbolo);
        return v.nombre || (c ? (c.clave ? t(c.clave) : c.nombre) : v.simbolo);
      };
      const perdidos = seguidos.filter(s => !enListas.some(v => v.simbolo === s.simbolo));
      // Primero los seguidos, en el orden en que se marcaron (RF-20); después el resto
      const orden = [
        ...seguidos.map(s => enListas.find(v => v.simbolo === s.simbolo)).filter(Boolean),
        ...enListas.filter(v => !seguidos.some(s => s.simbolo === v.simbolo)),
      ];
      el.innerHTML = (orden.length ? orden.map((v, i) => {
        const seguido = seguidos.some(s => s.simbolo === v.simbolo);
        return `<label class="opcion${seguido ? " on" : ""}"><input type="checkbox" data-seguir="${esc(v.simbolo)}" ${seguido ? "checked" : ""}>
          <b>${esc(nombre(v))}</b><small>${esc(v.simbolo)} · ${esc(t("mercados.titulo." + v.lista))}</small></label>
          ${seguido ? `<div class="seguido-niveles" data-niveles="${i}" data-simbolo="${esc(v.simbolo)}"></div>` : ""}`;
      }).join("") : `<div class="nota">${esc(t("ajustes.seguidos.vacia"))}</div>`)
        + perdidos.map(s => `<div class="mensaje error">${esc(t("ajustes.seguidos.se_pierde", { simbolo: s.simbolo }))}</div>`).join("");

      el.querySelectorAll("[data-seguir]").forEach(x => x.onchange = () => {
        const actuales = (ctx.valor(ruta) || []).filter(s => s.simbolo !== x.dataset.seguir);
        ctx.poner(ruta, x.checked ? [...actuales, { simbolo: x.dataset.seguir }] : actuales);
        pintar();
      });
      el.querySelectorAll("[data-niveles]").forEach(caja => {
        const simbolo = caja.dataset.simbolo;
        const s = seguidos.find(x => x.simbolo === simbolo);
        Niveles.editor(caja, s.niveles, (niveles) => {
          ctx.poner(ruta, (ctx.valor(ruta) || []).map(x => (x.simbolo === simbolo ? { ...x, niveles } : x)));
        });
      });
    }

    // Repinta cuando cambian las listas (widgets/valores.js), si sigue en pantalla
    if (m.oyente) document.removeEventListener("mercados:valores", m.oyente);
    m.oyente = () => { if (el.isConnected) pintar(); };
    document.addEventListener("mercados:valores", m.oyente);
    pintar();
  },
});
