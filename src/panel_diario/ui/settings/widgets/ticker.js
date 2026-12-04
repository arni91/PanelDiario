// ETF o acción del seguimiento de caídas (Mercados): ninguno, uno de los habituales o «Un altre…»
// con su símbolo de Yahoo Finance, que se comprueba. Escribe drawdown.ticker y drawdown.nombre.
Widgets.registrar("ticker", {
  pintar(el, ctx) {
    const actual = ctx.valor("drawdown.ticker") || "";
    const enLista = ctx.ini.etfs.some(e => e.ticker === actual);
    const OTRO = "*";
    el.innerHTML = `
      <div class="fila"><select data-etf>
        <option value="">${esc(t("ajustes.ticker.ninguno"))}</option>
        ${ctx.ini.etfs.map(e => `<option value="${esc(e.ticker)}">${esc(e.nombre)} (${esc(e.ticker)})</option>`).join("")}
        <option value="${OTRO}">${esc(t("ajustes.otro"))}</option></select></div>
      <div class="fila oculto" data-otro style="margin-top:6px">
        <input type="text" data-ticker placeholder="${esc(t("ajustes.ticker.placeholder"))}" value="${esc(enLista ? "" : actual)}">
        <button class="btn" data-comprobar>${esc(t("ajustes.boton.comprobar"))}</button></div>
      <div class="mensaje" data-msg></div>`;
    const q = (s) => el.querySelector(s);
    const sel = q("[data-etf]");
    sel.value = enLista || !actual ? actual : OTRO;
    const mostrarOtro = () => q("[data-otro]").classList.toggle("oculto", sel.value !== OTRO);
    const msg = q("[data-msg]");
    if (actual) { msg.textContent = (ctx.valor("drawdown.nombre") || actual); }

    async function comprobar(ticker) {
      const r = await ctx.llamar(msg, "validar_ticker", ticker);
      if (!r) return;
      ctx.poner("drawdown.ticker", r.ticker);
      ctx.poner("drawdown.nombre", r.nombre);
      msg.textContent = `✓ ${r.nombre} · ${r.precio ?? "?"} ${r.moneda}`;
      msg.className = "mensaje ok";
    }

    sel.onchange = () => {
      mostrarOtro();
      msg.textContent = "";
      if (sel.value === OTRO) { q("[data-ticker]").focus(); return; }
      const etf = ctx.ini.etfs.find(e => e.ticker === sel.value);
      ctx.poner("drawdown.ticker", sel.value);
      ctx.poner("drawdown.nombre", etf ? etf.nombre : "");
    };
    q("[data-comprobar]").onclick = () => comprobar(q("[data-ticker]").value);
    q("[data-ticker]").onkeydown = (e) => { if (e.key === "Enter") comprobar(q("[data-ticker]").value); };
    mostrarOtro();
  },
});
