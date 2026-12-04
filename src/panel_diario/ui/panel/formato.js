// Formato de fechas y números del panel, compartido por panel.js y los pintores de sections/.
// Sin efectos al cargar (se prueba con node). Lee el estado global D (lo declara panel.js).

// Ahora en segundos: el reloj, salvo en la demo, que fija el suyo ("ahora") para que las capturas
// no dependan de la hora en que se hacen
function ahoraTs() {
  return (D && D.ahora) || Date.now() / 1000;
}

function hace(ts) {
  if (!ts) return "";
  const m = Math.round((ahoraTs() - ts) / 60);
  if (m < 1) return "ara";
  if (m < 60) return `fa ${m} min`;
  const h = Math.round(m / 60);
  return h < 24 ? `fa ${h} h` : `fa ${Math.round(h / 24)} d`;
}

// --- Fechas neutras (spec 002): las fuentes dan fechas ISO locales ("2026-12-04", "2026-12-04T10:00")
// y el día de hoy llega de Python (D.hoy, en la zona horaria de config.json) ---
const DIES_CURTS = ["dg", "dl", "dt", "dc", "dj", "dv", "ds"];   // Date.getUTCDay(): 0 = domingo
function hoyISO() { return (D && D.hoy) || new Date().toISOString().slice(0, 10); }
function esHoy(fecha) { return (fecha || "").slice(0, 10) === hoyISO(); }
function sumarDias(fecha, n) {
  const [y, m, d] = fecha.slice(0, 10).split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
}
function esManana(fecha) { return (fecha || "").slice(0, 10) === sumarDias(hoyISO(), 1); }
function diaSemana(fecha) {
  const [y, m, d] = fecha.slice(0, 10).split("-").map(Number);
  return DIES_CURTS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
}
// "2026-11-22" → "dg 22/11"
function diaCurt(fecha) {
  const [, m, d] = fecha.slice(0, 10).split("-").map(Number);
  return `${diaSemana(fecha)} ${d}/${m}`;
}
function horaDe(iso) { return (iso || "").slice(11, 16); }
// "2026-12-04T17:35" → "04/12 17:35"
// "2026-02-14" → "14/02/2026"
function fechaLarga(iso) { return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : ""; }
function diaHora(iso) { return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${horaDe(iso)}` : ""; }

function pct(v) {
  if (v === null || v === undefined) return "—";
  const s = (v > 0 ? "+" : "") + v.toFixed(2).replace(".", ",") + "%";
  return `<span class="${v > 0 ? "up" : v < 0 ? "down" : ""}">${s}</span>`;
}

// Número con coma decimal (formato catalán)
const coma = (n, dec = 2) => Number(n).toFixed(dec).replace(".", ",");

// Oculta (o muestra) la tarjeta; devuelve si la ha ocultado
function ocultarSi(el, ocultar) {
  el.style.display = ocultar ? "none" : "";
  return ocultar;
}

// Euros con coma decimal: "0,214 €"
const euros = (n, dec = 3) => coma(n, dec) + " €";
