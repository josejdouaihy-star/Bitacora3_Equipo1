import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROJO_SIDOR = colors.HexColor("#C8102E")
ACERO_OSCURO = colors.HexColor("#1B2330")
GRIS_FONDO = colors.HexColor("#F5F6F8")
VERDE_OK = colors.HexColor("#15803D")
BORDE_SUAVE = colors.HexColor("#D1D5DB")


class GeneradorInformeSidor:
    def generar_csv(self, resultado_procesamiento):
        buffer_texto = io.StringIO()
        campos = ["posicion", "identificador", "criticidad", "banda", "origen", "marca_tiempo"]
        escritor = csv.DictWriter(buffer_texto, fieldnames=campos)
        escritor.writeheader()
        for fila in resultado_procesamiento.get("reporte_s2", []):
            escritor.writerow(
                {
                    "posicion": fila["posicion"],
                    "identificador": fila["identificador"],
                    "criticidad": fila["criticidad"],
                    "banda": fila["banda"],
                    "origen": fila["origen"],
                    "marca_tiempo": fila["marca_tiempo"],
                }
            )
        return buffer_texto.getvalue().encode("utf-8-sig")

    def generar_json(self, resultado_procesamiento, auditoria_reciente=None):
        paquete = {
            "generado_utc": datetime.now(timezone.utc).isoformat(),
            "procesamiento_y_comparativa": resultado_procesamiento,
            "ultima_auditoria_agente": auditoria_reciente,
        }
        return json.dumps(paquete, indent=2, ensure_ascii=False).encode("utf-8")

    def crear_tabla_estilizada(self, filas, anchos_pulgadas, estilo_celda):
        tabla = Table(filas, colWidths=[ancho * inch for ancho in anchos_pulgadas], repeatRows=1)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), ACERO_OSCURO),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_FONDO]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDE_SUAVE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return tabla

    def generar_pdf(
        self,
        resultado_procesamiento,
        auditoria_reciente=None,
        titulo_turno="Informe Comparativo y Ordenado de Turno SIDOR",
        ruta_logo=None,
    ):
        buffer_pdf = io.BytesIO()
        documento = SimpleDocTemplate(
            buffer_pdf,
            pagesize=letter,
            leftMargin=0.55 * inch,
            rightMargin=0.55 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.55 * inch,
            title=titulo_turno,
        )

        estilos_base = getSampleStyleSheet()
        estilo_titulo = ParagraphStyle(
            "TituloSidor",
            parent=estilos_base["Heading1"],
            fontSize=15,
            leading=18,
            textColor=ACERO_OSCURO,
            spaceAfter=2,
        )
        estilo_subtitulo = ParagraphStyle(
            "SubtituloSidor",
            parent=estilos_base["Heading2"],
            fontSize=11,
            leading=14,
            textColor=ROJO_SIDOR,
            spaceBefore=10,
            spaceAfter=4,
        )
        estilo_cuerpo = ParagraphStyle(
            "CuerpoSidor",
            parent=estilos_base["Normal"],
            fontSize=8.8,
            leading=12,
            textColor=ACERO_OSCURO,
        )
        estilo_celda = ParagraphStyle(
            "CeldaSidor",
            parent=estilos_base["Normal"],
            fontSize=8,
            leading=10,
            textColor=ACERO_OSCURO,
        )

        elementos = []
        ruta_logo_path = Path(ruta_logo) if ruta_logo else None
        bloque_titulo = [
            Paragraph("SIDERURGICA DEL ORINOCO ALFREDO MANEIRO (SIDOR)", estilo_subtitulo),
            Paragraph(titulo_turno, estilo_titulo),
            Paragraph(
                f"Generado UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} | "
                f"Total eventos: {resultado_procesamiento['total_eventos']} | "
                f"Top-K (S1): {resultado_procesamiento['cantidad_top']} | "
                f"Semilla: {resultado_procesamiento['semilla']}",
                estilo_cuerpo,
            ),
        ]

        if ruta_logo_path and ruta_logo_path.exists():
            imagen_logo = Image(str(ruta_logo_path), width=1.45 * inch, height=1.0 * inch)
            encabezado = Table([[imagen_logo, bloque_titulo]], colWidths=[1.6 * inch, 5.7 * inch])
            encabezado.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("LINEBELOW", (0, 0), (-1, -1), 2.0, ROJO_SIDOR),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            elementos.append(encabezado)
        else:
            elementos.extend(bloque_titulo)

        elementos.append(Spacer(1, 10))
        elementos.append(Paragraph("1. Certificacion Determinista y Resumen de Criticidad", estilo_subtitulo))
        cert = resultado_procesamiento["certificacion"]
        bandas = resultado_procesamiento["bandas"]
        acel = resultado_procesamiento["aceleracion_topk"]
        estado_cert = "APROBADO" if cert["todos_aprobados"] else "CON OBSERVACIONES"
        elementos.append(
            Paragraph(
                f"<b>Estado global:</b> {estado_cert} | "
                f"<b>Heapsort == Quicksort 3v:</b> {'SI (identicos)' if cert['coincidencia_heapsort_quicksort'] else 'NO'} | "
                f"<b>Diferencial sorted/heapq:</b> {'OK' if cert['diferencial_timsort_ok'] else 'ERROR'}<br/>"
                f"<b>Bandas de criticidad:</b> Criticos (&gt;=700)={bandas['criticos']} | "
                f"Advertencias (300-699)={bandas['advertencias']} | Informativos (&lt;300)={bandas['informativos']}<br/>"
                f"<b>Aceleracion Top-K (S1):</b> {acel['vs_heapsort']}x mas rapido que Heapsort | "
                f"{acel['vs_quicksort_3v']}x mas rapido que Quicksort 3 vias.",
                estilo_cuerpo,
            )
        )

        elementos.append(Paragraph("2. Comparativa de Algoritmos y Tiempos Medidos", estilo_subtitulo))
        filas_comparativa = [
            ["Algoritmo", "Complejidad", "Tiempo (ms)", "Salida", "Validador / Estado"],
        ]
        for item_alg in resultado_procesamiento["comparativa_algoritmos"]:
            estado_txt = "OK" if item_alg["valido"] else "FALLO"
            filas_comparativa.append(
                [
                    Paragraph(item_alg["etiqueta"], estilo_celda),
                    Paragraph(item_alg["complejidad"], estilo_celda),
                    f"{item_alg['tiempo_ms']:.4f}",
                    str(item_alg["elementos_salida"]),
                    Paragraph(f"{estado_txt} ({item_alg['validador']})", estilo_celda),
                ]
            )
        elementos.append(
            self.crear_tabla_estilizada(
                filas_comparativa,
                [2.1, 1.55, 0.85, 0.65, 2.15],
                estilo_celda,
            )
        )

        elementos.append(
            Paragraph(
                f"3. Tablero Gerencial S1 (Top-{resultado_procesamiento['cantidad_top']} Critico)",
                estilo_subtitulo,
            )
        )
        filas_s1 = [["Pos", "ID", "Criticidad", "Banda", "Origen", "Timestamp"]]
        for alerta_s1 in resultado_procesamiento["tablero_s1"]:
            filas_s1.append(
                [
                    str(alerta_s1["posicion"]),
                    str(alerta_s1["identificador"]),
                    str(alerta_s1["criticidad"]),
                    alerta_s1["banda"],
                    alerta_s1["origen"],
                    str(alerta_s1["marca_tiempo"]),
                ]
            )
        elementos.append(
            self.crear_tabla_estilizada(
                filas_s1,
                [0.55, 0.75, 0.95, 1.15, 1.9, 2.0],
                estilo_celda,
            )
        )

        muestra_s2 = resultado_procesamiento["reporte_s2"][:30]
        elementos.append(
            Paragraph(
                f"4. Reporte S2 Ordenado (mostrando {len(muestra_s2)} de {len(resultado_procesamiento['reporte_s2'])} alertas)",
                estilo_subtitulo,
            )
        )
        filas_s2 = [["Pos", "ID", "Criticidad", "Banda", "Origen", "Timestamp"]]
        for alerta_s2 in muestra_s2:
            filas_s2.append(
                [
                    str(alerta_s2["posicion"]),
                    str(alerta_s2["identificador"]),
                    str(alerta_s2["criticidad"]),
                    alerta_s2["banda"],
                    alerta_s2["origen"],
                    str(alerta_s2["marca_tiempo"]),
                ]
            )
        elementos.append(
            self.crear_tabla_estilizada(
                filas_s2,
                [0.55, 0.75, 0.95, 1.15, 1.9, 2.0],
                estilo_celda,
            )
        )

        if auditoria_reciente and auditoria_reciente.get("iteraciones"):
            elementos.append(Paragraph("5. Trazabilidad de Auditoria del Agente", estilo_subtitulo))
            filas_audit = [["Iteracion", "Modo / Modelo", "Casos", "VP", "FP", "FN", "VN"]]
            for bloque_it in auditoria_reciente["iteraciones"]:
                res = bloque_it["resumen"]
                filas_audit.append(
                    [
                        str(res["iteracion"]),
                        f"{res['modo_generador']} ({res['modelo_llm']})",
                        str(res["total_casos"]),
                        str(res["VP"]),
                        str(res["FP"]),
                        str(res["FN"]),
                        str(res["VN"]),
                    ]
                )
            elementos.append(
                self.crear_tabla_estilizada(
                    filas_audit,
                    [0.8, 2.9, 0.7, 0.7, 0.7, 0.7, 0.8],
                    estilo_celda,
                )
            )

        documento.build(elementos)
        return buffer_pdf.getvalue()
