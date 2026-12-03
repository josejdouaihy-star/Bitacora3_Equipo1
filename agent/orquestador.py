import argparse
import csv
import ctypes
import json
import shutil
import sys
import tempfile
import textwrap

from agent.ejecutor import EjecutorAislado
from agent.evaluador import EvaluadorDeterminista
from agent.generador import GeneradorAuditoria
from agent.modelos import ResumenIteracion
from agent.registro import RegistroAuditoria
from mutants.banco_mutantes import CATALOGO_MUTANTES

ANCHO_CONSOLA = 78
CODIGO_CIAN = "\033[96m"
CODIGO_VERDE = "\033[92m"
CODIGO_AMARILLO = "\033[93m"
CODIGO_ROJO = "\033[91m"
CODIGO_TENUE = "\033[90m"
CODIGO_NEGRITA = "\033[1m"
CODIGO_RESET = "\033[0m"


def habilitar_color_ansi(sin_color):
    if sin_color or not sys.stdout.isatty():
        return False
    if sys.platform != "win32":
        return True
    try:
        kernel32 = ctypes.windll.kernel32
        manejador_stdout = kernel32.GetStdHandle(-11)
        modo_actual = ctypes.c_uint32()
        if kernel32.GetConsoleMode(manejador_stdout, ctypes.byref(modo_actual)) == 0:
            return False
        return kernel32.SetConsoleMode(manejador_stdout, modo_actual.value | 0x0004) != 0
    except Exception:
        return False


def colorear(texto, codigo_ansi, usar_color):
    if not usar_color:
        return texto
    return f"{codigo_ansi}{texto}{CODIGO_RESET}"


def imprimir_linea_envuelta(prefijo, texto, ancho_maximo=ANCHO_CONSOLA, usar_color=False, codigo_ansi=""):
    ancho_disponible = max(24, ancho_maximo - len(prefijo))
    segmentos = textwrap.wrap(str(texto), width=ancho_disponible) or [""]
    sangria = " " * len(prefijo)
    for indice_seg, segmento in enumerate(segmentos):
        etiqueta_actual = prefijo if indice_seg == 0 else sangria
        contenido = colorear(segmento, codigo_ansi, usar_color) if codigo_ansi else segmento
        print(f"{etiqueta_actual}{contenido}")


