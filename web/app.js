let temporizadorStream = null;
let historialSimulacion = [];
let eventosRecientesFlujo = [];
let resultadoSimulacionActual = null;
let paginaActualS2 = 1;
let sesionActual = null;
const FILAS_POR_PAGINA_S2 = 8;
const CLAVE_TOKEN_SESION = "compudor_token_sesion";

const ETIQUETAS_ORIGEN = {
  alto_horno: "Alto horno",
  laminador: "Laminador",
  enlace_planta: "Enlace de planta",
  erp: "ERP",
  mainframe: "Mainframe",
};

function formatearOrigen(codigo) {
  return ETIQUETAS_ORIGEN[codigo] || codigo;
}

function formatearHora(marcaTiempo) {
  const fecha = new Date(Number(marcaTiempo) * 1000);
  return fecha.toTimeString().slice(0, 8);
}

function formatearFechaHora(marcaTiempo) {
  const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  const fecha = new Date(Number(marcaTiempo) * 1000);
  const dia = String(fecha.getDate()).padStart(2, "0");
  const mes = meses[fecha.getMonth()];
  const anio = fecha.getFullYear();
  return `${dia} ${mes} ${anio}, ${fecha.toTimeString().slice(0, 8)}`;
}

function formatearBandaPill(banda) {
  if (banda === "CRITICO") {
    return '<span class="pill pill-crit">CRÍTICO</span>';
  }
  if (banda === "ADVERTENCIA") {
    return '<span class="pill pill-warn">ADVERTENCIA</span>';
  }
  return '<span class="pill pill-info">INFORMATIVO</span>';
}

function renderizarBarraCriticidad(valor) {
  const porcentaje = Math.max(4, Math.min(100, Math.round((Number(valor) / 1000) * 100)));
  let claseRelleno = "crit-fill-informativo";
  if (valor >= 700) {
    claseRelleno = "crit-fill-critico";
  } else if (valor >= 300) {
    claseRelleno = "crit-fill-advertencia";
  }
  return `
    <div class="crit-cell">
      <span class="crit-num">${valor}</span>
      <div class="crit-track"><div class="crit-fill ${claseRelleno}" style="width: ${porcentaje}%"></div></div>
    </div>
  `;
}

