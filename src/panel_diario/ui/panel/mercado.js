// Listas de mercado (spec 003): pintor común de Índices, Acciones, ETF y Cripto, y su minigráfico.
// Cada valor: nombre, minigráfico de la última semana, precio con su moneda y variación del día;
// con símbolo de TradingView, un clic abre su gráfico allí (RF-4).
const Mercado = (() => {
  const TRADINGVIEW = "https://www.tradingview.com/chart/?symbol=";
  const ANCHO = 64, ALTO = 18;

  // SVG propio, sin nada de fuera (RF-3): verde si acaba por encima de donde empezó, rojo si no
  function minigrafico(serie) {
    if (!serie || serie.length < 2) return `<span class="mini"></span>`;
    const min = Math.min(...serie), max = Math.max(...serie);
    const alto = max - min || 1;
    const puntos = serie.map((v, i) =>
      `${(i / (serie.length - 1) * ANCHO).toFixed(1)},${(ALTO - 1 - (v - min) / alto * (ALTO - 2)).toFixed(1)}`).join(" ");
    const sube = serie[serie.length - 1] >= serie[0];
    return `<svg class="mini ${sube ? "puja" : "baixa"}" viewBox="0 0 ${ANCHO} ${ALTO}" width="${ANCHO}" height="${ALTO}" aria-hidden="true">` +
      `<polyline points="${puntos}"/></svg>`;
  }

  // El nombre propio o de Yahoo, tal cual; los genéricos del catálogo («Or»), en el idioma del panel
  const nombre = (v) => (!v.propio && t.existe("mercados.valor." + v.simbolo) ? t("mercados.valor." + v.simbolo) : v.nombre);

  function fila(v, conSimbolo) {
    const cls = v.cambio_pct > 0 ? "puja" : v.cambio_pct < 0 ? "baixa" : "";
    const atributos = { "data-url": TRADINGVIEW + encodeURIComponent(v.tradingview), title: t("mercados.abrir_tradingview") };
    const enlace = v.tradingview ? Object.entries(atributos).map(([k, x]) => ` ${k}="${esc(x)}"`).join("") : "";
    const cambio = v.cambio_pct === null || v.cambio_pct === undefined ? "" : `${v.cambio_pct > 0 ? "+" : ""}${fmtNum(v.cambio_pct)} %`;
    return `<div class="valor${v.tradingview ? " enlace" : ""}"${enlace}>
      <span class="nom">${esc(nombre(v))}${conSimbolo ? `<small>${esc(v.simbolo)}</small>` : ""}</span>
      ${minigrafico(v.serie)}
      <span class="preu">${fmtNum(v.precio)} <small>${esc(v.moneda)}</small></span>
      <span class="canvi ${cls}">${cambio}</span></div>`;
  }

  function pintar(el, id, icono, d, error) {
    if (ocultarSi(el, !d || !!d.sin_configurar)) return;
    const valores = d.valores || [];
    const primero = valores[0] || ((d.del_dia || [])[0] || {}).valores?.[0];
    const hora = primero && primero.hora ? ` · ${esc(diaHora(primero.hora))}` : "";
    const listas = (d.del_dia || []).map(l => `<div class="mercat-sub">${esc(t("mercados.del_dia." + l.id))}</div>
      <div class="valores">${l.valores.map(v => fila(v, true)).join("")}</div>`).join("");
    el.innerHTML = `<h3>${icono} ${esc(t("mercados.titulo." + id))}${hora}</h3>
      ${valores.length ? `<div class="valores">${valores.map(v => fila(v, false)).join("")}</div>` : ""}${listas}
      ${error ? avisoViejo("Yahoo Finance") : ""}`;
  }

  return { pintar, minigrafico };
})();