class OrquestadorAuditoria:
    def __init__(self, semilla=2026, url_ollama="http://127.0.0.1:11434", modelo_ollama="qwen2.5-coder:3b"):
        self.semilla = semilla
        self.generador = GeneradorAuditoria(
            url_ollama=url_ollama,
            modelo_ollama=modelo_ollama,
            semilla=semilla,
        )
        self.ejecutor = EjecutorAislado()
        self.evaluador = EvaluadorDeterminista()
        self.registro = RegistroAuditoria()

    def mapear_objetivos_por_operacion(self, operacion):
        objetivos_por_operacion = {
            "heapsort": ["heapsort"],
            "quicksort": ["quicksort"],
            "top_k": ["top_k"],
        }
        lista_objetivos = list(objetivos_por_operacion.get(operacion, []))
        for mutante in CATALOGO_MUTANTES:
            if mutante.operacion == operacion:
                lista_objetivos.append(mutante.identificador)
        return lista_objetivos

    def ejecutar_ciclo(
        self,
        modo="auto",
        max_iteraciones=3,
        fallback_auto="replay",
        persistir_archivos=True,
    ):
        if persistir_archivos:
            return self.ejecutar_ciclo_sobre_registro(
                modo=modo,
                max_iteraciones=max_iteraciones,
                fallback_auto=fallback_auto,
            )

        registro_original = self.registro
        with tempfile.TemporaryDirectory(prefix="sidor_auditoria_") as carpeta_temp:
            registro_temporal = RegistroAuditoria(directorio_logs=carpeta_temp)
            if registro_original.ruta_respuestas_ollama.exists():
                shutil.copy2(
                    registro_original.ruta_respuestas_ollama,
                    registro_temporal.ruta_respuestas_ollama,
                )
            self.registro = registro_temporal
            try:
                return self.ejecutar_ciclo_sobre_registro(
                    modo=modo,
                    max_iteraciones=max_iteraciones,
                    fallback_auto=fallback_auto,
                )
            finally:
                self.registro = registro_original

    def ejecutar_ciclo_sobre_registro(self, modo="auto", max_iteraciones=3, fallback_auto="replay"):
        self.registro.reiniciar_bitacora_corrida()
        resumenes_iteraciones = []
        mutantes_no_detectados = []
        motivo_parada = "max_iteraciones_alcanzado"
        casos_acumulados = []
        salidas_sidor = {}
        fallback_activado_alguna_vez = False

        for numero_iteracion in range(1, max_iteraciones + 1):
            propuesta = self.generador.generar_propuesta(
                numero_iteracion,
                modo,
                mutantes_no_detectados,
                self.registro,
                fallback_auto=fallback_auto,
            )
            modo_efectivo = propuesta["modo_efectivo"]
            modelo_usado = propuesta["modelo_usado"]
            if propuesta.get("fallback_activado"):
                fallback_activado_alguna_vez = True
            casos_nuevos = propuesta["casos"]
            casos_acumulados = casos_acumulados + casos_nuevos

            resultados_por_objetivo = {}
            for nombre_objetivo in ["heapsort", "quicksort", "top_k"] + [
                mutante.identificador for mutante in CATALOGO_MUTANTES
            ]:
                resultados_por_objetivo[nombre_objetivo] = []

            for caso_actual in casos_acumulados:
                objetivos_aplicables = self.mapear_objetivos_por_operacion(caso_actual.operacion)
                for objetivo_actual in objetivos_aplicables:
                    ejecucion = self.ejecutor.ejecutar_caso(objetivo_actual, caso_actual)
                    evaluacion = self.evaluador.evaluar_resultado_caso(caso_actual, ejecucion)
                    evaluacion_registrada = {
                        "caso_id": caso_actual.identificador,
                        "familia": caso_actual.familia,
                        "paso": evaluacion["paso"],
                        "motivo": evaluacion["motivo"],
                        "validador": evaluacion["validador"],
                    }
                    resultados_por_objetivo[objetivo_actual].append(evaluacion_registrada)
                    if (
                        caso_actual.usar_eventos_sidor
                        and objetivo_actual in ("top_k", "heapsort", "quicksort")
                        and evaluacion["paso"]
                    ):
                        salidas_sidor[objetivo_actual] = {
                            "salida": ejecucion.salida,
                            "tiempo_ms": ejecucion.tiempo_ms,
                            "validador": evaluacion["validador"],
                            "certificado": evaluacion.get("certificado", {}),
                        }
                    self.registro.registrar_evento(
                        iteracion=numero_iteracion,
                        semilla=self.semilla,
                        modo_generador=modo_efectivo,
                        modelo_llm=modelo_usado,
                        tipo_evento="ejecucion_caso",
                        objetivo=objetivo_actual,
                        veredicto="ACEPTADO" if evaluacion["paso"] else "RECHAZADO",
                        clasificacion=caso_actual.familia,
                        evidencia=evaluacion_registrada,
                    )

            matriz = self.evaluador.construir_matriz_objetivos(resultados_por_objetivo)
            for fila_matriz in matriz["detalle"]:
                self.registro.registrar_evento(
                    iteracion=numero_iteracion,
                    semilla=self.semilla,
                    modo_generador=modo_efectivo,
                    modelo_llm=modelo_usado,
                    tipo_evento="clasificacion_objetivo",
                    objetivo=fila_matriz["objetivo"],
                    veredicto=fila_matriz["clasificacion"],
                    clasificacion="mutante" if fila_matriz["es_mutante"] else "correcto",
                    evidencia=fila_matriz,
                )

            aceptadas = 0
            rechazadas = 0
            sin_evidencia = 0
            evaluaciones_hipotesis = []
            for hipotesis in propuesta["hipotesis"]:
                resultado_hipotesis = self.evaluador.evaluar_hipotesis(hipotesis)
                veredicto = resultado_hipotesis["veredicto"]
                if veredicto == "ACEPTADA":
                    aceptadas += 1
                elif veredicto == "RECHAZADA":
                    rechazadas += 1
                else:
                    sin_evidencia += 1

                detalle_hipotesis = {
                    "identificador": hipotesis.identificador,
                    "propiedad": hipotesis.propiedad,
                    "algoritmo": hipotesis.algoritmo_objetivo,
                    "valor_esperado": hipotesis.valor_esperado,
                    "justificacion": hipotesis.justificacion,
                    "veredicto": veredicto,
                    "valor_observado": resultado_hipotesis["valor_observado"],
                    "motivo": resultado_hipotesis["motivo"],
                    "evidencia": resultado_hipotesis["evidencia"],
                }
                evaluaciones_hipotesis.append(detalle_hipotesis)
                self.registro.registrar_evento(
                    iteracion=numero_iteracion,
                    semilla=self.semilla,
                    modo_generador=modo_efectivo,
                    modelo_llm=modelo_usado,
                    tipo_evento="evaluacion_hipotesis",
                    objetivo=f"{hipotesis.algoritmo_objetivo}.{hipotesis.propiedad}",
                    veredicto=veredicto,
                    clasificacion=hipotesis.origen,
                    evidencia=detalle_hipotesis,
                )

            conteo = matriz["conteo"]
            mutantes_no_detectados = matriz["mutantes_no_detectados"]
            resumen = ResumenIteracion(
                iteracion=numero_iteracion,
                modo_generador=modo_efectivo,
                modelo_llm=modelo_usado,
                total_casos=len(casos_acumulados),
                verdaderos_positivos=conteo["VP"],
                falsos_positivos=conteo["FP"],
                falsos_negativos=conteo["FN"],
                verdaderos_negativos=conteo["VN"],
                afirmaciones_aceptadas=aceptadas,
                afirmaciones_rechazadas=rechazadas,
                afirmaciones_sin_evidencia=sin_evidencia,
                mutantes_no_detectados=mutantes_no_detectados,
            )
            resumenes_iteraciones.append(
                {
                    "resumen": {
                        "iteracion": resumen.iteracion,
                        "modo_generador": resumen.modo_generador,
                        "modelo_llm": resumen.modelo_llm,
                        "total_casos": resumen.total_casos,
                        "VP": resumen.verdaderos_positivos,
                        "FP": resumen.falsos_positivos,
                        "FN": resumen.falsos_negativos,
                        "VN": resumen.verdaderos_negativos,
                        "afirmaciones_aceptadas": resumen.afirmaciones_aceptadas,
                        "afirmaciones_rechazadas": resumen.afirmaciones_rechazadas,
                        "afirmaciones_sin_evidencia": resumen.afirmaciones_sin_evidencia,
                        "mutantes_no_detectados": resumen.mutantes_no_detectados,
                    },
                    "matriz": matriz["detalle"],
                    "hipotesis": evaluaciones_hipotesis,
                }
            )

            if numero_iteracion >= 2 and conteo["FN"] == 0 and conteo["FP"] == 0:
                motivo_parada = (
                    "Criterio de parada satisfecho: iteraciones >= 2, FN == 0 y FP == 0"
                )
                break

        resumen_sidor = self.construir_y_exportar_sidor(salidas_sidor)
        lineas_jsonl = []
        if self.registro.ruta_jsonl.exists():
            lineas_crudas = self.registro.ruta_jsonl.read_text(encoding="utf-8").splitlines()
            for linea_texto in lineas_crudas[-40:]:
                if linea_texto.strip():
                    lineas_jsonl.append(json.loads(linea_texto))

        salida_consolidada = {
            "semilla": self.semilla,
            "criterio_parada": motivo_parada,
            "fallback_activado": fallback_activado_alguna_vez,
            "iteraciones_ejecutadas": len(resumenes_iteraciones),
            "iteraciones": resumenes_iteraciones,
            "salidas_sidor": resumen_sidor,
            "ultimos_eventos_jsonl": lineas_jsonl,
        }
        self.registro.guardar_matriz_deteccion(salida_consolidada)
        return salida_consolidada

    def construir_y_exportar_sidor(self, salidas_sidor):
        if not all(clave in salidas_sidor for clave in ("top_k", "heapsort", "quicksort")):
            return {}

        lista_top_10 = salidas_sidor["top_k"]["salida"]
        lista_s2_heap = salidas_sidor["heapsort"]["salida"]
        lista_s2_qs = salidas_sidor["quicksort"]["salida"]

        criticos = sum(1 for evento in lista_s2_heap if evento["criticidad"] >= 700)
        advertencias = sum(1 for evento in lista_s2_heap if 300 <= evento["criticidad"] < 700)
        informativos = sum(1 for evento in lista_s2_heap if evento["criticidad"] < 300)

        ruta_csv = self.registro.directorio_logs / "reporte_turno_sidor.csv"
        with ruta_csv.open("w", newline="", encoding="utf-8") as archivo_csv:
            escritor = csv.DictWriter(
                archivo_csv,
                fieldnames=["posicion", "identificador", "criticidad", "origen", "marca_tiempo"],
            )
            escritor.writeheader()
            for posicion, evento in enumerate(lista_s2_heap, start=1):
                escritor.writerow(
                    {
                        "posicion": posicion,
                        "identificador": evento["identificador"],
                        "criticidad": evento["criticidad"],
                        "origen": evento["origen"],
                        "marca_tiempo": evento["marca_tiempo"],
                    }
                )

        return {
            "total_eventos": len(lista_s2_heap),
            "top_10": lista_top_10,
            "coincidencia_heapsort_quicksort": lista_s2_heap == lista_s2_qs,
            "evento_mas_critico": lista_s2_heap[0] if lista_s2_heap else None,
            "evento_menos_critico": lista_s2_heap[-1] if lista_s2_heap else None,
            "bandas": {
                "criticos": criticos,
                "advertencias": advertencias,
                "informativos": informativos,
            },
            "tiempo_s1_ms": salidas_sidor["top_k"]["tiempo_ms"],
            "tiempo_s2_heapsort_ms": salidas_sidor["heapsort"]["tiempo_ms"],
            "tiempo_s2_quicksort_ms": salidas_sidor["quicksort"]["tiempo_ms"],
            "ruta_csv_turno": "logs/reporte_turno_sidor.csv",
        }


