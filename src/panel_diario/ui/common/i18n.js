// Textos de la interfaz en el idioma elegido. Son los mismos
// ui/i18n/<idioma>.json que usa Python (i18n.py) y llegan por el puente (api.textos()): no hay otra
// copia. Sin efectos al cargar, para probarlo con node.

// Formato de números y fechas de cada idioma
const LOCALES = { ca: "ca-ES", es: "es-ES", en: "en-GB" };

const I18n = {
  idioma: null,
  textos: {},
  usar(idioma, textos) {
    this.idioma = idioma;
    this.textos = textos || {};
  },
  locale() { return LOCALES[this.idioma] || LOCALES.ca; },
  // Pide los textos a Python si aún no los tiene o si ha cambiado el idioma. Unos textos vacíos (el
  // puente de navegador, cuando pywebview tarda en llegar) no cuentan como cargados: si no, el idioma
  // quedaba fijado y el panel real enseñaba las claves hasta reiniciarlo (6.2.1).
  async cargar(api, idioma) {
    if (this.idioma && this.idioma === idioma && Object.keys(this.textos).length) return false;
    if (!api || !api.textos) return false;
    const r = await api.textos();
    if (!r || !r.textos || !Object.keys(r.textos).length) return false;
    this.usar(r.idioma, r.textos);
    return true;
  },
  // Textos fijos del HTML: data-t (el contenido) y data-t-title (el title)
  aplicar(raiz) {
    raiz.querySelectorAll("[data-t]").forEach(el => { el.textContent = t(el.dataset.t); });
    raiz.querySelectorAll("[data-t-title]").forEach(el => { el.title = t(el.dataset.tTitle); });
    if (raiz.documentElement && this.idioma) raiz.documentElement.lang = this.idioma;
  },
};

// El texto de una clave con sus variables ({n}, {hora}...). Con la variable n, si existen
// <clave>_one y <clave>_other, elige el plural. Una clave que falta se devuelve tal cual.
function t(clave, vars) {
  vars = vars || {};
  let k = clave;
  if ("n" in vars && (clave + "_one") in I18n.textos) k = clave + (vars.n === 1 ? "_one" : "_other");
  const texto = I18n.textos[k];
  if (texto === undefined) return clave;
  return texto.replace(/\{(\w+)\}/g, (m, v) => (v in vars ? String(vars[v]) : m));
}
t.existe = (clave) => clave in I18n.textos;

// Primera letra en mayúscula ("avui" → "Avui")
const mayus = (s) => (s ? s[0].toLocaleUpperCase(I18n.locale()) + s.slice(1) : s);

// Número con `dec` decimales, con los separadores del idioma ("1.234,50" / "1,234.50")
function fmtNum(n, dec = 2) {
  return Number(n).toLocaleString(I18n.locale(), { minimumFractionDigits: dec, maximumFractionDigits: dec });
}

// Importe en euros ("0,214 €" / "€0.214")
function fmtEuros(n, dec = 3) {
  return Number(n).toLocaleString(I18n.locale(),
    { style: "currency", currency: "EUR", minimumFractionDigits: dec, maximumFractionDigits: dec });
}
