// Listas de mercado: pintor común de Índices, Acciones, ETF y Cripto, y su minigráfico.
// Cada valor: nombre, minigráfico de la última semana, precio con su moneda y variación del día;
// con símbolo de TradingView, un clic abre su gráfico allí.
const Mercado = (() => {
  const TRADINGVIEW = "https://www.tradingview.com/chart/?symbol=";
  const BARRAS = 7;

  // Siete barras de la última semana (CSS propio, sin nada de fuera): alturas relativas al mínimo y al
  // máximo; la de hoy, la última, va en acento (panel.css). La variación se lee en su columna, con signo
  function minigrafico(serie) {
    if (!serie || serie.length < 2) return `<span class="mini"></span>`;
    const muestra = Array.from({ length: BARRAS }, (_, i) => serie[Math.round(i / (BARRAS - 1) * (serie.length - 1))]);
    const min = Math.min(...muestra), alto = Math.max(...muestra) - min || 1;
    const barras = muestra.map(v => `<i style="height:${Math.round(18 + (v - min) / alto * 82)}%"></i>`).join("");
    return `<span class="mini" aria-hidden="true">${barras}</span>`;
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
