import argparse
import sys

from agent.ejecutor import EjecutorAislado
from agent.evaluador import EvaluadorDeterminista
from agent.generador import GeneradorAuditoria
from agent.modelos import ResumenIteracion
from agent.registro import RegistroAuditoria
from mutants.banco_mutantes import CATALOGO_MUTANTES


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

    def ejecutar_ciclo(self, modo="auto", max_iteraciones=3):
        self.registro.reiniciar_bitacora_corrida()
        resumenes_iteraciones = []
        mutantes_no_detectados = []
        motivo_parada = "max_iteraciones_alcanzado"
        casos_acumulados = []

        for numero_iteracion in range(1, max_iteraciones + 1):
            propuesta = self.generador.generar_propuesta(
                numero_iteracion,
                modo,
                mutantes_no_detectados,
                self.registro,
            )
            modo_efectivo = propuesta["modo_efectivo"]
            modelo_usado = propuesta["modelo_usado"]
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

        salida_consolidada = {
            "semilla": self.semilla,
            "criterio_parada": motivo_parada,
            "iteraciones_ejecutadas": len(resumenes_iteraciones),
            "iteraciones": resumenes_iteraciones,
        }
        self.registro.guardar_matriz_deteccion(salida_consolidada)
        return salida_consolidada


def imprimir_bloque_objetivos(filas_matriz):
    filas_correctas = [fila for fila in filas_matriz if not fila["es_mutante"]]
    filas_mutantes = [fila for fila in filas_matriz if fila["es_mutante"]]

    print("  [1] Algoritmos correctos (nucleo auditado):")
    for fila in filas_correctas:
        estado = "OK (VN)" if fila["clasificacion"] == "VN" else "FALLO (FP)"
        aprobados = fila["casos_evaluados"] - fila["casos_fallidos"]
        print(
            f"      - {fila['objetivo']:<10} -> {estado} | "
            f"{aprobados}/{fila['casos_evaluados']} casos aprobados"
        )

    print("  [2] Banco de mutantes (errores sembrados):")
    for fila in filas_mutantes:
        if fila["clasificacion"] == "VP":
            fallo = fila["primer_fallo"]
            print(
                f"      - {fila['objetivo']} -> [DETECTADO - VP] "
                f"en caso '{fallo['caso_id']}' ({fallo['familia']}) "
                f"por {fallo['validador']}: {fallo['motivo']}"
            )
            continue
        print(
            f"      - {fila['objetivo']} -> [ESCAPO - FN] "
            f"sobrevivio {fila['casos_evaluados']} casos iniciales"
        )


def imprimir_bloque_hipotesis(lista_hipotesis):
    print("  [3] Hipotesis del Generador / LLM evaluadas:")
    for hipotesis in lista_hipotesis:
        veredicto = hipotesis["veredicto"]
        print(
            f"      - [{veredicto}] {hipotesis['identificador']} "
            f"({hipotesis['algoritmo']}.{hipotesis['propiedad']}): "
            f"LLM afirmo={hipotesis['valor_esperado']} | "
            f"Evaluador={hipotesis['valor_observado']}"
        )
        print(f"        Justificacion LLM : {hipotesis['justificacion']}")
        print(f"        Dictamen Evaluador: {hipotesis['motivo']}")
        evidencia = hipotesis.get("evidencia", {})
        if veredicto == "RECHAZADA" and "entrada_pares" in evidencia:
            print(f"        Contraejemplo entrada: {evidencia['entrada_pares']}")
            print(f"        Contraejemplo salida : {evidencia['salida_pares']}")
            print(
                f"        Indices desordenados : clave 2 -> {evidencia.get('indices_clave_2')}"
            )


def imprimir_resumen_consola(salida_consolidada):
    print("=" * 84)
    print("AGENTE DE AUDITORIA ALGORITMICA - EQUIPO 1 (SIDOR)")
    print("=" * 84)
    for entrada_iteracion in salida_consolidada["iteraciones"]:
        resumen = entrada_iteracion["resumen"]
        print(
            f"\n>>> ITERACION {resumen['iteracion']} | "
            f"Generador: {resumen['modo_generador']} ({resumen['modelo_llm']}) | "
            f"Casos acumulados: {resumen['total_casos']}"
        )
        print("-" * 84)
        imprimir_bloque_objetivos(entrada_iteracion["matriz"])
        imprimir_bloque_hipotesis(entrada_iteracion["hipotesis"])
        print(
            f"  [4] Matriz iteracion {resumen['iteracion']} -> "
            f"VP={resumen['VP']}, FP={resumen['FP']}, "
            f"FN={resumen['FN']}, VN={resumen['VN']} | "
            f"Hipotesis: Aceptadas={resumen['afirmaciones_aceptadas']}, "
            f"Rechazadas={resumen['afirmaciones_rechazadas']}, "
            f"SinEvidencia={resumen['afirmaciones_sin_evidencia']}"
        )
        if resumen["mutantes_no_detectados"]:
            print(
                "  Accion: CORREGIR -> realimentando FN a la siguiente iteracion: "
                f"{resumen['mutantes_no_detectados']}"
            )
    print("\n" + "=" * 84)
    print(f"PARADA: {salida_consolidada['criterio_parada']}")
    print("Evidencias guardadas en:")
    print("  - logs/auditoria.jsonl")
    print("  - logs/matriz_deteccion.json")
    print("  - logs/registro_ia.md")
    print("=" * 84)


def main():
    parser = argparse.ArgumentParser(description="Agente de Auditoria Algoritmica Equipo 1")
    parser.add_argument(
        "--modo",
        choices=["auto", "ollama", "replay", "programatico"],
        default="auto",
    )
    parser.add_argument("--max-iteraciones", type=int, default=3)
    parser.add_argument("--semilla", type=int, default=2026)
    argumentos = parser.parse_args()

    orquestador = OrquestadorAuditoria(semilla=argumentos.semilla)
    resultado = orquestador.ejecutar_ciclo(
        modo=argumentos.modo,
        max_iteraciones=argumentos.max_iteraciones,
    )
    imprimir_resumen_consola(resultado)
    ultimo_resumen = resultado["iteraciones"][-1]["resumen"]
    if ultimo_resumen["FN"] > 0 or ultimo_resumen["FP"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
