// Funciones compartidas por el panel, la píldora y Ajustes.

// Escapa un texto para insertarlo en HTML sin riesgo.
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