def imprimir_bloque_objetivos(filas_matriz, usar_color):
    filas_correctas = [fila for fila in filas_matriz if not fila["es_mutante"]]
    filas_mutantes = [fila for fila in filas_matriz if fila["es_mutante"]]

    print(colorear("  1. ALGORITMOS CORRECTOS", CODIGO_NEGRITA, usar_color))
    print(f"     {'Algoritmo':<12} | {'Estado':<11} | Casos")
    print(f"     {'-' * 12}-+-{'-' * 11}-+-{'-' * 18}")
    for fila in filas_correctas:
        es_vn = fila["clasificacion"] == "VN"
        estado_texto = "OK (VN)" if es_vn else "FALLO (FP)"
        estado_pintado = colorear(
            f"{estado_texto:<11}",
            CODIGO_VERDE if es_vn else CODIGO_ROJO,
            usar_color,
        )
        aprobados = fila["casos_evaluados"] - fila["casos_fallidos"]
        print(
            f"     {fila['objetivo']:<12} | {estado_pintado} | "
            f"{aprobados}/{fila['casos_evaluados']} aprobados"
        )

    print("")
    print(colorear("  2. BANCO DE MUTANTES", CODIGO_NEGRITA, usar_color))
    for fila in filas_mutantes:
        if fila["clasificacion"] == "VP":
            fallo = fila["primer_fallo"]
            etiqueta_vp = colorear("[DETECTADO - VP]", CODIGO_VERDE, usar_color)
            print(f"     {etiqueta_vp} {fila['objetivo']}")
            imprimir_linea_envuelta(
                "       Caso     : ",
                f"{fallo['caso_id']} ({fallo['familia']})",
            )
            imprimir_linea_envuelta("       Validador: ", fallo["validador"])
            imprimir_linea_envuelta("       Motivo   : ", fallo["motivo"])
            continue

        etiqueta_fn = colorear("[ESCAPO    - FN]", CODIGO_AMARILLO, usar_color)
        cantidad_casos = fila["casos_evaluados"]
        etiqueta_unidad = "caso inicial" if cantidad_casos == 1 else "casos iniciales"
        print(f"     {etiqueta_fn} {fila['objetivo']}")
        print(
            colorear(
                f"       Sobrevivio {cantidad_casos} {etiqueta_unidad} sin fallo",
                CODIGO_AMARILLO,
                usar_color,
            )
        )


