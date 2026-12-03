from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from algorithms.eventos_sidor import generar_lote_eventos_sidor
from api.esquemas import (
    SolicitudAuditoriaAgente,
    SolicitudCsvTexto,
    SolicitudInformeDescarga,
    SolicitudProcesamientoEventos,
    SolicitudSimulacionIniciar,
    SolicitudSimulacionTick,
)
from api.generador_informe import GeneradorInformeSidor
from api.servicio_sidor import ServicioAuditoriaSidor


def crear_aplicacion(ruta_raiz=None):
    raiz_proyecto = Path(ruta_raiz) if ruta_raiz else Path(__file__).resolve().parent.parent
    carpeta_web = raiz_proyecto / "web"
    carpeta_assets = carpeta_web / "assets"
    carpeta_graficas = raiz_proyecto / "experiments" / "graficas"

    servicio = ServicioAuditoriaSidor(ruta_raiz=raiz_proyecto)
    generador_informe = GeneradorInformeSidor()

    tags_openapi = [
        {"name": "Sistema", "description": "Estado del servicio, modelo Qwen 2.5 local y fallback programatico."},
        {"name": "Tableros y Datos", "description": "Procesamiento, ordenamiento y comparativa de eventos SIDOR (JSON o CSV)."},
        {"name": "Simulacion en Vivo", "description": "Generador dinamico de alertas aleatorias, emergencias y avalanchas."},
        {"name": "Agente de Auditoria", "description": "Ejecucion del ciclo completo con Qwen 2.5 / Programatico / Replay."},
        {"name": "Informes", "description": "Descarga de informe comparativo y ordenado en PDF, CSV o JSON."},
        {"name": "Experimentos", "description": "Datos empiricos Mediana e IQR y trazabilidad en disco."},
    ]

    aplicacion = FastAPI(
        title="SIDOR · API de Auditoria Algoritmica y Tableros",
        description=(
            "API REST y Swagger UI del Equipo 1 para priorizacion en tiempo real (Tablero S1 Top-K), "
            "cierre de turno (Reporte S2 Heapsort / Quicksort 3 vias), simulacion dinamica de alertas "
            "y auditoria con Qwen 2.5-coder:3b local y respaldo programatico determinista."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_tags=tags_openapi,
    )

    aplicacion.state.servicio = servicio
    aplicacion.state.generador_informe = generador_informe
    aplicacion.state.carpeta_web = carpeta_web

    if carpeta_assets.exists():
        aplicacion.mount("/assets", StaticFiles(directory=str(carpeta_assets)), name="assets")
    if carpeta_graficas.exists():
        aplicacion.mount("/graficas", StaticFiles(directory=str(carpeta_graficas)), name="graficas")

    @aplicacion.get("/", include_in_schema=False)
    def servir_pantalla_principal():
        ruta_html = carpeta_web / "index.html"
        if not ruta_html.exists():
            raise HTTPException(status_code=404, detail="Interfaz web no encontrada.")
        return FileResponse(str(ruta_html), headers={"Cache-Control": "no-store, max-age=0"})

    @aplicacion.get("/styles.css", include_in_schema=False)
    def servir_estilos():
        ruta_css = carpeta_web / "styles.css"
        if not ruta_css.exists():
            raise HTTPException(status_code=404, detail="Archivo styles.css no encontrado.")
        return FileResponse(
            str(ruta_css),
            media_type="text/css",
            headers={"Cache-Control": "no-store, max-age=0"},
        )

    @aplicacion.get("/app.js", include_in_schema=False)
    def servir_javascript():
        ruta_js = carpeta_web / "app.js"
        if not ruta_js.exists():
            raise HTTPException(status_code=404, detail="Archivo app.js no encontrado.")
        return FileResponse(
            str(ruta_js),
            media_type="application/javascript",
            headers={"Cache-Control": "no-store, max-age=0"},
        )

    @aplicacion.get("/cliente-sidor", include_in_schema=False)
    def servir_portal_cliente_sidor():
        ruta_cliente = carpeta_web / "cliente_sidor.html"
        if not ruta_cliente.exists():
            raise HTTPException(status_code=404, detail="Portal cliente SIDOR no encontrado.")
        return FileResponse(
            str(ruta_cliente),
            headers={"Cache-Control": "no-store, max-age=0"},
        )

    @aplicacion.get("/cliente-sidor.js", include_in_schema=False)
    def servir_javascript_cliente():
        ruta_js_cliente = carpeta_web / "cliente_sidor.js"
        if not ruta_js_cliente.exists():
            raise HTTPException(status_code=404, detail="Script cliente_sidor.js no encontrado.")
        return FileResponse(
            str(ruta_js_cliente),
            media_type="application/javascript",
            headers={"Cache-Control": "no-store, max-age=0"},
        )

    @aplicacion.get(
        "/api/ejemplos/plantilla.csv",
        tags=["Tableros y Datos"],
        summary="Descargar archivo CSV de ejemplo listo para pruebas de integracion",
    )
    def descargar_plantilla_csv():
        eventos_ejemplo = generar_lote_eventos_sidor(cantidad_eventos=12, semilla=2026)
        lineas = ["identificador,marca_tiempo,origen,criticidad"]
        for item in eventos_ejemplo:
            lineas.append(
                f"{item.identificador},{item.marca_tiempo},{item.origen},{item.criticidad}"
            )
        contenido_csv = ("\n".join(lineas) + "\n").encode("utf-8")
        return Response(
            content=contenido_csv,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="SIDOR_ejemplo_alertas.csv"'},
        )

    @aplicacion.get("/api/estado", tags=["Sistema"], summary="Consultar estado del sistema y disponibilidad de Qwen 2.5")
    def consultar_estado():
        return servicio.consultar_estado_sistema()

    @aplicacion.post(
        "/api/eventos/procesar",
        tags=["Tableros y Datos"],
        summary="Procesar alertas SIDOR, validar salidas y comparar tiempos de algoritmos",
    )
    def procesar_eventos(solicitud: SolicitudProcesamientoEventos):
        try:
            if solicitud.eventos:
                lista_eventos = servicio.construir_eventos_desde_entrada(solicitud.eventos)
            else:
                lista_eventos = generar_lote_eventos_sidor(
                    cantidad_eventos=solicitud.cantidad_sintetica,
                    semilla=solicitud.semilla,
                )
            return servicio.procesar_y_comparar_eventos(
                lista_eventos=lista_eventos,
                cantidad_top=solicitud.cantidad_top,
                semilla=solicitud.semilla,
                incluir_lomuto=solicitud.incluir_lomuto,
            )
        except ValueError as error_validacion:
            raise HTTPException(status_code=400, detail=str(error_validacion)) from error_validacion

    @aplicacion.post(
        "/api/eventos/procesar-csv-texto",
        tags=["Tableros y Datos"],
        summary="Procesar alertas enviadas en formato CSV de texto plano",
    )
    def procesar_csv_texto(solicitud: SolicitudCsvTexto):
        try:
            lista_eventos = servicio.parsear_csv_eventos(solicitud.contenido_csv)
            return servicio.procesar_y_comparar_eventos(
                lista_eventos=lista_eventos,
                cantidad_top=solicitud.cantidad_top,
                incluir_lomuto=solicitud.incluir_lomuto,
            )
        except ValueError as error_csv:
            raise HTTPException(status_code=400, detail=str(error_csv)) from error_csv

    @aplicacion.post(
        "/api/eventos/subir-csv",
        tags=["Tableros y Datos"],
        summary="Subir archivo .csv de alertas SIDOR para ordenar y comparar",
    )
    async def subir_archivo_csv(
        archivo: UploadFile = File(..., description="Archivo CSV con identificador,marca_tiempo,origen,criticidad"),
        cantidad_top: int = Query(default=10, ge=1, le=100),
        incluir_lomuto: bool = Query(default=False),
    ):
        try:
            contenido_bytes = await archivo.read()
            texto_csv = contenido_bytes.decode("utf-8-sig")
            lista_eventos = servicio.parsear_csv_eventos(texto_csv)
            return servicio.procesar_y_comparar_eventos(
                lista_eventos=lista_eventos,
                cantidad_top=cantidad_top,
                incluir_lomuto=incluir_lomuto,
            )
        except UnicodeDecodeError as error_codificacion:
            raise HTTPException(status_code=400, detail="El archivo CSV debe estar codificado en UTF-8.") from error_codificacion
        except ValueError as error_csv:
            raise HTTPException(status_code=400, detail=str(error_csv)) from error_csv

    @aplicacion.get(
        "/api/simulacion/estado",
        tags=["Simulacion en Vivo"],
        summary="Obtener el estado actual del turno simulado e historial de tiempos",
    )
    def obtener_estado_simulacion():
        return servicio.obtener_estado_simulacion()

    @aplicacion.post(
        "/api/simulacion/iniciar",
        tags=["Simulacion en Vivo"],
        summary="Reiniciar o iniciar un nuevo turno de alertas aleatorias SIDOR",
    )
    def iniciar_simulacion(solicitud: SolicitudSimulacionIniciar):
        return servicio.iniciar_simulacion(
            cantidad_inicial=solicitud.cantidad_inicial,
            cantidad_top=solicitud.cantidad_top,
            semilla=solicitud.semilla,
            incluir_lomuto=solicitud.incluir_lomuto,
        )

    @aplicacion.post(
        "/api/simulacion/tick",
        tags=["Simulacion en Vivo"],
        summary="Inyectar alertas aleatorias, emergencias o avalancha en tiempo real",
    )
    def ejecutar_tick_simulacion(solicitud: SolicitudSimulacionTick):
        return servicio.ejecutar_tick_simulacion(
            cantidad_nuevas=solicitud.cantidad_nuevas,
            tipo_rafaga=solicitud.tipo_rafaga,
            cantidad_top=solicitud.cantidad_top,
            incluir_lomuto=solicitud.incluir_lomuto,
        )

    @aplicacion.post(
        "/api/auditoria/ejecutar",
        tags=["Agente de Auditoria"],
        summary="Ejecutar ciclo del agente (Qwen 2.5 con fallback programatico)",
    )
    def ejecutar_auditoria(solicitud: SolicitudAuditoriaAgente):
        return servicio.ejecutar_auditoria_agente(
            modo=solicitud.modo,
            fallback_auto=solicitud.fallback_auto,
            max_iteraciones=solicitud.max_iteraciones,
            semilla=solicitud.semilla,
            persistir_archivos=solicitud.persistir_archivos,
        )

    @aplicacion.get(
        "/api/auditoria/ultimo",
        tags=["Agente de Auditoria"],
        summary="Consultar ultima matriz de deteccion y trazas JSONL registradas",
    )
    def consultar_ultima_auditoria():
        return servicio.leer_ultima_auditoria_disco()

    @aplicacion.get(
        "/api/experimentos/resumen",
        tags=["Experimentos"],
        summary="Obtener resumen estadistico (Mediana e IQR) y ruta de grafica",
    )
    def consultar_experimentos():
        return servicio.leer_resumen_experimentos()

    @aplicacion.post(
        "/api/informes/descargar",
        tags=["Informes"],
        summary="Descargar informe comparativo y ordenado en PDF, CSV o JSON",
    )
    def descargar_informe(solicitud: SolicitudInformeDescarga):
        if solicitud.origen_datos == "simulacion":
            datos_procesamiento = servicio.estado_simulacion["resultado_actual"]
        elif solicitud.origen_datos == "personalizado":
            if not solicitud.eventos:
                raise HTTPException(
                    status_code=400,
                    detail="Debe enviar eventos cuando origen_datos es personalizado.",
                )
            lista_eventos = servicio.construir_eventos_desde_entrada(solicitud.eventos)
            datos_procesamiento = servicio.procesar_y_comparar_eventos(
                lista_eventos=lista_eventos,
                cantidad_top=solicitud.cantidad_top,
                registrar_como_ultimo=False,
            )
        else:
            datos_procesamiento = servicio.ultimo_procesamiento or servicio.estado_simulacion["resultado_actual"]

        if not datos_procesamiento:
            raise HTTPException(status_code=400, detail="No hay datos procesados disponibles para exportar.")

        auditoria_info = servicio.ultima_auditoria or servicio.leer_ultima_auditoria_disco().get("matriz")

        if solicitud.formato == "csv":
            contenido_bytes = generador_informe.generar_csv(datos_procesamiento)
            return Response(
                content=contenido_bytes,
                media_type="text/csv; charset=utf-8",
                headers={"Content-Disposition": 'attachment; filename="SIDOR_reporte_ordenado.csv"'},
            )

        if solicitud.formato == "json":
            contenido_bytes = generador_informe.generar_json(datos_procesamiento, auditoria_info)
            return Response(
                content=contenido_bytes,
                media_type="application/json; charset=utf-8",
                headers={"Content-Disposition": 'attachment; filename="SIDOR_informe_auditoria.json"'},
            )

        ruta_logo = carpeta_assets / "logo_sidor.png"
        contenido_pdf = generador_informe.generar_pdf(
            resultado_procesamiento=datos_procesamiento,
            auditoria_reciente=auditoria_info,
            titulo_turno=solicitud.titulo_turno,
            ruta_logo=ruta_logo,
        )
        return Response(
            content=contenido_pdf,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="SIDOR_informe_comparativo.pdf"'},
        )

    return aplicacion
