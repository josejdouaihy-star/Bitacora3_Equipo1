from collections import Counter

from algorithms.heapsort import obtener_valor_clave
from validators.resultado_validacion import ResultadoValidacion


class ValidadorParticionTernaria:
    nombre_validador = "ValidadorParticionTernaria"

    def validar(
        self,
        arreglo_original,
        arreglo_particionado,
        indice_bajo,
        indice_alto,
        frontera_menor,
        frontera_mayor,
        clave_pivote,
        clave=None,
        descendente=False,
    ):
        if not isinstance(arreglo_original, list) or not isinstance(arreglo_particionado, list):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="Los arreglos de particion deben ser listas",
            )

        if len(arreglo_original) != len(arreglo_particionado):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="La longitud tras particionar no coincide con la original",
            )

        if len(arreglo_original) == 0:
            return ResultadoValidacion(
                es_valido=True,
                validador=self.nombre_validador,
                motivo="Particion vacia valida",
                certificado={"tamano": 0},
            )

        limites_validos = (
            0 <= indice_bajo <= frontera_menor <= frontera_mayor <= indice_alto < len(arreglo_particionado)
        )
        if not limites_validos:
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="Fronteras de particion ternaria fuera de rango",
                detalles={
                    "indice_bajo": indice_bajo,
                    "frontera_menor": frontera_menor,
                    "frontera_mayor": frontera_mayor,
                    "indice_alto": indice_alto,
                },
            )

        for indice_izq in range(indice_bajo, frontera_menor):
            clave_izq = obtener_valor_clave(arreglo_particionado[indice_izq], clave)
            invalido_izq = clave_izq <= clave_pivote if descendente else clave_izq >= clave_pivote
            if invalido_izq:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="Elemento invalido en segmento izquierdo de particion 3v",
                    detalles={"indice": indice_izq, "clave": str(clave_izq)},
                )

        for indice_centro in range(frontera_menor, frontera_mayor + 1):
            clave_centro = obtener_valor_clave(arreglo_particionado[indice_centro], clave)
            if clave_centro != clave_pivote:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="Elemento distinto al pivote en segmento central",
                    detalles={"indice": indice_centro, "clave": str(clave_centro)},
                )

        for indice_der in range(frontera_mayor + 1, indice_alto + 1):
            clave_der = obtener_valor_clave(arreglo_particionado[indice_der], clave)
            invalido_der = clave_der >= clave_pivote if descendente else clave_der <= clave_pivote
            if invalido_der:
                return ResultadoValidacion(
                    es_valido=False,
                    validador=self.nombre_validador,
                    motivo="Elemento invalido en segmento derecho de particion 3v",
                    detalles={"indice": indice_der, "clave": str(clave_der)},
                )

        if Counter(arreglo_original) != Counter(arreglo_particionado):
            return ResultadoValidacion(
                es_valido=False,
                validador=self.nombre_validador,
                motivo="La particion altero el multiconjunto original",
            )

        return ResultadoValidacion(
            es_valido=True,
            validador=self.nombre_validador,
            motivo="Invariantes de particion ternaria verificados",
            certificado={
                "segmento_izquierdo": frontera_menor - indice_bajo,
                "segmento_central": frontera_mayor - frontera_menor + 1,
                "segmento_derecho": indice_alto - frontera_mayor,
                "multiconjunto_preservado": True,
            },
        )
