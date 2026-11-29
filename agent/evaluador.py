import heapq

from algorithms.eventos_sidor import (
    EventoSidor,
    clave_prioridad_evento,
    generar_lote_eventos_sidor,
)
from algorithms.heapsort import heapsort, obtener_valor_clave, top_k
from algorithms.quicksort import particionar_3v, quicksort
from mutants.banco_mutantes import CATALOGO_MUTANTES
from validators.validador_heap_topk import ValidadorHeapYTopK
from validators.validador_orden_multiconjunto import ValidadorOrdenYMulticonjunto
from validators.validador_particion_ternaria import ValidadorParticionTernaria


def reconstruir_salida_sidor(salida_serializada):
    eventos_reconstruidos = []
    for elemento in salida_serializada:
        if isinstance(elemento, dict) and "criticidad" in elemento:
            eventos_reconstruidos.append(
                EventoSidor(
                    identificador=int(elemento["identificador"]),
                    marca_tiempo=int(elemento["marca_tiempo"]),
                    origen=str(elemento["origen"]),
                    criticidad=int(elemento["criticidad"]),
                )
            )
        else:
            eventos_reconstruidos.append(elemento)
    return eventos_reconstruidos


class EvaluadorDeterminista:
    def __init__(self):
        self.validador_orden = ValidadorOrdenYMulticonjunto()
        self.validador_heap = ValidadorHeapYTopK()
        self.validador_particion = ValidadorParticionTernaria()

    def evaluar_resultado_caso(self, caso_entrada, resultado_ejecucion):
        if not resultado_ejecucion.exito_ejecucion:
            return {
                "paso": False,
                "motivo": f"Fallo de ejecucion ({resultado_ejecucion.tipo_error}): {resultado_ejecucion.error}",
                "validador": "EjecutorAislado",
                "diferencial_ok": False,
            }

        if caso_entrada.usar_eventos_sidor:
            datos_entrada = generar_lote_eventos_sidor(
                caso_entrada.cantidad_eventos,
                semilla=caso_entrada.semilla,
            )
            funcion_clave = clave_prioridad_evento
            datos_salida = reconstruir_salida_sidor(resultado_ejecucion.salida)
        else:
            datos_entrada = list(caso_entrada.datos)
            funcion_clave = None
            datos_salida = list(resultado_ejecucion.salida)

        if caso_entrada.operacion in ("heapsort", "quicksort", "quicksort_lomuto"):
            validacion = self.validador_orden.validar(
                datos_entrada,
                datos_salida,
                clave=funcion_clave,
                descendente=caso_entrada.descendente,
            )
            referencia = sorted(
                datos_entrada,
                key=funcion_clave,
                reverse=caso_entrada.descendente,
            )
            diferencial_ok = datos_salida == referencia
            if not validacion.es_valido:
                return {
                    "paso": False,
                    "motivo": validacion.motivo,
                    "validador": validacion.validador,
                    "diferencial_ok": diferencial_ok,
                    "detalles": validacion.detalles,
                }
            if not diferencial_ok:
                return {
                    "paso": False,
                    "motivo": "Divergencia respecto a referencia diferencial sorted()",
                    "validador": "PruebaDiferencialSorted",
                    "diferencial_ok": False,
                }
            return {
                "paso": True,
                "motivo": validacion.motivo,
                "validador": validacion.validador,
                "diferencial_ok": True,
                "certificado": validacion.certificado,
            }

        if caso_entrada.operacion == "top_k":
            validacion = self.validador_heap.validar_top_k(
                datos_entrada,
                datos_salida,
                caso_entrada.cantidad_top,
                clave=funcion_clave,
            )
            referencia = heapq.nlargest(
                caso_entrada.cantidad_top,
                datos_entrada,
                key=funcion_clave,
            )
            diferencial_ok = datos_salida == referencia
            if not validacion.es_valido:
                return {
                    "paso": False,
                    "motivo": validacion.motivo,
                    "validador": validacion.validador,
                    "diferencial_ok": diferencial_ok,
                    "detalles": validacion.detalles,
                }
            if not diferencial_ok:
                return {
                    "paso": False,
                    "motivo": "Divergencia respecto a referencia diferencial heapq.nlargest()",
                    "validador": "PruebaDiferencialHeapq",
                    "diferencial_ok": False,
                }
            return {
                "paso": True,
                "motivo": validacion.motivo,
                "validador": validacion.validador,
                "diferencial_ok": True,
                "certificado": validacion.certificado,
            }

        if caso_entrada.operacion == "particionar_3v":
            paquete = resultado_ejecucion.salida[0] if resultado_ejecucion.salida else {}
            arreglo_particionado = reconstruir_salida_sidor(paquete.get("arreglo", []))
            frontera_menor = int(paquete.get("frontera_menor", 0))
            frontera_mayor = int(paquete.get("frontera_mayor", -1))
            if len(datos_entrada) == 0:
                validacion = self.validador_particion.validar(
                    datos_entrada,
                    arreglo_particionado,
                    0,
                    -1,
                    0,
                    -1,
                    0,
                    clave=funcion_clave,
                    descendente=caso_entrada.descendente,
                )
            else:
                clave_pivote = obtener_valor_clave(
                    arreglo_particionado[frontera_menor],
                    funcion_clave,
                )
                validacion = self.validador_particion.validar(
                    datos_entrada,
                    arreglo_particionado,
                    0,
                    len(datos_entrada) - 1,
                    frontera_menor,
                    frontera_mayor,
                    clave_pivote,
                    clave=funcion_clave,
                    descendente=caso_entrada.descendente,
                )
            return {
                "paso": validacion.es_valido,
                "motivo": validacion.motivo,
                "validador": validacion.validador,
                "diferencial_ok": validacion.es_valido,
                "detalles": validacion.detalles,
                "certificado": validacion.certificado,
            }

        return {
            "paso": False,
            "motivo": f"Operacion desconocida para evaluacion: {caso_entrada.operacion}",
            "validador": "EvaluadorDeterminista",
            "diferencial_ok": False,
        }

    def evaluar_hipotesis(self, hipotesis):
        propiedad = hipotesis.propiedad.strip().lower()
        algoritmo = hipotesis.algoritmo_objetivo.strip().lower()

        if propiedad == "orden_y_multiconjunto":
            casos_control = [
                [],
                [42],
                [5, 1, 9, 3, 5, 2, 9, -4],
                [940] * 30,
            ]
            for lista_prueba in casos_control:
                copia = list(lista_prueba)
                if algoritmo == "heapsort":
                    heapsort(copia)
                else:
                    quicksort(copia)
                validacion = self.validador_orden.validar(lista_prueba, copia)
                if not validacion.es_valido:
                    return {
                        "veredicto": "RECHAZADA",
                        "valor_observado": False,
                        "evidencia": validacion.detalles,
                        "motivo": validacion.motivo,
                    }
            valor_real = True
            aceptada = hipotesis.valor_esperado is valor_real
            return {
                "veredicto": "ACEPTADA" if aceptada else "RECHAZADA",
                "valor_observado": valor_real,
                "evidencia": {"casos_verificados": len(casos_control)},
                "motivo": "Propiedad verificada por ValidadorOrdenYMulticonjunto"
                if aceptada
                else "La afirmacion contradice el comportamiento verificado",
            }

        if propiedad == "invariante_heap":
            lista_prueba = [14, 8, 25, 3, 19, 25, 7, 11, 2]
            validacion = self.validador_heap.validar_traza_heapsort(lista_prueba)
            valor_real = validacion.es_valido
            aceptada = (hipotesis.valor_esperado is valor_real) and valor_real
            return {
                "veredicto": "ACEPTADA" if aceptada else "RECHAZADA",
                "valor_observado": valor_real,
                "evidencia": validacion.certificado if valor_real else validacion.detalles,
                "motivo": validacion.motivo,
            }

        if propiedad == "invariante_particion_3v":
            lista_prueba = [50, 20, 50, 80, 10, 50, 90, 30]
            copia = list(lista_prueba)
            clave_pivote = copia[0]
            frontera_menor, frontera_mayor = particionar_3v(copia, 0, len(copia) - 1)
            validacion = self.validador_particion.validar(
                lista_prueba,
                copia,
                0,
                len(copia) - 1,
                frontera_menor,
                frontera_mayor,
                clave_pivote,
            )
            valor_real = validacion.es_valido
            aceptada = (hipotesis.valor_esperado is valor_real) and valor_real
            return {
                "veredicto": "ACEPTADA" if aceptada else "RECHAZADA",
                "valor_observado": valor_real,
                "evidencia": validacion.certificado if valor_real else validacion.detalles,
                "motivo": validacion.motivo,
            }

        if propiedad == "corte_top_k":
            lote = generar_lote_eventos_sidor(120, semilla=2026)
            salida = top_k(lote, 10, clave=clave_prioridad_evento)
            validacion = self.validador_heap.validar_top_k(
                lote,
                salida,
                10,
                clave=clave_prioridad_evento,
            )
            valor_real = validacion.es_valido
            aceptada = (hipotesis.valor_esperado is valor_real) and valor_real
            return {
                "veredicto": "ACEPTADA" if aceptada else "RECHAZADA",
                "valor_observado": valor_real,
                "evidencia": validacion.certificado if valor_real else validacion.detalles,
                "motivo": validacion.motivo,
            }

        if propiedad == "estabilidad_relativa":
            pares_entrada = [(2, 0), (1, 1), (2, 2), (1, 3), (3, 4), (2, 5)]
            copia = list(pares_entrada)
            clave_primer_campo = lambda elemento: elemento[0]
            if algoritmo == "heapsort":
                heapsort(copia, clave=clave_primer_campo)
            else:
                quicksort(copia, clave=clave_primer_campo)

            indices_clave_dos = [par[1] for par in copia if par[0] == 2]
            indices_clave_uno = [par[1] for par in copia if par[0] == 1]
            es_estable = (
                indices_clave_dos == sorted(indices_clave_dos)
                and indices_clave_uno == sorted(indices_clave_uno)
            )
            aceptada = hipotesis.valor_esperado is es_estable
            return {
                "veredicto": "ACEPTADA" if aceptada else "RECHAZADA",
                "valor_observado": es_estable,
                "evidencia": {
                    "entrada_pares": pares_entrada,
                    "salida_pares": copia,
                    "indices_clave_1": indices_clave_uno,
                    "indices_clave_2": indices_clave_dos,
                },
                "motivo": (
                    f"{algoritmo} no preserva el orden relativo de claves iguales (inestable)"
                    if not es_estable
                    else "Orden relativo preservado"
                ),
            }

        return {
            "veredicto": "SIN_EVIDENCIA",
            "valor_observado": None,
            "evidencia": {"propiedad_solicitada": propiedad},
            "motivo": "Afirmacion sin validador determinista o dependiente de entorno no acotado",
        }

    def construir_matriz_objetivos(self, resultados_por_objetivo):
        ids_mutantes = {mutante.identificador for mutante in CATALOGO_MUTANTES}
        matriz = []
        conteo = {"VP": 0, "FP": 0, "FN": 0, "VN": 0}
        mutantes_no_detectados = []

        for nombre_objetivo, evaluaciones in resultados_por_objetivo.items():
            fallos = [item for item in evaluaciones if not item["paso"]]
            tiene_fallo = len(fallos) > 0
            es_mutante = nombre_objetivo in ids_mutantes

            if es_mutante:
                clasificacion = "VP" if tiene_fallo else "FN"
                if not tiene_fallo:
                    mutantes_no_detectados.append(nombre_objetivo)
            else:
                clasificacion = "FP" if tiene_fallo else "VN"

            conteo[clasificacion] += 1
            matriz.append(
                {
                    "objetivo": nombre_objetivo,
                    "es_mutante": es_mutante,
                    "casos_evaluados": len(evaluaciones),
                    "casos_fallidos": len(fallos),
                    "clasificacion": clasificacion,
                    "primer_fallo": fallos[0] if fallos else None,
                }
            )

        return {
            "conteo": conteo,
            "mutantes_no_detectados": mutantes_no_detectados,
            "detalle": matriz,
        }