function escaparHtml(texto) {
  return String(texto)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function consumirApi(ruta, opciones) {
  const respuesta = await fetch(ruta, opciones);
  if (!respuesta.ok) {
    let detalle = `Error HTTP ${respuesta.status}`;
    try {
      const cuerpoError = await respuesta.json();
      if (cuerpoError.detail) {
        detalle = cuerpoError.detail;
      }
    } catch (_error) {
      detalle = respuesta.statusText || detalle;
    }
    throw new Error(detalle);
  }
  return respuesta.json();
}

function actualizarHoraFooter() {
  const ahora = new Date();
  document.getElementById("footer-hora").textContent =
    `Última actualización: ${ahora.toTimeString().slice(0, 8)}`;
}

function inicializarNavegacion() {
  const botonesNav = document.querySelectorAll(".sidebar-nav .nav-item");
  const paneles = document.querySelectorAll(".tab-panel");
  const migaPan = document.getElementById("breadcrumb-actual");

  botonesNav.forEach((boton) => {
    boton.addEventListener("click", () => {
      botonesNav.forEach((item) => item.classList.remove("active"));
      paneles.forEach((panel) => panel.classList.remove("active"));
      boton.classList.add("active");
      const objetivo = document.getElementById(boton.dataset.tab);
      if (objetivo) {
        objetivo.classList.add("active");
      }
      if (boton.dataset.crumb) {
        const partes = boton.dataset.crumb.split(" / ");
        migaPan.innerHTML = `${escaparHtml(partes[0])} / <strong>${escaparHtml(partes[1] || "")}</strong>`;
      }
    });
  });

  const miniTabs = document.querySelectorAll(".mini-tab");
  const vistasFlujo = document.querySelectorAll(".flow-view");
  miniTabs.forEach((botonMini) => {
    botonMini.addEventListener("click", () => {
      miniTabs.forEach((item) => item.classList.remove("active"));
      vistasFlujo.forEach((vista) => vista.classList.remove("active"));
      botonMini.classList.add("active");
      const vistaObj = document.getElementById(`flow-view-${botonMini.dataset.flowView}`);
      if (vistaObj) {
        vistaObj.classList.add("active");
      }
      if (botonMini.dataset.flowView === "grafica") {
        dibujarGraficaEnVivo(historialSimulacion);
      }
    });
  });

  const subTabs = document.querySelectorAll(".subtab-btn");
  const subPaneles = document.querySelectorAll(".input-mode-panel");
  subTabs.forEach((botonSub) => {
    botonSub.addEventListener("click", () => {
      subTabs.forEach((item) => item.classList.remove("active"));
      subPaneles.forEach((panel) => panel.classList.remove("active"));
      botonSub.classList.add("active");
      const panelObj = document.getElementById(`panel-input-${botonSub.dataset.inputMode}`);
      if (panelObj) {
        panelObj.classList.add("active");
      }
    });
  });
}

async function actualizarEstadoSistema() {
  const pillIa = document.getElementById("badge-ia");
  try {
    const estado = await consumirApi("/api/estado");
    if (estado.ollama_disponible) {
      pillIa.textContent = `Qwen 2.5 conectado (${estado.modelo_llm})`;
      pillIa.className = "status-pill status-live";
    } else {
      pillIa.textContent = "Modelo local offline · Respaldo";
      pillIa.className = "status-pill status-fallback";
    }
  } catch (_error) {
    pillIa.textContent = "Error verificando modelo";
    pillIa.className = "status-pill status-checking";
  }
}

function renderizarTablaS1(tablero) {
  const cuerpoS1 = document.getElementById("tbody-s1");
  cuerpoS1.innerHTML = tablero
    .map((item) => {
      const claseFila = item.reciente ? ' class="row-nueva"' : "";
      const tagNueva = item.reciente ? '<span class="pill pill-nueva">NUEVA</span>' : "";
      return `
        <tr${claseFila} data-alerta-id="${item.identificador}">
          <td><button type="button" class="alerta-id" aria-label="Ver detalle de alerta ${item.identificador}">#${item.identificador}</button>${tagNueva}</td>
          <td>${escaparHtml(formatearOrigen(item.origen))}</td>
          <td>${renderizarBarraCriticidad(item.criticidad)}</td>
          <td>${formatearBandaPill(item.banda)}</td>
          <td>${formatearHora(item.marca_tiempo)}</td>
        </tr>
      `;
    })
    .join("");
}

function renderizarTimelineFlujo(historial) {
  const track = document.getElementById("timeline-flujo");
  const recientes = historial.slice(-4);
  if (!recientes.length) {
    track.innerHTML = "";
    return;
  }
  const nombresTipo = {
    inicio_turno: "Inicio turno",
    aleatoria: "Flujo aleatorio",
    emergencia_critica: "Alerta crítica",
    avalancha_repetidos: "Avalancha",
  };
  track.innerHTML = recientes
    .map((punto, indice) => {
      const esUltimo = indice === recientes.length - 1 || punto.tipo_rafaga === "emergencia_critica";
      const claseDot = esUltimo ? "tl-dot crit" : "tl-dot";
      return `
        <div class="tl-node">
          <span class="${claseDot}"></span>
          <span class="tl-time">Pulso #${punto.tick}</span>
          <span class="tl-label">${escaparHtml(nombresTipo[punto.tipo_rafaga] || punto.tipo_rafaga)}</span>
        </div>
      `;
    })
    .join("");
}

function renderizarUltimosEventosFlujo(eventos) {
  const cuerpo = document.getElementById("tbody-ultimos-eventos");
  cuerpo.innerHTML = eventos
    .slice(0, 6)
    .map(
      (ev) => `
        <tr>
          <td>${formatearHora(ev.marca_tiempo)}</td>
          <td>${escaparHtml(formatearOrigen(ev.origen))}</td>
          <td>${formatearBandaPill(ev.banda)}</td>
        </tr>
      `
    )
    .join("");
}

function dibujarGraficaEnVivo(historial) {
  const lienzo = document.getElementById("canvas-live-chart");
  if (!lienzo) {
    return;
  }
  const contexto = lienzo.getContext("2d");
  const ancho = lienzo.width;
  const alto = lienzo.height;
  contexto.clearRect(0, 0, ancho, alto);

  const margenIzq = 44;
  const margenDer = 14;
  const margenSup = 14;
  const margenInf = 24;
  const anchoUtil = ancho - margenIzq - margenDer;
  const altoUtil = alto - margenSup - margenInf;

  contexto.strokeStyle = "#e5e7eb";
  contexto.lineWidth = 1;
  for (let paso = 0; paso <= 4; paso += 1) {
    const posY = margenSup + (altoUtil * paso) / 4;
    contexto.beginPath();
    contexto.moveTo(margenIzq, posY);
    contexto.lineTo(ancho - margenDer, posY);
    contexto.stroke();
  }

  if (!historial.length) {
    return;
  }

  let maximoMs = 0.25;
  historial.forEach((punto) => {
    maximoMs = Math.max(
      maximoMs,
      punto.top_k_ms,
      punto.heapsort_ms,
      punto.quicksort_3v_ms,
      punto.sorted_timsort_ms
    );
  });
  maximoMs = maximoMs * 1.18;

  contexto.fillStyle = "#6b7280";
  contexto.font = "10.5px Segoe UI, sans-serif";
  for (let paso = 0; paso <= 4; paso += 1) {
    const val = (maximoMs * (4 - paso)) / 4;
    contexto.fillText(val.toFixed(2), 4, margenSup + (altoUtil * paso) / 4 + 4);
  }

  const series = [
    { clave: "heapsort_ms", color: "#1d4ed8" },
    { clave: "quicksort_3v_ms", color: "#15803d" },
    { clave: "top_k_ms", color: "#c8102e" },
    { clave: "sorted_timsort_ms", color: "#6b7280" },
  ];

  series.forEach((serie) => {
    contexto.strokeStyle = serie.color;
    contexto.lineWidth = 2;
    contexto.beginPath();
    historial.forEach((punto, indice) => {
      const fracX = historial.length === 1 ? 0.5 : indice / (historial.length - 1);
      const posX = margenIzq + fracX * anchoUtil;
      const posY = margenSup + altoUtil - (punto[serie.clave] / maximoMs) * altoUtil;
      if (indice === 0) {
        contexto.moveTo(posX, posY);
      } else {
        contexto.lineTo(posX, posY);
      }
    });
    contexto.stroke();

    historial.forEach((punto, indice) => {
      const fracX = historial.length === 1 ? 0.5 : indice / (historial.length - 1);
      const posX = margenIzq + fracX * anchoUtil;
      const posY = margenSup + altoUtil - (punto[serie.clave] / maximoMs) * altoUtil;
      contexto.fillStyle = serie.color;
      contexto.beginPath();
      contexto.arc(posX, posY, 2.8, 0, Math.PI * 2);
      contexto.fill();
    });
  });

  const ultimo = historial[historial.length - 1];
  contexto.fillStyle = "#374151";
  contexto.fillText(`Pulsos: ${historial.length} · Lote: ${ultimo.total_eventos}`, margenIzq, alto - 6);
}

function obtenerFilasS2Filtradas() {
  if (!resultadoSimulacionActual) {
    return [];
  }
  const estadoFiltro = document.getElementById("s2-filtro-estado").value;
  const origenFiltro = document.getElementById("s2-filtro-origen").value;
  const textoBusqueda = document.getElementById("s2-busqueda").value.trim().toLowerCase();

  return resultadoSimulacionActual.reporte_s2.filter((item) => {
    const coincideEstado = estadoFiltro === "todos" || item.banda === estadoFiltro;
    const coincideOrigen = origenFiltro === "todos" || item.origen === origenFiltro;
    const origenLegible = formatearOrigen(item.origen).toLowerCase();
    const coincideTexto =
      !textoBusqueda ||
      String(item.identificador).includes(textoBusqueda) ||
      String(item.criticidad).includes(textoBusqueda) ||
      item.origen.toLowerCase().includes(textoBusqueda) ||
      origenLegible.includes(textoBusqueda);
    return coincideEstado && coincideOrigen && coincideTexto;
  });
}

function renderizarTablaS2Paginada() {
  const filasFiltradas = obtenerFilasS2Filtradas();
  const totalFiltrado = filasFiltradas.length;
  const totalPaginas = Math.max(1, Math.ceil(totalFiltrado / FILAS_POR_PAGINA_S2));
  if (paginaActualS2 > totalPaginas) {
    paginaActualS2 = totalPaginas;
  }
  const inicioIdx = (paginaActualS2 - 1) * FILAS_POR_PAGINA_S2;
  const finIdx = Math.min(inicioIdx + FILAS_POR_PAGINA_S2, totalFiltrado);
  const paginaItems = filasFiltradas.slice(inicioIdx, finIdx);

  const cuerpoS2 = document.getElementById("tbody-s2");
  cuerpoS2.innerHTML = paginaItems
    .map((item) => {
      const claseFila = item.reciente ? ' class="row-nueva"' : "";
      const tagNueva = item.reciente ? '<span class="pill pill-nueva">NUEVA</span>' : "";
      return `
        <tr${claseFila} data-alerta-id="${item.identificador}">
          <td>${item.posicion}</td>
          <td><button type="button" class="alerta-id" aria-label="Ver detalle de alerta ${item.identificador}">#${item.identificador}</button>${tagNueva}</td>
          <td>${escaparHtml(formatearOrigen(item.origen))}</td>
          <td>${renderizarBarraCriticidad(item.criticidad)}</td>
          <td>${formatearBandaPill(item.banda)}</td>
          <td>${formatearFechaHora(item.marca_tiempo)}</td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("s2-paginacion-info").textContent =
    totalFiltrado === 0
      ? "Mostrando 0 de 0 eventos"
      : `Mostrando ${inicioIdx + 1}–${finIdx} de ${totalFiltrado} eventos`;

  const controles = document.getElementById("s2-paginacion-controles");
  const botonesPaginas = [];
  botonesPaginas.push(
    `<button class="pag-btn" ${paginaActualS2 <= 1 ? "disabled" : ""} onclick="cambiarPaginaS2(${paginaActualS2 - 1})">&lsaquo;</button>`
  );

  const maxBotones = 5;
  let rangoInicio = Math.max(1, paginaActualS2 - 2);
  let rangoFin = Math.min(totalPaginas, rangoInicio + maxBotones - 1);
  if (rangoFin - rangoInicio < maxBotones - 1) {
    rangoInicio = Math.max(1, rangoFin - maxBotones + 1);
  }
  for (let num = rangoInicio; num <= rangoFin; num += 1) {
    const claseActiva = num === paginaActualS2 ? " active" : "";
    botonesPaginas.push(
      `<button class="pag-btn${claseActiva}" onclick="cambiarPaginaS2(${num})">${num}</button>`
    );
  }
  botonesPaginas.push(
    `<button class="pag-btn" ${paginaActualS2 >= totalPaginas ? "disabled" : ""} onclick="cambiarPaginaS2(${paginaActualS2 + 1})">&rsaquo;</button>`
  );
  controles.innerHTML = botonesPaginas.join("");
}

window.cambiarPaginaS2 = function cambiarPaginaS2(nuevaPagina) {
  paginaActualS2 = nuevaPagina;
  renderizarTablaS2Paginada();
};

function renderizarDetalleTecnicoS2(resultado) {
  const contenedor = document.getElementById("detalle-tecnico-contenido");
  const cert = resultado.certificacion;
  const tarjetasAlg = resultado.comparativa_algoritmos
    .map(
      (alg) => `
        <div>
          <strong>${escaparHtml(alg.algoritmo)}</strong><br/>
          <span>${alg.tiempo_ms.toFixed(4)} ms · ${alg.valido ? "OK" : "FALLO"}</span>
        </div>
      `
    )
    .join("");
  contenedor.innerHTML =
    tarjetasAlg +
    `
      <div>
        <strong>Aceleración Top-K</strong><br/>
        <span>${resultado.aceleracion_topk.vs_heapsort}x vs Heapsort · Diff: ${cert.diferencial_timsort_ok ? "OK" : "ERROR"}</span>
      </div>
    `;
}

function actualizarPantallaSimulacion(paquete) {
  if (!paquete || !paquete.resultado) {
    return;
  }
  const resultado = paquete.resultado;
  resultadoSimulacionActual = resultado;
  historialSimulacion = paquete.historial_rendimiento || [];

  document.getElementById("sim-tick-badge").textContent = `Pulso #${paquete.tick}`;
  document.getElementById("kpi-total").textContent = resultado.total_eventos;
  document.getElementById("kpi-ultima-rafaga").textContent = `Último: ${paquete.ultimo_evento_tipo}`;
  document.getElementById("kpi-criticas").textContent = resultado.bandas.criticos;
  document.getElementById("kpi-advertencias").textContent = resultado.bandas.advertencias;
  document.getElementById("kpi-verificacion").textContent = resultado.certificacion.todos_aprobados
    ? "100 %"
    : "ALERTA";
  document.getElementById("s1-k-label").textContent = resultado.cantidad_top;

  const badgeCert = document.getElementById("badge-cert-s1");
  badgeCert.textContent = resultado.certificacion.top_k_valido ? "Certificado O(n): OK" : "Fallo certificado";
  badgeCert.className = resultado.certificacion.top_k_valido ? "pill pill-ok-check" : "pill pill-crit";

  const pillCoincidencia = document.getElementById("s2-coincidencia-pill");
  pillCoincidencia.textContent = resultado.certificacion.coincidencia_heapsort_quicksort
    ? "Verificación cruzada correcta"
    : "Divergencia detectada";
  pillCoincidencia.className = resultado.certificacion.coincidencia_heapsort_quicksort
    ? "pill pill-ok-check"
    : "pill pill-crit";

  renderizarTablaS1(resultado.tablero_s1);
  renderizarTimelineFlujo(historialSimulacion);
  dibujarGraficaEnVivo(historialSimulacion);
  renderizarDetalleTecnicoS2(resultado);

  if (paquete.alertas_inyectadas && paquete.alertas_inyectadas.length) {
    eventosRecientesFlujo = [...paquete.alertas_inyectadas.reverse(), ...eventosRecientesFlujo].slice(0, 12);
  } else if (!eventosRecientesFlujo.length) {
    eventosRecientesFlujo = resultado.tablero_s1.slice(0, 6);
  }
  renderizarUltimosEventosFlujo(eventosRecientesFlujo);
  renderizarTablaS2Paginada();
  actualizarHoraFooter();
}

async function cargarEstadoInicialSimulacion() {
  const paquete = await consumirApi("/api/simulacion/estado");
  actualizarPantallaSimulacion(paquete);
}

async function dispararTickSimulacion(cantidadNuevas, tipoRafaga) {
  const cantidadTop = Number(document.getElementById("sim-topk").value) || 10;
  const paquete = await consumirApi("/api/simulacion/tick", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      cantidad_nuevas: cantidadNuevas,
      tipo_rafaga: tipoRafaga,
      cantidad_top: cantidadTop,
      incluir_lomuto: false,
    }),
  });
  actualizarPantallaSimulacion(paquete);
}

