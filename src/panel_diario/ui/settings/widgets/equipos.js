// Equipos y motor (Deportes y motor): un desplegable de deportes y, debajo, todos sus equipos (con
// buscador), su campeonato de motor o, con «Un altre…», la búsqueda de cualquier equipo en ESPN.
// Escribe esports.equips, esports.f1 y esports.motogp.
Widgets.registrar("equipos", {
  pintar(el, ctx) {
    const ini = ctx.ini.esports;
    const OTRO = "altre";
    const e0 = ctx.valor("esports") || {};
    const st = {
      equips: [...(e0.equips || [])],
      motor: { f1: !!e0.f1, motogp: !!e0.motogp },
      esport: (ini.esports[0] || {}).id,
      porEsport: {},  // equipos ya cargados de cada deporte (no se piden dos veces)
    };
    const guardar = () => {
      ctx.poner("esports.equips", st.equips.map(e => ({ ...e })));
      ctx.poner("esports.f1", st.motor.f1);
      ctx.poner("esports.motogp", st.motor.motogp);
    };

    // Mismo equipo = mismo calendario en ESPN: en fútbol basta el id (juega liga, copa y Champions);
    // en los demás deportes, el id dentro de su liga (un id de la NBA y uno de la WNBA pueden coincidir).
    const clave = (e) => (e.lliga.startsWith("soccer/") ? `soccer/${e.id}` : `${e.lliga}/${e.id}`);
    const sigue = (e) => st.equips.some(x => clave(x) === clave(e));
    const nomLliga = (e) => (ini.lligues.find(l => l.path === e.lliga) || { nom: e.competicio || e.lliga }).nom;
    const deporte = (id) => ini.esports.find(e => e.id === id) || { id: OTRO, tipus: OTRO };
    const nomDeporte = (d) => t((d.tipus === "motor" ? "esports.motor." : "esports.deporte.") + d.id);
    const sinAcentos = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

    el.innerHTML = `
      <div class="fila"><select data-esport>
        ${ini.esports.map(d => `<option value="${esc(d.id)}">${esc(nomDeporte(d))}</option>`).join("")}
        <option value="${OTRO}">${esc(t("ajustes.otro"))}</option></select></div>
      <div data-cos></div>
      <div class="grupo">${esc(t("ajustes.equipos.sigues"))}</div>
      <div class="opciones" data-seguidos></div>
      <div class="mensaje" data-msg></div>`;
    const q = (s) => el.querySelector(s);
    const msg = q("[data-msg]");
    const cos = q("[data-cos]");

    function pintarEsport() {
      const d = deporte(st.esport);
      if (d.tipus === OTRO) {
        cos.innerHTML = `<div class="fila" style="margin-top:8px">
            <input type="text" data-buscar-altre placeholder="${esc(t("ajustes.equipos.placeholder_otro"))}">
            <button class="btn" data-btn-altre>${esc(t("ajustes.boton.buscar"))}</button></div>
          <div data-lista class="nota">${esc(t("ajustes.equipos.ayuda_otro"))}</div>`;
        q("[data-btn-altre]").onclick = buscarOtro;
        q("[data-buscar-altre]").onkeydown = (ev) => { if (ev.key === "Enter") buscarOtro(); };
        if (st.porEsport[OTRO]) casillas(st.porEsport[OTRO]);
        return;
      }
      if (d.tipus === "motor") {
        cos.innerHTML = `<div class="opciones"><label class="opcion">
          <input type="checkbox" data-motor ${st.motor[d.id] ? "checked" : ""}>
          <b>${esc(t("ajustes.equipos.motor", { campeonato: nomDeporte(d) }))}</b></label></div>`;
        q("[data-motor]").onchange = () => { st.motor[d.id] = q("[data-motor]").checked; guardar(); pintarSeguidos(); };
        return;
      }
      cos.innerHTML = `<div class="fila" style="margin-top:8px">
          <input type="text" data-filtro placeholder="${esc(t("ajustes.equipos.placeholder"))}"></div>
        <div data-lista class="nota">${esc(t("ajustes.equipos.cargando"))}</div>`;
      q("[data-filtro]").oninput = pintarLista;
      cargar(d.id);
    }

    async function cargar(esport) {
      if (!st.porEsport[esport]) {
        const r = await ctx.llamar(msg, "equipos", esport);
        if (!r) return;
        st.porEsport[esport] = r;
      }
      if (esport === st.esport) pintarLista();  // si mientras tanto se ha elegido otro, no se pinta
    }

    async function buscarOtro() {
      const lista = q("[data-lista]");
      lista.className = "nota";
      lista.textContent = t("ajustes.equipos.buscando");
      const r = await ctx.llamar(msg, "buscar_equipo", q("[data-buscar-altre]").value.trim());
      if (!r) { lista.textContent = ""; return; }
      st.porEsport[OTRO] = r;
      if (st.esport === OTRO) casillas(r);
    }

    function pintarLista() {
      const texto = sinAcentos(q("[data-filtro]").value.trim());
      casillas(st.porEsport[st.esport].filter(e => sinAcentos(e.nom).includes(texto)));
    }

    // Una casilla por equipo, con su competición; marcarla lo añade a «Lo que sigues»
    function casillas(equipos) {
      const lista = q("[data-lista]");
      if (!equipos.length) { lista.className = "nota"; lista.textContent = t("ajustes.equipos.ninguno"); return; }
      lista.className = "";
      lista.innerHTML = `<div class="rejilla llarga">${equipos.map((e, i) => `
        <label class="opcion"><input type="checkbox" data-equip="${i}" ${sigue(e) ? "checked" : ""}>
          <b>${esc(e.nom)}</b><small>${esc(e.competicio)}</small></label>`).join("")}</div>`;
      lista.querySelectorAll("[data-equip]").forEach(x => x.onchange = () => {
        const e = equipos[Number(x.dataset.equip)];
        if (x.checked) { if (!sigue(e)) st.equips.push({ lliga: e.lliga, id: e.id, nom: e.nom, competicio: e.competicio }); }
        else st.equips = st.equips.filter(y => clave(y) !== clave(e));
        guardar(); pintarSeguidos();
      });
    }

    // Lo que se sigue: equipos y campeonatos de motor, cada uno con su botón «Treu»
    function pintarSeguidos() {
      const motor = ini.esports.filter(d => d.tipus === "motor" && st.motor[d.id]);
      const filas = st.equips.map((e, i) => `
        <div class="opcion on"><b>${esc(e.nom)}</b><small style="flex:1">${esc(nomLliga(e))}</small>
          <button class="btn mini" data-quitar-equip="${i}">${esc(t("ajustes.boton.quitar"))}</button></div>`).concat(motor.map(d => `
        <div class="opcion on"><b>${esc(nomDeporte(d))}</b><small style="flex:1">${esc(t("ajustes.equipos.campeonato"))}</small>
          <button class="btn mini" data-quitar-motor="${esc(d.id)}">${esc(t("ajustes.boton.quitar"))}</button></div>`));
      const seguidos = q("[data-seguidos]");
      seguidos.innerHTML = filas.length ? filas.join("") : `<div class="nota">${esc(t("ajustes.equipos.vacio"))}</div>`;
      seguidos.querySelectorAll("[data-quitar-equip]").forEach(x => x.onclick = () => {
        st.equips.splice(Number(x.dataset.quitarEquip), 1); guardar(); refrescar();
      });
      seguidos.querySelectorAll("[data-quitar-motor]").forEach(x => x.onclick = () => {
        st.motor[x.dataset.quitarMotor] = false; guardar(); refrescar();
      });
    }

    // Tras quitar algo de «Lo que sigues», la lista de arriba se desmarca también
    function refrescar() {
      const tipus = deporte(st.esport).tipus;
      if (tipus === "motor") pintarEsport();
      else if (tipus === OTRO) { if (st.porEsport[OTRO]) casillas(st.porEsport[OTRO]); }
      else if (st.porEsport[st.esport]) pintarLista();
      pintarSeguidos();
    }

    q("[data-esport]").onchange = () => { st.esport = q("[data-esport]").value; pintarEsport(); };
    pintarEsport();
    pintarSeguidos();
  },
});