def imprimir_bloque_hipotesis(lista_hipotesis, usar_color):
    print("")
    print(colorear("  3. HIPOTESIS DEL GENERADOR / LLM", CODIGO_NEGRITA, usar_color))
    estilos_veredicto = {
        "ACEPTADA": ("[ACEPTADA     ]", CODIGO_VERDE),
        "RECHAZADA": ("[RECHAZADA    ]", f"{CODIGO_ROJO}{CODIGO_NEGRITA}"),
        "SIN_EVIDENCIA": ("[SIN_EVIDENCIA]", CODIGO_AMARILLO),
    }

    for hipotesis in lista_hipotesis:
        veredicto = hipotesis["veredicto"]
        etiqueta_base, color_etiqueta = estilos_veredicto.get(
            veredicto,
            (f"[{veredicto:<13}]", CODIGO_TENUE),
        )
        etiqueta_pintada = colorear(etiqueta_base, color_etiqueta, usar_color)
        encabezado_izq = f"     {etiqueta_pintada} {hipotesis['identificador']} | {hipotesis['algoritmo']}.{hipotesis['propiedad']}"
        if veredicto == "ACEPTADA":
            resumen_corto = f"(LLM={hipotesis['valor_esperado']}, Real={hipotesis['valor_observado']})"
            longitud_sin_ansi = 21 + len(hipotesis["identificador"]) + 3 + len(hipotesis["algoritmo"]) + 1 + len(hipotesis["propiedad"]) + 1 + len(resumen_corto)
            if longitud_sin_ansi <= ANCHO_CONSOLA:
                print(f"{encabezado_izq} {colorear(resumen_corto, CODIGO_TENUE, usar_color)}")
            else:
                print(encabezado_izq)
                print(f"       {colorear(resumen_corto, CODIGO_TENUE, usar_color)}")
            continue

        print(encabezado_izq)
        imprimir_linea_envuelta(
            "       LLM dijo : ",
            f"{hipotesis['valor_esperado']} -> {hipotesis['justificacion']}",
        )
        imprimir_linea_envuelta("       Evaluador: ", hipotesis["motivo"])
        evidencia = hipotesis.get("evidencia", {})
        if veredicto == "RECHAZADA" and "entrada_pares" in evidencia:
            imprimir_linea_envuelta(
                "       Entrada  : ",
                evidencia["entrada_pares"],
                usar_color=usar_color,
                codigo_ansi=CODIGO_ROJO,
            )
            imprimir_linea_envuelta(
                "       Salida   : ",
                evidencia["salida_pares"],
                usar_color=usar_color,
                codigo_ansi=CODIGO_ROJO,
            )
            imprimir_linea_envuelta(
                "       Desorden : ",
                f"clave 2 -> {evidencia.get('indices_clave_2')} (esperado [0, 2, 5])",
                usar_color=usar_color,
                codigo_ansi=CODIGO_ROJO,
            )


