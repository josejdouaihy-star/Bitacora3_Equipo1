let bandejaEventos = [];
let contadorIdLocal = 500;
let ultimoResultadoCliente = null;
let ultimosEventosEnviados = null;
let historialLlamadasHttp = [];
let vistaInspectorActual = "request";
let datosInspectorActual = {
  endpoint: "POST /api/eventos/procesar",
  status: "-",
  latenciaMs: 0,
  requestTexto: "{}",
  responseTexto: "{}",
  curlTexto: "",
};

const NOMBRES_ORIGEN = {
  alto_horno: "Alto horno",
  laminador: "Laminador",
  enlace_planta: "Enlace de planta",
  erp: "ERP",
  mainframe: "Mainframe",
};

function formatearOrigen(codigo) {
  return NOMBRES_ORIGEN[codigo] || codigo;
}

function escaparHtml(texto) {
  return String(texto)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatearHora(marcaTiempo) {
  return new Date(Number(marcaTiempo) * 1000).toTimeString().slice(0, 8);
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

function calcularCriticidadLocal() {
  const severidad = Math.max(0, Math.min(6, Number(document.getElementById("cli-severidad").value) || 0));
  const impacto = Math.max(0, Math.min(3, Number(document.getElementById("cli-impacto").value) || 0));
  const desviacion = Math.max(0, Math.min(4, Number(document.getElementById("cli-desviacion").value) || 0));
  const valor = Math.max(0, Math.min(1000, 100 * severidad + 80 * impacto + 20 * desviacion));
  document.getElementById("cli-crit-preview").textContent = valor;
  return valor;
}

function renderizarBandeja() {
  document.getElementById("cli-bandeja-count").textContent = `${bandejaEventos.length} en bandeja`;
  const cuerpo = document.getElementById("cli-tbody-bandeja");
  if (!bandejaEventos.length) {
    cuerpo.innerHTML = '<tr><td colspan="5">No hay alertas en la bandeja.</td></tr>';
    return;
  }
  cuerpo.innerHTML = bandejaEventos
    .map(
      (item, indice) => `
        <tr>
          <td>#${item.identificador}</td>
          <td>${escaparHtml(formatearOrigen(item.origen))}</td>
          <td><strong>${item.criticidad}</strong></td>
          <td>${formatearHora(item.marca_tiempo)}</td>
          <td><button class="link-btn" onclick="eliminarAlertaBandeja(${indice})">Quitar</button></td>
        </tr>
      `
    )
    .join("");
}

window.eliminarAlertaBandeja = function eliminarAlertaBandeja(indice) {
  bandejaEventos.splice(indice, 1);
  renderizarBandeja();
};

function cargarLoteEjemplo() {
  const tiempoBase = Math.floor(Date.now() / 1000) - 120;
  bandejaEventos = [
    { identificador: 101, marca_tiempo: tiempoBase + 10, origen: "erp", criticidad: 240 },
    { identificador: 102, marca_tiempo: tiempoBase + 22, origen: "alto_horno", criticidad: 940 },
    { identificador: 103, marca_tiempo: tiempoBase + 35, origen: "laminador", criticidad: 620 },
    { identificador: 104, marca_tiempo: tiempoBase + 40, origen: "enlace_planta", criticidad: 960 },
    { identificador: 105, marca_tiempo: tiempoBase + 52, origen: "mainframe", criticidad: 360 },
    { identificador: 106, marca_tiempo: tiempoBase + 61, origen: "alto_horno", criticidad: 940 },
    { identificador: 107, marca_tiempo: tiempoBase + 70, origen: "laminador", criticidad: 880 },
    { identificador: 108, marca_tiempo: tiempoBase + 75, origen: "erp", criticidad: 180 },
    { identificador: 109, marca_tiempo: tiempoBase + 84, origen: "alto_horno", criticidad: 780 },
    { identificador: 110, marca_tiempo: tiempoBase + 90, origen: "laminador", criticidad: 780 },
    { identificador: 111, marca_tiempo: tiempoBase + 98, origen: "enlace_planta", criticidad: 460 },
    { identificador: 112, marca_tiempo: tiempoBase + 105, origen: "mainframe", criticidad: 140 },
  ];
  renderizarBandeja();
}

function agregarAlertaManual() {
  contadorIdLocal += 1;
  const criticidad = calcularCriticidadLocal();
  const origen = document.getElementById("cli-origen").value;
  bandejaEventos.unshift({
    identificador: contadorIdLocal,
    marca_tiempo: Math.floor(Date.now() / 1000),
    origen,
    criticidad,
  });
  renderizarBandeja();
}

function mostrarErrorCliente(mensaje) {
  const caja = document.getElementById("cli-error");
  if (!mensaje) {
    caja.classList.add("hidden");
    caja.textContent = "";
    return;
  }
  caja.textContent = mensaje;
  caja.classList.remove("hidden");
}

function actualizarVistaInspector() {
  document.getElementById("insp-endpoint").textContent = datosInspectorActual.endpoint;
  const pill = document.getElementById("insp-status");
  pill.textContent = `HTTP ${datosInspectorActual.status}`;
  pill.className =
    datosInspectorActual.status >= 200 && datosInspectorActual.status < 300
      ? "pill pill-ok-check"
      : "pill pill-crit";
  document.getElementById("insp-latencia").textContent = `${datosInspectorActual.latenciaMs} ms`;

  const cajaCodigo = document.getElementById("insp-code-box");
  if (vistaInspectorActual === "request") {
    cajaCodigo.textContent = datosInspectorActual.requestTexto;
  } else if (vistaInspectorActual === "response") {
    cajaCodigo.textContent = datosInspectorActual.responseTexto;
  } else {
    cajaCodigo.textContent = datosInspectorActual.curlTexto;
  }

  document.getElementById("insp-tbody-historial").innerHTML = historialLlamadasHttp
    .map(
      (item) => `
        <tr>
          <td>${item.hora}</td>
          <td><code>${escaparHtml(item.endpoint)}</code></td>
          <td><strong>${item.status}</strong></td>
          <td>${item.latenciaMs} ms</td>
        </tr>
      `
    )
    .join("");
}

function registrarLlamadaInspector(endpoint, status, latenciaMs, requestTexto, responseTexto, curlTexto) {
  datosInspectorActual = {
    endpoint,
    status,
    latenciaMs,
    requestTexto,
    responseTexto,
    curlTexto,
  };
  historialLlamadasHttp.unshift({
    hora: new Date().toTimeString().slice(0, 8),
    endpoint,
    status,
    latenciaMs,
  });
  historialLlamadasHttp = historialLlamadasHttp.slice(0, 8);
  actualizarVistaInspector();
}

function renderizarRespuestaCliente(datos) {
  ultimoResultadoCliente = datos;
  document.getElementById("cli-resumen-respuesta").textContent =
    `Procesadas ${datos.total_eventos} alertas · Top-${datos.cantidad_top} priorizado · ` +
    `Top-K ${datos.aceleracion_topk.vs_heapsort}x más rápido que Heapsort.`;

  const cert = datos.certificacion;
  document.getElementById("cli-cert-badges").innerHTML = `
    <span class="pill ${cert.top_k_valido ? "pill-ok-check" : "pill-crit"}">Certificado Top-K O(n): ${cert.top_k_valido ? "OK" : "FALLO"}</span>
    <span class="pill ${cert.coincidencia_heapsort_quicksort ? "pill-ok-check" : "pill-crit"}">Heapsort == Quicksort 3v: ${cert.coincidencia_heapsort_quicksort ? "OK" : "NO"}</span>
    <span class="pill ${cert.diferencial_timsort_ok ? "pill-ok-check" : "pill-crit"}">Diferencial sorted/heapq: ${cert.diferencial_timsort_ok ? "OK" : "NO"}</span>
  `;

  document.getElementById("cli-tbody-tiempos").innerHTML = datos.comparativa_algoritmos
    .map(
      (alg) => `
        <tr>
          <td><strong>${escaparHtml(alg.algoritmo)}</strong></td>
          <td>${alg.tiempo_ms.toFixed(4)} ms</td>
          <td><span class="pill ${alg.valido ? "pill-ok-check" : "pill-crit"}">${alg.valido ? "OK" : "FALLO"}</span></td>
        </tr>
      `
    )
    .join("");

  document.getElementById("cli-tbody-prioritarias").innerHTML = datos.tablero_s1
    .map(
      (item) => `
        <tr>
          <td><strong>#${item.posicion}</strong></td>
          <td>${item.identificador}</td>
          <td>${escaparHtml(formatearOrigen(item.origen))}</td>
          <td>${renderizarBarraCriticidad(item.criticidad)}</td>
          <td>${formatearBandaPill(item.banda)}</td>
        </tr>
      `
    )
    .join("");

  document.getElementById("cli-dl-pdf").disabled = false;
  document.getElementById("cli-dl-csv").disabled = false;
  document.getElementById("cli-dl-json").disabled = false;
  document.getElementById("cli-footer-hora").textContent =
    `Última respuesta API: ${new Date().toTimeString().slice(0, 8)}`;
}

async function enviarLoteJsonApi() {
  mostrarErrorCliente("");
  if (!bandejaEventos.length) {
    mostrarErrorCliente("Agrega al menos una alerta o carga el lote de ejemplo.");
    return;
  }
  const cantidadTop = Number(document.getElementById("cli-topk-manual").value) || 5;
  const payload = {
    eventos: bandejaEventos,
    cantidad_top: cantidadTop,
    incluir_lomuto: true,
  };
  const payloadTexto = JSON.stringify(payload, null, 2);
  const urlBase = window.location.origin;
  const curlCmd =
    `curl -X POST "${urlBase}/api/eventos/procesar" \\\n` +
    `  -H "Content-Type: application/json" \\\n` +
    `  -d '${JSON.stringify(payload)}'`;

  const inicio = performance.now();
  const respuesta = await fetch("/api/eventos/procesar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: payloadTexto,
  });
  const latenciaMs = Math.round(performance.now() - inicio);
  const cuerpo = await respuesta.json();

  registrarLlamadaInspector(
    "POST /api/eventos/procesar",
    respuesta.status,
    latenciaMs,
    payloadTexto,
    JSON.stringify(cuerpo, null, 2),
    curlCmd
  );

  if (!respuesta.ok) {
    mostrarErrorCliente(cuerpo.detail || "Error al procesar alertas en la API.");
    return;
  }
  ultimosEventosEnviados = bandejaEventos.slice();
  renderizarRespuestaCliente(cuerpo);
}

async function enviarCsvApi() {
  mostrarErrorCliente("");
  const inputArchivo = document.getElementById("cli-csv-archivo");
  if (!inputArchivo.files || !inputArchivo.files.length) {
    mostrarErrorCliente("Selecciona un archivo .csv (puedes bajar el CSV de ejemplo ahí mismo).");
    return;
  }
  const archivo = inputArchivo.files[0];
  const cantidadTop = Number(document.getElementById("cli-topk-csv").value) || 10;
  const formulario = new FormData();
  formulario.append("archivo", archivo);
  const endpoint = `/api/eventos/subir-csv?cantidad_top=${cantidadTop}&incluir_lomuto=true`;
  const urlBase = window.location.origin;

  const inicio = performance.now();
  const respuesta = await fetch(endpoint, { method: "POST", body: formulario });
  const latenciaMs = Math.round(performance.now() - inicio);
  const cuerpo = await respuesta.json();

  registrarLlamadaInspector(
    `POST ${endpoint}`,
    respuesta.status,
    latenciaMs,
    `multipart/form-data\narchivo: ${archivo.name} (${archivo.size} bytes)\ncantidad_top: ${cantidadTop}`,
    JSON.stringify(cuerpo, null, 2),
    `curl -X POST "${urlBase}${endpoint}" \\\n  -F "archivo=@${archivo.name}"`
  );

  if (!respuesta.ok) {
    mostrarErrorCliente(cuerpo.detail || "Error al procesar el archivo CSV.");
    return;
  }
  ultimosEventosEnviados = null;
  renderizarRespuestaCliente(cuerpo);
}

async function descargarInformeDesdeCliente(formato) {
  if (!ultimoResultadoCliente) {
    return;
  }
  const payload = ultimosEventosEnviados
    ? {
        formato,
        titulo_turno: "Informe Administrativo COMPUDOR (Cliente API)",
        origen_datos: "personalizado",
        eventos: ultimosEventosEnviados,
        cantidad_top: ultimoResultadoCliente.cantidad_top,
      }
    : {
        formato,
        titulo_turno: "Informe Administrativo COMPUDOR (CSV vía API)",
        origen_datos: "ultimo_procesamiento",
        cantidad_top: ultimoResultadoCliente.cantidad_top,
      };

  const payloadTexto = JSON.stringify(payload, null, 2);
  const urlBase = window.location.origin;
  const inicio = performance.now();
  const respuesta = await fetch("/api/informes/descargar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: payloadTexto,
  });
  const latenciaMs = Math.round(performance.now() - inicio);

  if (!respuesta.ok) {
    mostrarErrorCliente("No se pudo descargar el informe.");
    return;
  }

  const blobArchivo = await respuesta.blob();
  registrarLlamadaInspector(
    "POST /api/informes/descargar",
    respuesta.status,
    latenciaMs,
    payloadTexto,
    `Archivo binario generado (${blobArchivo.type}, ${blobArchivo.size} bytes)`,
    `curl -X POST "${urlBase}/api/informes/descargar" \\\n  -H "Content-Type: application/json" \\\n  -d '${JSON.stringify(payload)}' --output informe.${formato}`
  );

  const urlDescarga = URL.createObjectURL(blobArchivo);
  const enlace = document.createElement("a");
  enlace.href = urlDescarga;
  enlace.download = `COMPUDOR_administrativo.${formato}`;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(urlDescarga);
}

