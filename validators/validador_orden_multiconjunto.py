from collections import Counter

from algorithms.heapsort import obtener_valor_clave
from validators.resultado_validacion import ResultadoValidacion


class ValidadorOrdenYMulticonjunto:
    nombre_validador = "ValidadorOrdenYMulticonjunto"

    def validar(self, arreglo_original, arreglo_resultado, clave=None, descendente=False):
        if not isinstance(arreglo_original, list) or not isinstance(arreglo_resultado, list):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="Entrada y salida deben ser listas",
            )

        if len(arreglo_original) != len(arreglo_resultado):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="La longitud de salida difiere de la entrada",
                detalles={
                    "longitud_original": len(arreglo_original),
                    "longitud_resultado": len(arreglo_resultado),
                },
            )

        try:
            claves_resultado = [
                obtener_valor_clave(elemento, clave) for elemento in arreglo_resultado
            ]
        except Exception as error_clave:
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo=f"Error al extraer clave: {error_clave}",
            )

        for indice_actual in range(len(claves_resultado) - 1):
            clave_izq = claves_resultado[indice_actual]
            clave_der = claves_resultado[indice_actual + 1]
            orden_invalido = clave_izq < clave_der if descendente else clave_izq > clave_der
            if orden_invalido:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="Violacion de monotonia en la salida",
                    detalles={
                        "indice_violacion": indice_actual,
                        "clave_izquierda": str(clave_izq),
                        "clave_derecha": str(clave_der),
                        "descendente": descendente,
                    },
                )

        conteo_original = Counter(arreglo_original)
        conteo_resultado = Counter(arreglo_resultado)
        if conteo_original != conteo_resultado:
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="El multiconjunto de elementos no se preserva exactamente",
                detalles={
                    "elementos_faltantes": len(list((conteo_original - conteo_resultado).elements())),
                    "elementos_sobrantes": len(list((conteo_resultado - conteo_original).elements())),
                },
            )

        extremo_inicial = str(claves_resultado[0]) if claves_resultado else None
        extremo_final = str(claves_resultado[-1]) if claves_resultado else None

        return ResultadoValidacion(
            es_valido=True,
            validador=self.nombre_validador,
            motivo="Orden y multiconjunto verificados",
            certificado={
                "tamano": len(arreglo_resultado),
                "monotonia_verificada": True,
                "multiconjunto_preservado": True,
                "clave_extremo_inicial": extremo_inicial,
                "clave_extremo_final": extremo_final,
            },
        )