def imprimir_bloque_sidor(resumen_sidor, usar_color):
    if not resumen_sidor:
        return

    print("")
    sello_s1 = colorear("[CERTIFICADO O(n): OK]", CODIGO_VERDE, usar_color)
    print(f"{colorear('  S1. TABLERO DEL OPERADOR SIDOR (Top-10 Critico)', f'{CODIGO_CIAN}{CODIGO_NEGRITA}', usar_color)}  {sello_s1}")
    print(f"      {'Pos':>3} | {'ID':>5} | {'Crit':>4} | {'Origen':<14} | {'Timestamp':>10}")
    print(f"      {'-' * 3}-+-{'-' * 5}-+-{'-' * 4}-+-{'-' * 14}-+-{'-' * 10}")
    for posicion, evento in enumerate(resumen_sidor.get("top_10", []), start=1):
        print(
            f"      {posicion:>3} | {evento['identificador']:>5} | "
            f"{evento['criticidad']:>4} | {evento['origen']:<14} | "
            f"{evento['marca_tiempo']:>10}"
        )

    print("")
    sello_s2 = colorear("[ORDEN Y MULTICONJUNTO: OK]", CODIGO_VERDE, usar_color)
    total_eventos = resumen_sidor["total_eventos"]
    print(f"{colorear(f'  S2. REPORTE DE CIERRE DE TURNO ({total_eventos} alertas)', f'{CODIGO_CIAN}{CODIGO_NEGRITA}', usar_color)}  {sello_s2}")
    coincide = "SI (identicos)" if resumen_sidor["coincidencia_heapsort_quicksort"] else "NO"
    bandas = resumen_sidor["bandas"]
    mayor = resumen_sidor["evento_mas_critico"]
    menor = resumen_sidor["evento_menos_critico"]
    print(f"      Heapsort == Quicksort 3v : {coincide}")
    print(
        f"      Bandas de criticidad     : Criticos={bandas['criticos']} | "
        f"Adv={bandas['advertencias']} | Info={bandas['informativos']}"
    )
    if mayor and menor:
        print(
            f"      Primera alerta (max)     : ID {mayor['identificador']} | "
            f"c={mayor['criticidad']} | {mayor['origen']}"
        )
        print(
            f"      Ultima alerta  (min)     : ID {menor['identificador']} | "
            f"c={menor['criticidad']} | {menor['origen']}"
        )
    print(f"      Exportado completo       : {resumen_sidor['ruta_csv_turno']}")