async function reiniciarTurnoSimulacion() {
  const cantidadTop = Number(document.getElementById("sim-topk").value) || 10;
  eventosRecientesFlujo = [];
  paginaActualS2 = 1;
  const paquete = await consumirApi("/api/simulacion/iniciar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      cantidad_inicial: 30,
      cantidad_top: cantidadTop,
    }),
  });
  actualizarPantallaSimulacion(paquete);
}

function actualizarIndicadorLive(enVivo) {
  const segLive = document.getElementById("pill-live-active");
  const segPausa = document.getElementById("pill-live-paused");
  const btn = document.getElementById("btn-stream-toggle");

  if (enVivo) {
    segLive.classList.add("active-live");
    segPausa.classList.remove("active");
    btn.innerHTML =
      '<svg class="btn-icon" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="5" width="4" height="14"></rect><rect x="14" y="5" width="4" height="14"></rect></svg> Pausar simulación';
  } else {
    segLive.classList.remove("active-live");
    segPausa.classList.add("active");
    btn.innerHTML =
      '<svg class="btn-icon" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"></polygon></svg> Iniciar simulación';
  }
}

function alternarFlujoAutomatico() {
  if (temporizadorStream) {
    clearInterval(temporizadorStream);
    temporizadorStream = null;
    actualizarIndicadorLive(false);
    return;
  }
  const intervaloMs = Number(document.getElementById("sim-intervalo").value) || 2500;
  dispararTickSimulacion(5, "aleatoria").catch(() => {});
  temporizadorStream = setInterval(() => {
    dispararTickSimulacion(5, "aleatoria").catch(() => {});
  }, intervaloMs);
  actualizarIndicadorLive(true);
}

