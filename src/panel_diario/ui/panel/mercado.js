// Listas de mercado: pintor común de Índices, Acciones, ETF y Cripto, y su minigráfico.
// Cada valor: nombre, minigráfico de la última semana, precio con su moneda y variación del día;
// con símbolo de TradingView, un clic abre su gráfico allí.
const Mercado = (() => {
  const TRADINGVIEW = "https://www.tradingview.com/chart/?symbol=";
  const ANCHO = 64, ALTO = 18;

  // SVG propio, sin nada de fuera: color de sube si acaba por encima de donde empezó, de baja si no;
  // el trazo y los colores, de tema.css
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

  // Precio: dos decimales y, por debajo de 1, tres cifras significativas (0,00877; 0,647): las listas
  // del día de cripto traen monedas de céntimos o menos, que con dos decimales saldrían a 0,00
  function precio(n) {
    const abs = Math.abs(n);
    return fmtNum(n, abs > 0 && abs < 1 ? Math.min(8, 2 - Math.floor(Math.log10(abs))) : 2);
  }

  // El nombre propio o de Yahoo, tal cual; los genéricos del catálogo («Or»), en el idioma del panel
  const nombre = (v) => (!v.propio && t.existe("mercados.valor." + v.simbolo) ? t("mercados.valor." + v.simbolo) : v.nombre);

  function fila(v, conSimbolo) {
    // Variación con signo y marca ▲/▼ dibujada: nunca solo con color
    const cls = (v.cambio_pct > 0 ? ["puja", "marca-sube"] : v.cambio_pct < 0 ? ["baixa", "marca-baja"] : []).join(" ");
    const atributos = { "data-url": TRADINGVIEW + encodeURIComponent(v.tradingview), title: t("mercados.abrir_tradingview") };
    const enlace = v.tradingview ? Object.entries(atributos).map(([k, x]) => ` ${k}="${esc(x)}"`).join("") : "";
    const cambio = v.cambio_pct === null || v.cambio_pct === undefined ? "" : `${v.cambio_pct > 0 ? "+" : ""}${fmtNum(v.cambio_pct)} %`;
    return `<div class="valor${v.tradingview ? " enlace" : ""}"${enlace}>
      <span class="nom">${esc(nombre(v))}${conSimbolo ? `<small>${esc(v.simbolo)}</small>` : ""}</span>
      ${minigrafico(v.serie)}
      <span class="preu num">${precio(v.precio)} <small>${esc(v.moneda)}</small></span>
      <span class="canvi ${cls}">${cambio}</span></div>`;
  }

  function pintar(el, id, d, error) {
    // Las caídas de sus seguidos, al final: salen aunque la lista falle
    const caidas = Caidas.apartado(id);
    if (ocultarSi(el, (!d || !!d.sin_configurar) && !caidas)) return;
    d = d && !d.sin_configurar ? d : {};
    const valores = d.valores || [];
    const primero = valores[0] || ((d.del_dia || [])[0] || {}).valores?.[0];
    const hora = primero && primero.hora ? `<span class="h3-dato">· ${esc(diaHora(primero.hora))}</span>` : "";
    const listas = (d.del_dia || []).map(l => `<div class="mercat-sub">${esc(t("mercados.del_dia." + l.id))}</div>
      <div class="valores">${l.valores.map(v => fila(v, true)).join("")}</div>`).join("");
    el.innerHTML = `<h3>${esc(t("mercados.titulo." + id))}${hora}</h3>
      ${valores.length ? `<div class="valores">${valores.map(v => fila(v, false)).join("")}</div>` : ""}${listas}
      ${error ? avisoViejo("Yahoo Finance") : ""}${caidas}`;
  }

  return { pintar, minigrafico };
})();