def imprimir_resumen_consola(salida_consolidada, usar_color=False):
    borde_doble = "=" * ANCHO_CONSOLA
    borde_simple = "-" * ANCHO_CONSOLA
    print(colorear(borde_doble, CODIGO_CIAN, usar_color))
    print(
        colorear(
            f"  AGENTE DE AUDITORIA ALGORITMICA - EQUIPO 1 (SIDOR) | Semilla {salida_consolidada['semilla']}",
            f"{CODIGO_CIAN}{CODIGO_NEGRITA}",
            usar_color,
        )
    )
    print(colorear(borde_doble, CODIGO_CIAN, usar_color))

    for entrada_iteracion in salida_consolidada["iteraciones"]:
        resumen = entrada_iteracion["resumen"]
        titulo_iteracion = (
            f"  ITERACION {resumen['iteracion']} | "
            f"Modo: {resumen['modo_generador']} ({resumen['modelo_llm']}) | "
            f"Casos: {resumen['total_casos']}"
        )
        print("")
        print(colorear(titulo_iteracion, f"{CODIGO_CIAN}{CODIGO_NEGRITA}", usar_color))
        print(colorear(f"  {borde_simple[2:]}", CODIGO_TENUE, usar_color))

        imprimir_bloque_objetivos(entrada_iteracion["matriz"], usar_color)
        imprimir_bloque_hipotesis(entrada_iteracion["hipotesis"], usar_color)

        print("")
        print(colorear(f"  4. RESUMEN ITERACION {resumen['iteracion']}", CODIGO_NEGRITA, usar_color))
        print(
            f"     Matriz    : VP={resumen['VP']}  FP={resumen['FP']}  "
            f"FN={resumen['FN']}  VN={resumen['VN']}"
        )
        print(
            f"     Hipotesis : Aceptadas={resumen['afirmaciones_aceptadas']}  "
            f"Rechazadas={resumen['afirmaciones_rechazadas']}  "
            f"SinEvidencia={resumen['afirmaciones_sin_evidencia']}"
        )
        if resumen["mutantes_no_detectados"]:
            print(
                colorear(
                    "     Accion    : CORREGIR -> realimentando FN a la siguiente iteracion:",
                    CODIGO_AMARILLO,
                    usar_color,
                )
            )
            for mutante_pendiente in resumen["mutantes_no_detectados"]:
                print(colorear(f"       - {mutante_pendiente}", CODIGO_AMARILLO, usar_color))

    imprimir_bloque_sidor(salida_consolidada.get("salidas_sidor", {}), usar_color)

    print("")
    print(colorear(borde_doble, CODIGO_VERDE, usar_color))
    imprimir_linea_envuelta(
        "  PARADA: ",
        salida_consolidada["criterio_parada"],
        usar_color=usar_color,
        codigo_ansi=f"{CODIGO_VERDE}{CODIGO_NEGRITA}",
    )
    print("  Evidencias:")
    print("    - logs/auditoria.jsonl")
    print("    - logs/matriz_deteccion.json")
    print("    - logs/registro_ia.md")
    print("    - logs/reporte_turno_sidor.csv")
    print(colorear(borde_doble, CODIGO_VERDE, usar_color))


def main():
    parser = argparse.ArgumentParser(description="Agente de Auditoria Algoritmica Equipo 1")
    parser.add_argument(
        "--modo",
        choices=["auto", "ollama", "replay", "programatico"],
        default="auto",
    )
    parser.add_argument("--max-iteraciones", type=int, default=3)
    parser.add_argument("--semilla", type=int, default=2026)
    parser.add_argument("--sin-color", action="store_true")
    argumentos = parser.parse_args()

    usar_color = habilitar_color_ansi(argumentos.sin_color)
    orquestador = OrquestadorAuditoria(semilla=argumentos.semilla)
    resultado = orquestador.ejecutar_ciclo(
        modo=argumentos.modo,
        max_iteraciones=argumentos.max_iteraciones,
    )
    imprimir_resumen_consola(resultado, usar_color=usar_color)
    ultimo_resumen = resultado["iteraciones"][-1]["resumen"]
    if ultimo_resumen["FN"] > 0 or ultimo_resumen["FP"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