function renderizarComparativa(resultado) {
  document.getElementById("cmp-resumen-texto").textContent =
    `Lote de ${resultado.total_eventos} alertas · Top-${resultado.cantidad_top} en S1 · ` +
    `Top-K fue ${resultado.aceleracion_topk.vs_heapsort}x más rápido que Heapsort.`;

  const pill = document.getElementById("cmp-cert-pill");
  pill.textContent = resultado.certificacion.todos_aprobados ? "Certificación OK" : "Fallo detectado";
  pill.className = resultado.certificacion.todos_aprobados ? "pill pill-ok-check" : "pill pill-crit";

  const barras = document.getElementById("cmp-barras");
  const maxTiempo = Math.max(...resultado.comparativa_algoritmos.map((item) => item.tiempo_ms), 0.01);
  barras.innerHTML = resultado.comparativa_algoritmos
    .map((item, indice) => {
      const anchoPct = Math.max(4, Math.round((item.tiempo_ms / maxTiempo) * 100));
      const claseBarra = indice === 0 ? "bar-fill" : "bar-fill bar-fill-alt";
      return `
        <div class="bar-row">
          <span><strong>${escaparHtml(item.algoritmo)}</strong></span>
          <div class="bar-track"><div class="${claseBarra}" style="width: ${anchoPct}%"></div></div>
          <span>${item.tiempo_ms.toFixed(4)} ms</span>
        </div>
      `;
    })
    .join("");

  document.getElementById("tbody-cmp-algoritmos").innerHTML = resultado.comparativa_algoritmos
    .map((item) => {
      const badge = item.valido
        ? '<span class="pill pill-ok-check">OK</span>'
        : '<span class="pill pill-crit">FALLO</span>';
      return `
        <tr>
          <td><strong>${escaparHtml(item.etiqueta)}</strong><br/><small>${escaparHtml(item.complejidad)}</small></td>
          <td>${item.tiempo_ms.toFixed(4)}</td>
          <td>${item.elementos_salida}</td>
          <td>${badge}</td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("tbody-cmp-resultados").innerHTML = resultado.reporte_s2
    .slice(0, 100)
    .map(
      (item) => `
        <tr>
          <td>${item.posicion}</td>
          <td>${item.identificador}</td>
          <td>${escaparHtml(formatearOrigen(item.origen))}</td>
          <td>${renderizarBarraCriticidad(item.criticidad)}</td>
          <td>${formatearBandaPill(item.banda)}</td>
          <td>${formatearFechaHora(item.marca_tiempo)}</td>
        </tr>
      `
    )
    .join("");
}

function mostrarErrorComparativa(mensaje) {
  const caja = document.getElementById("cmp-error");
  if (!mensaje) {
    caja.classList.add("hidden");
    caja.textContent = "";
    return;
  }
  caja.textContent = mensaje;
  caja.classList.remove("hidden");
}

async function procesarSintetico() {
  mostrarErrorComparativa("");
  const payload = {
    cantidad_sintetica: Number(document.getElementById("cmp-cantidad").value) || 500,
    semilla: Number(document.getElementById("cmp-semilla").value) || 2026,
    cantidad_top: Number(document.getElementById("cmp-topk").value) || 10,
    incluir_lomuto: document.getElementById("cmp-lomuto").checked,
  };
  try {
    const resultado = await consumirApi("/api/eventos/procesar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    renderizarComparativa(resultado);
  } catch (error) {
    mostrarErrorComparativa(error.message);
  }
}

async function procesarJsonPersonalizado() {
  mostrarErrorComparativa("");
  try {
    const eventos = JSON.parse(document.getElementById("cmp-json-texto").value);
    const resultado = await consumirApi("/api/eventos/procesar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        eventos,
        cantidad_top: Number(document.getElementById("cmp-json-topk").value) || 5,
        incluir_lomuto: true,
      }),
    });
    renderizarComparativa(resultado);
  } catch (error) {
    mostrarErrorComparativa(`JSON inválido o error de API: ${error.message}`);
  }
}

async function procesarCsvSubido() {
  mostrarErrorComparativa("");
  const inputArchivo = document.getElementById("cmp-csv-archivo");
  if (!inputArchivo.files || !inputArchivo.files.length) {
    mostrarErrorComparativa("Selecciona un archivo .csv antes de procesar.");
    return;
  }
  const datosFormulario = new FormData();
  datosFormulario.append("archivo", inputArchivo.files[0]);
  const topk = Number(document.getElementById("cmp-csv-topk").value) || 10;
  try {
    const resultado = await consumirApi(`/api/eventos/subir-csv?cantidad_top=${topk}&incluir_lomuto=true`, {
      method: "POST",
      body: datosFormulario,
    });
    renderizarComparativa(resultado);
  } catch (error) {
    mostrarErrorComparativa(error.message);
  }
}

function renderizarAuditoriaAgente(datos) {
  if (!datos || !datos.iteraciones || !datos.iteraciones.length) {
    return;
  }
  document.getElementById("agente-iteraciones-grid").innerHTML = datos.iteraciones
    .map((bloque) => {
      const res = bloque.resumen;
      const fnClase = res.FN === 0 ? "pill-ok-check" : "pill-warn";
      return `
        <article class="card">
          <div class="card-head">
            <div>
              <h2 class="section-title"><span class="accent-bar"></span>Iteración ${res.iteracion}</h2>
              <p class="card-sub">Modo: ${escaparHtml(res.modo_generador)} (${escaparHtml(res.modelo_llm)}) · Casos: ${res.total_casos}</p>
            </div>
            <span class="pill ${fnClase}">FN=${res.FN}</span>
          </div>
          <p class="card-sub" style="margin-left: 0;">
            <strong>VP:</strong> ${res.VP} | <strong>FP:</strong> ${res.FP} |
            <strong>FN:</strong> ${res.FN} | <strong>VN:</strong> ${res.VN} <br/>
            <strong>Hipótesis:</strong> Aceptadas=${res.afirmaciones_aceptadas},
            Rechazadas=${res.afirmaciones_rechazadas}, SinEvidencia=${res.afirmaciones_sin_evidencia}
          </p>
        </article>
      `;
    })
    .join("");

  const ultima = datos.iteraciones[datos.iteraciones.length - 1];
  document.getElementById("tbody-mutantes").innerHTML = ultima.matriz
    .filter((fila) => fila.es_mutante)
    .map((fila) => {
      const clase = fila.clasificacion === "VP" ? "pill-ok-check" : "pill-crit";
      const casoTxt = fila.primer_fallo ? `${fila.primer_fallo.caso_id} (${fila.primer_fallo.validador})` : "-";
      return `
        <tr>
          <td><strong>${escaparHtml(fila.objetivo)}</strong></td>
          <td><span class="pill ${clase}">${fila.clasificacion}</span></td>
          <td>${fila.casos_fallidos}/${fila.casos_evaluados}</td>
          <td><small>${escaparHtml(casoTxt)}</small></td>
        </tr>
      `;
    })
    .join("");

  const listaHip = [];
  datos.iteraciones.forEach((bloque) => {
    bloque.hipotesis.forEach((hip) => {
      listaHip.push(
        `
          <div class="hipotesis-item ${hip.veredicto}">
            <strong>${hip.identificador}</strong> · ${escaparHtml(hip.algoritmo)}.${escaparHtml(hip.propiedad)}
            &rarr; <strong>${hip.veredicto}</strong><br/>
            <small>${escaparHtml(hip.justificacion)} | Evaluador: ${escaparHtml(hip.motivo)}</small>
          </div>
        `
      );
    });
  });
  document.getElementById("agente-hipotesis-lista").innerHTML = listaHip.join("");
}

async function ejecutarAuditoriaEnVivo() {
  const boton = document.getElementById("btn-ejecutar-agente");
  const banner = document.getElementById("agente-banner-estado");
  const badge = document.getElementById("agente-modo-badge");
  const modo = document.getElementById("agente-modo").value;

  boton.disabled = true;
  boton.textContent = "Auditando en sandbox...";
  banner.classList.add("hidden");

  try {
    const resultado = await consumirApi("/api/auditoria/ejecutar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        modo,
        fallback_auto: "programatico",
        max_iteraciones: Number(document.getElementById("agente-max-it").value) || 3,
        semilla: Number(document.getElementById("agente-semilla").value) || 2026,
        persistir_archivos: false,
      }),
    });
    renderizarAuditoriaAgente(resultado);
    const ultimoModo = resultado.iteraciones[resultado.iteraciones.length - 1].resumen.modo_generador;
    badge.textContent = `Modo ejecutado: ${ultimoModo}`;
    if (resultado.fallback_activado) {
      banner.textContent =
        "Qwen 2.5 local no respondió: se activó automáticamente el respaldo programático determinista.";
      banner.classList.remove("hidden");
    }
  } catch (error) {
    banner.textContent = `Error al ejecutar agente: ${error.message}`;
    banner.classList.remove("hidden");
  } finally {
    boton.disabled = false;
    boton.textContent = "Ejecutar auditoría completa";
  }
}

async function cargarBitacoraAccesosSqlite() {
  const tablaAccesos = document.getElementById("tbody-accesos-sqlite");
  if (!tablaAccesos) {
    return;
  }
  const datosAccesos = await consumirApi("/api/auth/accesos");
  tablaAccesos.innerHTML = (datosAccesos.accesos || [])
    .map((itemAcceso) => {
      const claseAccion =
        itemAcceso.accion === "login_ok"
          ? "pill pill-ok-check"
          : itemAcceso.accion === "login_fallido"
            ? "pill pill-crit"
            : "pill pill-neutral";
      return `
        <tr>
          <td>${escaparHtml(itemAcceso.fecha_utc)}</td>
          <td><strong>${escaparHtml(itemAcceso.usuario)}</strong></td>
          <td>${escaparHtml(itemAcceso.rol)}</td>
          <td><span class="${claseAccion}">${escaparHtml(itemAcceso.accion)}</span></td>
        </tr>
      `;
    })
    .join("");
}

async function cargarExperimentosYLogs() {
  const datosExp = await consumirApi("/api/experimentos/resumen");
  if (datosExp.disponible) {
    const amb = datosExp.ambiente || {};
    document.getElementById("exp-ambiente").textContent =
      `${amb.sistema_operativo || ""} | ${amb.python_version || ""} | Repeticiones: ${datosExp.repeticiones}`;
    document.getElementById("tbody-experimentos").innerHTML = (datosExp.resumen || [])
      .filter((fila) => fila.tamano === 1500 || fila.tamano === 5000)
      .map(
        (fila) => `
          <tr>
            <td>${escaparHtml(fila.familia)}</td>
            <td><strong>${escaparHtml(fila.algoritmo)}</strong></td>
            <td>${fila.tamano}</td>
            <td>${Number(fila.mediana_ms).toFixed(4)}</td>
            <td>${Number(fila.iqr_ms).toFixed(4)}</td>
          </tr>
        `
      )
      .join("");
  }

  const datosAudit = await consumirApi("/api/auditoria/ultimo");
  if (datosAudit.matriz) {
    renderizarAuditoriaAgente(datosAudit.matriz);
  }
  document.getElementById("tbody-jsonl").innerHTML = (datosAudit.ultimos_eventos_jsonl || [])
    .slice()
    .reverse()
    .map(
      (ev) => `
        <tr>
          <td>${ev.iteracion}</td>
          <td>${escaparHtml(ev.tipo_evento)}</td>
          <td>${escaparHtml(ev.objetivo)}</td>
          <td><strong>${escaparHtml(ev.veredicto)}</strong></td>
          <td>${escaparHtml(ev.clasificacion)}</td>
        </tr>
      `
    )
    .join("");

  await cargarBitacoraAccesosSqlite();
}

async function descargarInforme(formato, origenDatos) {
  const titulo =
    origenDatos === "simulacion"
      ? "Informe Comparativo Turno en Vivo COMPUDOR"
      : "Informe Comparativo de Lote Procesado COMPUDOR";

  const respuesta = await fetch("/api/informes/descargar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      formato,
      titulo_turno: titulo,
      origen_datos: origenDatos,
    }),
  });
  if (!respuesta.ok) {
    alert("No se pudo generar el informe solicitado.");
    return;
  }
  const archivoBlob = await respuesta.blob();
  const urlDescarga = URL.createObjectURL(archivoBlob);
  const enlace = document.createElement("a");
  const extension = formato === "pdf" ? "pdf" : formato === "csv" ? "csv" : "json";
  enlace.href = urlDescarga;
  enlace.download = `COMPUDOR_informe_comparativo.${extension}`;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(urlDescarga);
}

window.descargarInforme = descargarInforme;

function detenerFlujoAutomaticoSiActivo() {
  if (temporizadorStream) {
    clearInterval(temporizadorStream);
    temporizadorStream = null;
    actualizarIndicadorLive(false);
  }
}

function mostrarPantallaLogin() {
  document.querySelectorAll("dialog[open]").forEach((dialogo) => dialogo.close());
  detenerFlujoAutomaticoSiActivo();
  sesionActual = null;
  document.getElementById("app-shell-principal").classList.add("hidden");
  document.getElementById("pantalla-login").classList.remove("hidden");
}

function aplicarPermisosDeRol(perfilUsuario) {
  sesionActual = perfilUsuario;
  document.getElementById("pantalla-login").classList.add("hidden");
  document.getElementById("app-shell-principal").classList.remove("hidden");

  const etiquetaRol = perfilUsuario.rol === "ti" ? "Usuario TI" : "Operador";
  document.getElementById("usuario-actual-badge").textContent =
    `${etiquetaRol} · ${perfilUsuario.usuario}`;

  const botonesNav = document.querySelectorAll(".sidebar-nav .nav-item");
  const paneles = document.querySelectorAll(".tab-panel");
  let primerBotonPermitido = null;

  botonesNav.forEach((boton) => {
    const rolesPermitidos = (boton.dataset.roles || "").split(",").map((item) => item.trim());
    const visible = rolesPermitidos.includes(perfilUsuario.rol);
    boton.classList.toggle("hidden", !visible);
    boton.classList.remove("active");
    if (visible && !primerBotonPermitido) {
      primerBotonPermitido = boton;
    }
  });

  paneles.forEach((panel) => panel.classList.remove("active"));

  const bloqueApiLinks = document.getElementById("sidebar-api-links");
  if (bloqueApiLinks) {
    bloqueApiLinks.classList.toggle("hidden", !perfilUsuario.puede_ver_api);
  }

  if (primerBotonPermitido) {
    primerBotonPermitido.click();
  }

  cargarEstadoInicialSimulacion();
  if (perfilUsuario.rol === "ti") {
    procesarSintetico();
    cargarExperimentosYLogs();
  }
  actualizarEstadoSistema();
}

async function manejarSubmitLogin(eventoSubmit) {
  eventoSubmit.preventDefault();
  const cajaError = document.getElementById("login-error");
  cajaError.classList.add("hidden");

  const usuario = document.getElementById("login-usuario").value.trim();
  const clave = document.getElementById("login-clave").value;

  try {
    const respuestaAuth = await consumirApi("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ usuario, clave }),
    });
    localStorage.setItem(CLAVE_TOKEN_SESION, respuestaAuth.token);
    aplicarPermisosDeRol(respuestaAuth.usuario);
  } catch (errorAuth) {
    cajaError.textContent = errorAuth.message || "Credenciales inválidas.";
    cajaError.classList.remove("hidden");
  }
}

async function cerrarSesionActual() {
  const tokenGuardado = localStorage.getItem(CLAVE_TOKEN_SESION);
  if (tokenGuardado) {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${tokenGuardado}` },
      });
    } catch (_errorLogout) {
    }
  }
  localStorage.removeItem(CLAVE_TOKEN_SESION);
  mostrarPantallaLogin();
}

