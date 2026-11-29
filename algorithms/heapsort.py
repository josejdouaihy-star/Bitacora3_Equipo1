def obtener_valor_clave(elemento, funcion_clave):
    if funcion_clave is None:
        return elemento
    return funcion_clave(elemento)


def max_heapify(arreglo_datos, indice_raiz, tamano_heap, clave=None):
    indice_actual = indice_raiz
    while True:
        indice_hijo_izquierdo = 2 * indice_actual + 1
        indice_hijo_derecho = 2 * indice_actual + 2
        indice_mayor = indice_actual

        if (
            indice_hijo_izquierdo < tamano_heap
            and obtener_valor_clave(arreglo_datos[indice_hijo_izquierdo], clave)
            > obtener_valor_clave(arreglo_datos[indice_mayor], clave)
        ):
            indice_mayor = indice_hijo_izquierdo

        if (
            indice_hijo_derecho < tamano_heap
            and obtener_valor_clave(arreglo_datos[indice_hijo_derecho], clave)
            > obtener_valor_clave(arreglo_datos[indice_mayor], clave)
        ):
            indice_mayor = indice_hijo_derecho

        if indice_mayor == indice_actual:
            return

        arreglo_datos[indice_actual], arreglo_datos[indice_mayor] = (
            arreglo_datos[indice_mayor],
            arreglo_datos[indice_actual],
        )
        indice_actual = indice_mayor


def build_max_heap(arreglo_datos, clave=None):
    tamano_arreglo = len(arreglo_datos)
    for indice_nodo in range((tamano_arreglo // 2) - 1, -1, -1):
        max_heapify(arreglo_datos, indice_nodo, tamano_arreglo, clave=clave)


def heapsort(arreglo_datos, clave=None, descendente=False):
    if not isinstance(arreglo_datos, list):
        raise TypeError("El argumento arreglo_datos debe ser una lista")
    build_max_heap(arreglo_datos, clave=clave)
    tamano_arreglo = len(arreglo_datos)

    for indice_fin in range(tamano_arreglo - 1, 0, -1):
        arreglo_datos[0], arreglo_datos[indice_fin] = arreglo_datos[indice_fin], arreglo_datos[0]
        max_heapify(arreglo_datos, 0, indice_fin, clave=clave)

    if descendente:
        arreglo_datos.reverse()

    return arreglo_datos


def top_k(arreglo_datos, cantidad_top, clave=None):
    if not isinstance(arreglo_datos, list):
        raise TypeError("El argumento arreglo_datos debe ser una lista")
    if isinstance(cantidad_top, bool) or not isinstance(cantidad_top, int):
        raise TypeError("El parametro cantidad_top debe ser un entero")
    if cantidad_top < 0:
        raise ValueError("El parametro cantidad_top debe ser mayor o igual a cero")
    if cantidad_top == 0 or len(arreglo_datos) == 0:
        return []

    copia_heap = list(arreglo_datos)
    build_max_heap(copia_heap, clave=clave)
    tamano_arreglo = len(copia_heap)
    limite_extraccion = min(cantidad_top, tamano_arreglo)
    eventos_criticos = []

    for paso_extraccion in range(limite_extraccion):
        eventos_criticos.append(copia_heap[0])
        indice_fin = tamano_arreglo - 1 - paso_extraccion
        copia_heap[0], copia_heap[indice_fin] = copia_heap[indice_fin], copia_heap[0]
        max_heapify(copia_heap, 0, indice_fin, clave=clave)

    return eventos_criticos
