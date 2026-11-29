from algorithms.heapsort import obtener_valor_clave


def particionar_lomuto(arreglo_datos, indice_izquierdo, indice_derecho, clave=None):
    valor_pivote = obtener_valor_clave(arreglo_datos[indice_derecho], clave)
    indice_frontera = indice_izquierdo - 1

    for indice_exploracion in range(indice_izquierdo, indice_derecho):
        if obtener_valor_clave(arreglo_datos[indice_exploracion], clave) <= valor_pivote:
            indice_frontera = indice_frontera + 1
            arreglo_datos[indice_frontera], arreglo_datos[indice_exploracion] = (
                arreglo_datos[indice_exploracion],
                arreglo_datos[indice_frontera],
            )

    arreglo_datos[indice_frontera + 1], arreglo_datos[indice_derecho] = (
        arreglo_datos[indice_derecho],
        arreglo_datos[indice_frontera + 1],
    )
    return indice_frontera + 1


def quicksort_lomuto(arreglo_datos, indice_izquierdo=0, indice_derecho=None, clave=None):
    if not isinstance(arreglo_datos, list):
        raise TypeError("El argumento arreglo_datos debe ser una lista")
    if indice_derecho is None:
        indice_derecho = len(arreglo_datos) - 1

    if indice_izquierdo < indice_derecho:
        indice_pivote = particionar_lomuto(
            arreglo_datos,
            indice_izquierdo,
            indice_derecho,
            clave=clave,
        )
        quicksort_lomuto(arreglo_datos, indice_izquierdo, indice_pivote - 1, clave=clave)
        quicksort_lomuto(arreglo_datos, indice_pivote + 1, indice_derecho, clave=clave)

    return arreglo_datos