async function verificarSesionPersistida() {
  const tokenGuardado = localStorage.getItem(CLAVE_TOKEN_SESION);
  if (!tokenGuardado) {
    mostrarPantallaLogin();
    return;
  }
  try {
    const perfil = await consumirApi("/api/auth/perfil", {
      headers: { Authorization: `Bearer ${tokenGuardado}` },
    });
    aplicarPermisosDeRol(perfil);
  } catch (_errorToken) {
    localStorage.removeItem(CLAVE_TOKEN_SESION);
    mostrarPantallaLogin();
  }
}

let temporizadorCierreDetalle = null;

function cerrarDetalleAlerta() {
  const dialogo = document.getElementById("dialogo-alerta");
  if (!dialogo.open || dialogo.classList.contains("cerrando")) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    dialogo.close();
    return;
  }
  dialogo.classList.add("cerrando");
  temporizadorCierreDetalle = setTimeout(() => dialogo.close(), 150);
}

function abrirDetalleAlerta(identificador) {
  const evento = resultadoSimulacionActual?.reporte_s2.find((item) => item.identificador === identificador);
  if (!evento) return;
  const detalle = evento.detalle;
  const campos = [
    ["Origen", formatearOrigen(evento.origen)],
    ["Fecha del evento", formatearFechaHora(evento.marca_tiempo)],
    ["Criticidad", `${evento.criticidad} / 1000`],
    ["Estado", evento.banda],
    ["Posición en S2", evento.posicion],
    ["En alertas prioritarias", resultadoSimulacionActual.tablero_s1.some((e) => e.identificador === identificador) ? "Sí" : "No"],
  ];
  if (detalle) {
    campos.push(["Equipo", detalle.equipo], ["Canal", detalle.canal], ["Latencia", `${detalle.latencia_ms} ms`],
      ["Reintentos", detalle.reintentos], ["Pérdida de paquetes", `${detalle.perdida_paquetes_pct} %`]);
  }
  document.getElementById("detalle-alerta-titulo").textContent = `Alerta #${identificador}`;
  document.getElementById("detalle-alerta-contenido").innerHTML = `
    <p class="detalle-nota">${escaparHtml(detalle?.tipo || "Datos del evento")} · Datos al abrir el detalle</p>
    <p class="detalle-descripcion">${escaparHtml(detalle?.descripcion || "Información recibida del evento seleccionado.")}</p>
    <dl class="detalle-grid">${campos.map(([nombre, valor]) => `<div><dt>${escaparHtml(nombre)}</dt><dd>${escaparHtml(valor)}</dd></div>`).join("")}</dl>`;
  document.getElementById("dialogo-alerta").showModal();
}