function inicializarTabsCliente() {
  const tabsEntrada = document.querySelectorAll("[data-cli-tab]");
  tabsEntrada.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabsEntrada.forEach((item) => item.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("cli-panel-manual").classList.toggle("active", btn.dataset.cliTab === "manual");
      document.getElementById("cli-panel-csv").classList.toggle("active", btn.dataset.cliTab === "csv");
    });
  });

  const tabsInsp = document.querySelectorAll("[data-insp-view]");
  tabsInsp.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabsInsp.forEach((item) => item.classList.remove("active"));
      btn.classList.add("active");
      vistaInspectorActual = btn.dataset.inspView;
      actualizarVistaInspector();
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  inicializarTabsCliente();

  ["cli-severidad", "cli-impacto", "cli-desviacion"].forEach((idCampo) => {
    document.getElementById(idCampo).addEventListener("input", calcularCriticidadLocal);
  });

  document.getElementById("cli-btn-agregar").addEventListener("click", agregarAlertaManual);
  document.getElementById("cli-btn-lote-ejemplo").addEventListener("click", cargarLoteEjemplo);
  document.getElementById("cli-btn-limpiar").addEventListener("click", () => {
    bandejaEventos = [];
    renderizarBandeja();
  });

  document.getElementById("cli-btn-enviar-json").addEventListener("click", enviarLoteJsonApi);
  document.getElementById("cli-btn-subir-csv").addEventListener("click", enviarCsvApi);

  document.getElementById("cli-dl-pdf").addEventListener("click", () => descargarInformeDesdeCliente("pdf"));
  document.getElementById("cli-dl-csv").addEventListener("click", () => descargarInformeDesdeCliente("csv"));
  document.getElementById("cli-dl-json").addEventListener("click", () => descargarInformeDesdeCliente("json"));

  document.getElementById("cli-btn-copiar-curl").addEventListener("click", async () => {
    if (datosInspectorActual.curlTexto && navigator.clipboard) {
      await navigator.clipboard.writeText(datosInspectorActual.curlTexto);
      document.getElementById("cli-btn-copiar-curl").textContent = "cURL copiado";
      setTimeout(() => {
        document.getElementById("cli-btn-copiar-curl").textContent = "Copiar cURL";
      }, 1500);
    }
  });

  calcularCriticidadLocal();
  cargarLoteEjemplo();
  enviarLoteJsonApi();
});
