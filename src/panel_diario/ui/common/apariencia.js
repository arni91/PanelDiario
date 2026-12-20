// Tema, acento y densidad: atributos en <html> que lee ui/common/tema.css.
// Un valor desconocido (config.json editado a mano) se queda en el de por defecto.
const Apariencia = (() => {
  const VALORES = {
    tema: ["auto", "claro", "oscuro"],
    acento: ["salvia", "azul", "bermellon", "prusia", "botella", "ocre", "ciruela"],
    densidad: ["comoda", "compacta"],
  };
  const DEFECTO = { tema: "auto", acento: "salvia", densidad: "comoda" };

  function aplicar(doc, ap) {
    const raiz = doc.documentElement;
    for (const k of Object.keys(VALORES)) {
      const v = ap && VALORES[k].includes(ap[k]) ? ap[k] : DEFECTO[k];
      raiz.dataset[k] = v;
    }
  }

  return { aplicar, VALORES, DEFECTO };
})();