document.addEventListener("DOMContentLoaded", () => {
  const dialogoDetalle = document.getElementById("dialogo-alerta");
  dialogoDetalle.querySelector("form").addEventListener("submit", (evento) => {
    evento.preventDefault();
    cerrarDetalleAlerta();
  });
  dialogoDetalle.addEventListener("cancel", (evento) => {
    evento.preventDefault();
    cerrarDetalleAlerta();
  });
  dialogoDetalle.addEventListener("close", () => {
    clearTimeout(temporizadorCierreDetalle);
    temporizadorCierreDetalle = null;
    dialogoDetalle.classList.remove("cerrando");
  });
  for (const id of ["tbody-s1", "tbody-s2"]) {
    document.getElementById(id).addEventListener("click", (evento) => {
      const fila = evento.target.closest("tr[data-alerta-id]");
      if (fila) abrirDetalleAlerta(Number(fila.dataset.alertaId));
    });
  }

  inicializarNavegacion();

  document.getElementById("form-login").addEventListener("submit", manejarSubmitLogin);
  document.getElementById("btn-cerrar-sesion").addEventListener("click", cerrarSesionActual);
  document.getElementById("btn-demo-operador").addEventListener("click", () => {
    document.getElementById("login-usuario").value = "operador";
    document.getElementById("login-clave").value = "Monitoreo2026!";
  });
  document.getElementById("btn-demo-ti").addEventListener("click", () => {
    document.getElementById("login-usuario").value = "ti_admin";
    document.getElementById("login-clave").value = "CompudorTI2026!";
  });

  document.getElementById("btn-toggle-config").addEventListener("click", () => {
    document.getElementById("drawer-config-sim").classList.toggle("hidden");
  });
  document.getElementById("btn-toggle-detalle").addEventListener("click", () => {
    document.getElementById("drawer-detalle-tecnico").classList.toggle("hidden");
  });

  document.getElementById("btn-stream-toggle").addEventListener("click", alternarFlujoAutomatico);
  document
    .getElementById("btn-tick-aleatorio")
    .addEventListener("click", () => dispararTickSimulacion(5, "aleatoria"));
  document
    .getElementById("btn-tick-emergencia")
    .addEventListener("click", () => dispararTickSimulacion(3, "emergencia_critica"));
  document
    .getElementById("btn-tick-avalancha")
    .addEventListener("click", () => dispararTickSimulacion(40, "avalancha_repetidos"));
  document.getElementById("btn-sim-reiniciar").addEventListener("click", reiniciarTurnoSimulacion);

  document
    .getElementById("btn-quick-aleatorio")
    .addEventListener("click", () => dispararTickSimulacion(5, "aleatoria"));
  document
    .getElementById("btn-quick-emergencia")
    .addEventListener("click", () => dispararTickSimulacion(3, "emergencia_critica"));
  document
    .getElementById("btn-quick-avalancha")
    .addEventListener("click", () => dispararTickSimulacion(40, "avalancha_repetidos"));

  document.getElementById("s2-filtro-estado").addEventListener("change", () => {
    paginaActualS2 = 1;
    renderizarTablaS2Paginada();
  });
  document.getElementById("s2-filtro-origen").addEventListener("change", () => {
    paginaActualS2 = 1;
    renderizarTablaS2Paginada();
  });
  document.getElementById("s2-busqueda").addEventListener("input", () => {
    paginaActualS2 = 1;
    renderizarTablaS2Paginada();
  });

  document.getElementById("btn-procesar-sintetico").addEventListener("click", procesarSintetico);
  document.getElementById("btn-procesar-json").addEventListener("click", procesarJsonPersonalizado);
  document.getElementById("btn-procesar-csv").addEventListener("click", procesarCsvSubido);
  document.getElementById("btn-cargar-ejemplo-json").addEventListener("click", () => {
    document.getElementById("cmp-json-texto").value = JSON.stringify(
      [
        { identificador: 101, marca_tiempo: 1763000100, origen: "erp", criticidad: 280 },
        { identificador: 102, marca_tiempo: 1763000120, origen: "laminador", criticidad: 780 },
        { identificador: 103, marca_tiempo: 1763000135, origen: "alto_horno", criticidad: 940 },
        { identificador: 104, marca_tiempo: 1763000145, origen: "enlace_planta", criticidad: 960 },
        { identificador: 105, marca_tiempo: 1763000110, origen: "mainframe", criticidad: 540 },
        { identificador: 106, marca_tiempo: 1763000142, origen: "alto_horno", criticidad: 940 },
      ],
      null,
      2
    );
  });

  document.getElementById("btn-ejecutar-agente").addEventListener("click", ejecutarAuditoriaEnVivo);
  document.getElementById("btn-recargar-logs").addEventListener("click", cargarExperimentosYLogs);

  document.getElementById("btn-cargar-ejemplo-json").click();
  verificarSesionPersistida();
});
