import random

from algorithms.heapsort import obtener_valor_clave


def clasificar_elemento_3v(
    arreglo_datos,
    indice_exploracion,
    frontera_menor,
    frontera_mayor,
    clave_pivote,
    clave,
    descendente,
):
    clave_actual = obtener_valor_clave(arreglo_datos[indice_exploracion], clave)
    debe_ir_izquierda = clave_actual > clave_pivote if descendente else clave_actual < clave_pivote
    debe_ir_derecha = clave_actual < clave_pivote if descendente else clave_actual > clave_pivote

    if debe_ir_izquierda:
        arreglo_datos[frontera_menor], arreglo_datos[indice_exploracion] = (
            arreglo_datos[indice_exploracion],
            arreglo_datos[frontera_menor],
        )
        return frontera_menor + 1, indice_exploracion + 1, frontera_mayor

    if debe_ir_derecha:
        arreglo_datos[indice_exploracion], arreglo_datos[frontera_mayor] = (
            arreglo_datos[frontera_mayor],
            arreglo_datos[indice_exploracion],
        )
        return frontera_menor, indice_exploracion, frontera_mayor - 1

    return frontera_menor, indice_exploracion + 1, frontera_mayor


def particionar_3v(arreglo_datos, indice_bajo, indice_alto, clave=None, descendente=False):
    clave_pivote = obtener_valor_clave(arreglo_datos[indice_bajo], clave)
    frontera_menor = indice_bajo
    indice_exploracion = indice_bajo + 1
    frontera_mayor = indice_alto

    while indice_exploracion <= frontera_mayor:
        frontera_menor, indice_exploracion, frontera_mayor = clasificar_elemento_3v(
            arreglo_datos,
            indice_exploracion,
            frontera_menor,
            frontera_mayor,
            clave_pivote,
            clave,
            descendente,
        )

    return frontera_menor, frontera_mayor


def quicksort(
    arreglo_datos,
    indice_bajo=0,
    indice_alto=None,
    clave=None,
    descendente=False,
    generador_azar=None,
):
    if not isinstance(arreglo_datos, list):
        raise TypeError("El argumento arreglo_datos debe ser una lista")
    if len(arreglo_datos) <= 1:
        if len(arreglo_datos) == 1:
            obtener_valor_clave(arreglo_datos[0], clave)
        return arreglo_datos
    if indice_alto is None:
        indice_alto = len(arreglo_datos) - 1
    if generador_azar is None:
        generador_azar = random.Random(2026)

    while indice_bajo < indice_alto:
        indice_aleatorio = generador_azar.randint(indice_bajo, indice_alto)
        arreglo_datos[indice_bajo], arreglo_datos[indice_aleatorio] = (
            arreglo_datos[indice_aleatorio],
            arreglo_datos[indice_bajo],
        )
        frontera_menor, frontera_mayor = particionar_3v(
            arreglo_datos,
            indice_bajo,
            indice_alto,
            clave=clave,
            descendente=descendente,
        )

        tamano_izquierdo = frontera_menor - indice_bajo
        tamano_derecho = indice_alto - frontera_mayor

        if tamano_izquierdo < tamano_derecho:
            quicksort(
                arreglo_datos,
                indice_bajo,
                frontera_menor - 1,
                clave=clave,
                descendente=descendente,
                generador_azar=generador_azar,
            )
            indice_bajo = frontera_mayor + 1
            continue

        quicksort(
            arreglo_datos,
            frontera_mayor + 1,
            indice_alto,
            clave=clave,
            descendente=descendente,
            generador_azar=generador_azar,
        )
        indice_alto = frontera_menor - 1

    return arreglo_datos
