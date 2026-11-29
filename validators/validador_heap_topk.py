from collections import Counter

from algorithms.heapsort import build_max_heap, max_heapify, obtener_valor_clave
from validators.resultado_validacion import ResultadoValidacion
from validators.validador_orden_multiconjunto import ValidadorOrdenYMulticonjunto


class ValidadorHeapYTopK:
    nombre_validador = "ValidadorHeapYTopK"

    def validar_max_heap(self, arreglo_datos, tamano_heap=None, clave=None):
        if not isinstance(arreglo_datos, list):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="El heap debe ser una lista",
            )

        limite_heap = len(arreglo_datos) if tamano_heap is None else tamano_heap
        if limite_heap < 0 or limite_heap > len(arreglo_datos):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="Tamano de heap fuera de rango",
                detalles={"tamano_heap": limite_heap, "longitud_lista": len(arreglo_datos)},
            )

        for indice_padre in range(limite_heap // 2):
            clave_padre = obtener_valor_clave(arreglo_datos[indice_padre], clave)
            indice_izq = 2 * indice_padre + 1
            indice_der = 2 * indice_padre + 2

            if indice_izq < limite_heap:
                clave_izq = obtener_valor_clave(arreglo_datos[indice_izq], clave)
                if clave_padre < clave_izq:
                    return ResultadoValidacion(
                        es_valido=False,
                        validador=self.nombre_validador,
                        motivo="Violacion de propiedad Max-Heap en hijo izquierdo",
                        detalles={
                            "indice_padre": indice_padre,
                            "indice_hijo": indice_izq,
                        },
                    )

            if indice_der < limite_heap:
                clave_der = obtener_valor_clave(arreglo_datos[indice_der], clave)
                if clave_padre < clave_der:
                    return ResultadoValidacion(
                        es_valido=False,
                        validador=self.nombre_validador,
                        motivo="Violacion de propiedad Max-Heap en hijo derecho",
                        detalles={
                            "indice_padre": indice_padre,
                            "indice_hijo": indice_der,
                        },
                    )

        return ResultadoValidacion(
            es_valido=True,
            validador=self.nombre_validador,
            motivo="Propiedad Max-Heap verificada",
            certificado={"nodos_verificados": limite_heap, "max_heap_valido": True},
        )

    def validar_traza_heapsort(self, arreglo_original, clave=None):
        if not isinstance(arreglo_original, list):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="La entrada debe ser una lista",
            )

        copia_trabajo = list(arreglo_original)
        build_max_heap(copia_trabajo, clave=clave)
        verificacion_inicial = self.validar_max_heap(
            copia_trabajo,
            tamano_heap=len(copia_trabajo),
            clave=clave,
        )
        if not verificacion_inicial.es_valido:
            return verificacion_inicial

        pasos_validados = 0
        tamano_total = len(copia_trabajo)
        for indice_fin in range(tamano_total - 1, 0, -1):
            copia_trabajo[0], copia_trabajo[indice_fin] = (
                copia_trabajo[indice_fin],
                copia_trabajo[0],
            )
            max_heapify(copia_trabajo, 0, indice_fin, clave=clave)

            verificacion_paso = self.validar_max_heap(
                copia_trabajo,
                tamano_heap=indice_fin,
                clave=clave,
            )
            if not verificacion_paso.es_valido:
                return verificacion_paso

            clave_raiz = obtener_valor_clave(copia_trabajo[0], clave)
            clave_borde_sufijo = obtener_valor_clave(copia_trabajo[indice_fin], clave)
            if clave_raiz > clave_borde_sufijo:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="Invariante prefijo-heap <= sufijo-ordenado violado",
                    detalles={"indice_fin": indice_fin},
                )
            pasos_validados += 1

        verificacion_final = ValidadorOrdenYMulticonjunto().validar(
            arreglo_original,
            copia_trabajo,
            clave=clave,
            descendente=False,
        )
        if not verificacion_final.es_valido:
            return verificacion_final

        return ResultadoValidacion(
            es_valido=True,
            validador=self.nombre_validador,
            motivo="Traza completa de invariantes de Heapsort verificada",
            certificado={
                "pasos_validados": pasos_validados,
                "tamano": tamano_total,
                "invariante_sufijo_ordenado": True,
            },
        )

    def validar_top_k(self, arreglo_original, salida_top_k, cantidad_top, clave=None):
        if not isinstance(arreglo_original, list) or not isinstance(salida_top_k, list):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="Entrada y salida top_k deben ser listas",
            )

        if isinstance(cantidad_top, bool) or not isinstance(cantidad_top, int) or cantidad_top < 0:
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="El parametro cantidad_top es invalido",
            )

        longitud_esperada = min(cantidad_top, len(arreglo_original))
        if len(salida_top_k) != longitud_esperada:
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="Longitud de salida top_k incorrecta",
                detalles={
                    "longitud_esperada": longitud_esperada,
                    "longitud_recibida": len(salida_top_k),
                },
            )

        if longitud_esperada == 0:
            return ResultadoValidacion(
                es_valido=True,
                validador=self.nombre_validador,
                motivo="Salida top_k vacia valida",
                certificado={"longitud_top_k": 0, "corte_verificado": True},
            )

        claves_top = [obtener_valor_clave(elemento, clave) for elemento in salida_top_k]
        for indice_actual in range(len(claves_top) - 1):
            if claves_top[indice_actual] < claves_top[indice_actual + 1]:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="La salida top_k no esta ordenada de forma descendente",
                    detalles={"indice_violacion": indice_actual},
                )

        conteo_original = Counter(arreglo_original)
        conteo_top = Counter(salida_top_k)
        if conteo_top - conteo_original:
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="La salida top_k contiene elementos inexistentes o excede multiplicidad",
            )

        conteo_restante = conteo_original - conteo_top
        clave_umbral = claves_top[-1]
        for elemento_restante in conteo_restante.elements():
            clave_restante = obtener_valor_clave(elemento_restante, clave)
            if clave_restante > clave_umbral:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="Elemento excluido supera el umbral minimo del top_k",
                    detalles={
                        "clave_excluida": str(clave_restante),
                        "clave_umbral": str(clave_umbral),
                    },
                )

        return ResultadoValidacion(
            es_valido=True,
            validador=self.nombre_validador,
            motivo="Certificado top_k verificado en tiempo lineal O(n)",
            certificado={
                "longitud_top_k": len(salida_top_k),
                "clave_maxima": str(claves_top[0]),
                "clave_umbral": str(clave_umbral),
                "corte_verificado": True,
            },
        )
