// Formato de fechas y números del panel, compartido por panel.js y los pintores de sections/.
// Sin efectos al cargar (se prueba con node). Lee el estado global D (lo declara panel.js) y los
// textos y formatos del idioma de ../common/i18n.js (t, fmtNum).

// Ahora en segundos: el reloj, salvo en la demo, que fija el suyo ("ahora") para que las capturas
// no dependan de la hora en que se hacen
function ahoraTs() {
  return (D && D.ahora) || Date.now() / 1000;
}

// «fa 12 min» desde una fecha ISO (la de actualizado_en de cada sección); "" sin fecha
function haceISO(iso) {
  const ms = iso ? Date.parse(iso) : NaN;
  return Number.isNaN(ms) ? "" : hace(ms / 1000);
}

// El mismo «fa 12 min» como trozo del título de la sección `id` (HTML; "" sin fecha). Lo pintan las
// secciones que se repintan solas tras un clic: si no, lo borran y panel.js solo lo pone al cargar
function spanHace(id) {
  const texto = haceISO(((D && D.actualizado_en) || {})[id]);
  return texto ? `<span class="hace">${esc(texto)}</span>` : "";
}

function hace(ts) {
  if (!ts) return "";
  const m = Math.round((ahoraTs() - ts) / 60);
  if (m < 1) return t("fecha.ahora");
  if (m < 60) return t("fecha.hace_min", { n: m });
  const h = Math.round(m / 60);
  return h < 24 ? t("fecha.hace_h", { n: h }) : t("fecha.hace_d", { n: Math.round(h / 24) });
}

// --- Fechas neutras: las fuentes dan fechas ISO locales ("2026-12-04", "2026-12-04T10:00")
// y el día de hoy llega de Python (D.hoy, en la zona horaria de config.json) ---
function hoyISO() { return (D && D.hoy) || new Date().toISOString().slice(0, 10); }
function esHoy(fecha) { return (fecha || "").slice(0, 10) === hoyISO(); }
function sumarDias(fecha, n) {
  const [y, m, d] = fecha.slice(0, 10).split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
}
function esManana(fecha) { return (fecha || "").slice(0, 10) === sumarDias(hoyISO(), 1); }
// Día de la semana abreviado ("dg", "do", "Sun"): fecha.dia.<n>, con 0 = domingo como Date.getUTCDay()
function diaSemana(fecha) {
  const [y, m, d] = fecha.slice(0, 10).split("-").map(Number);
  return t("fecha.dia." + new Date(Date.UTC(y, m - 1, d)).getUTCDay());
}
// "2026-11-22" → "dg 22/11" (los tres idiomas ponen el día antes que el mes)
function diaCurt(fecha) {
  const [, m, d] = fecha.slice(0, 10).split("-").map(Number);
  return `${diaSemana(fecha)} ${d}/${m}`;
}
// "avui 21:00", "demà 08:00" o "dc 21:00"
function cuandoTexto(iso) {
  if (!iso) return "";
  const dia = esHoy(iso) ? t("fecha.hoy") : esManana(iso) ? t("fecha.manana") : diaSemana(iso);
  return t("fecha.dia_hora", { dia, hora: horaDe(iso) });
}
function horaDe(iso) { return (iso || "").slice(11, 16); }
// "2026-02-14" → "14/02/2026"
function fechaLarga(iso) { return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : ""; }
// "2026-12-04T17:35" → "04/12 17:35"
function diaHora(iso) { return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${horaDe(iso)}` : ""; }

// Aviso de dato viejo al pie de una tarjeta: la fuente que no responde, con su nombre
function avisoViejo(fuente) {
  return `<div class="dd-aviso">⚠ ${esc(t("panel.desactualizado", { fuente }))}</div>`;
}

// Oculta (o muestra) la tarjeta; devuelve si la ha ocultado
function ocultarSi(el, ocultar) {
  el.style.display = ocultar ? "none" : "";
  return ocultar;
}
