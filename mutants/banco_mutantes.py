import random
from dataclasses import dataclass
from typing import Callable

from algorithms.heapsort import build_max_heap, max_heapify, obtener_valor_clave
from algorithms.quicksort import clasificar_elemento_3v, particionar_3v


@dataclass(frozen=True)
class DefinicionMutante:
    identificador: str
    algoritmo_base: str
    operacion: str
    tipo_error: str
    descripcion: str
    funcion: Callable


def m1_heapsort_frontera_bucle(arreglo_datos, clave=None, descendente=False):
    build_max_heap(arreglo_datos, clave=clave)
    tamano_arreglo = len(arreglo_datos)

    for indice_fin in range(tamano_arreglo - 1, 1, -1):
        arreglo_datos[0], arreglo_datos[indice_fin] = arreglo_datos[indice_fin], arreglo_datos[0]
        max_heapify(arreglo_datos, 0, indice_fin, clave=clave)

    if descendente:
        arreglo_datos.reverse()

    return arreglo_datos


def max_heapify_mutante_derecho(arreglo_datos, indice_raiz, tamano_heap, clave=None):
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
            > obtener_valor_clave(arreglo_datos[indice_actual], clave)
        ):
            indice_mayor = indice_hijo_derecho

        if indice_mayor == indice_actual:
            return

        arreglo_datos[indice_actual], arreglo_datos[indice_mayor] = (
            arreglo_datos[indice_mayor],
            arreglo_datos[indice_actual],
        )
        indice_actual = indice_mayor


def m2_heapsort_comparacion_hijo_derecho(arreglo_datos, clave=None, descendente=False):
    tamano_arreglo = len(arreglo_datos)
    for indice_nodo in range((tamano_arreglo // 2) - 1, -1, -1):
        max_heapify_mutante_derecho(arreglo_datos, indice_nodo, tamano_arreglo, clave=clave)

    for indice_fin in range(tamano_arreglo - 1, 0, -1):
        arreglo_datos[0], arreglo_datos[indice_fin] = arreglo_datos[indice_fin], arreglo_datos[0]
        max_heapify_mutante_derecho(arreglo_datos, 0, indice_fin, clave=clave)

    if descendente:
        arreglo_datos.reverse()

    return arreglo_datos


def m3_topk_tamano_heap_fijo(arreglo_datos, cantidad_top, clave=None):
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
        max_heapify(copia_heap, 0, tamano_arreglo, clave=clave)

    return eventos_criticos


def particionar_3v_frontera_estricta(
    arreglo_datos,
    indice_bajo,
    indice_alto,
    clave=None,
    descendente=False,
):
    clave_pivote = obtener_valor_clave(arreglo_datos[indice_bajo], clave)
    frontera_menor = indice_bajo
    indice_exploracion = indice_bajo + 1
    frontera_mayor = indice_alto

    while indice_exploracion < frontera_mayor:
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


def m4_quicksort_particion_frontera_estricta(
    arreglo_datos,
    indice_bajo=0,
    indice_alto=None,
    clave=None,
    descendente=False,
    generador_azar=None,
):
    if len(arreglo_datos) <= 1:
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
        frontera_menor, frontera_mayor = particionar_3v_frontera_estricta(
            arreglo_datos,
            indice_bajo,
            indice_alto,
            clave=clave,
            descendente=descendente,
        )

        tamano_izquierdo = frontera_menor - indice_bajo
        tamano_derecho = indice_alto - frontera_mayor

        if tamano_izquierdo < tamano_derecho:
            m4_quicksort_particion_frontera_estricta(
                arreglo_datos,
                indice_bajo,
                frontera_menor - 1,
                clave=clave,
                descendente=descendente,
                generador_azar=generador_azar,
            )
            indice_bajo = frontera_mayor + 1
            continue

        m4_quicksort_particion_frontera_estricta(
            arreglo_datos,
            frontera_mayor + 1,
            indice_alto,
            clave=clave,
            descendente=descendente,
            generador_azar=generador_azar,
        )
        indice_alto = frontera_menor - 1

    return arreglo_datos


def clasificar_elemento_3v_salto_derecho(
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
        return frontera_menor, indice_exploracion + 1, frontera_mayor - 1

    return frontera_menor, indice_exploracion + 1, frontera_mayor


def particionar_3v_salto_derecho(
    arreglo_datos,
    indice_bajo,
    indice_alto,
    clave=None,
    descendente=False,
):
    clave_pivote = obtener_valor_clave(arreglo_datos[indice_bajo], clave)
    frontera_menor = indice_bajo
    indice_exploracion = indice_bajo + 1
    frontera_mayor = indice_alto

    while indice_exploracion <= frontera_mayor:
        frontera_menor, indice_exploracion, frontera_mayor = clasificar_elemento_3v_salto_derecho(
            arreglo_datos,
            indice_exploracion,
            frontera_menor,
            frontera_mayor,
            clave_pivote,
            clave,
            descendente,
        )

    return frontera_menor, frontera_mayor


def m5_quicksort_avance_zona_derecha(
    arreglo_datos,
    indice_bajo=0,
    indice_alto=None,
    clave=None,
    descendente=False,
    generador_azar=None,
):
    if len(arreglo_datos) <= 1:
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
        frontera_menor, frontera_mayor = particionar_3v_salto_derecho(
            arreglo_datos,
            indice_bajo,
            indice_alto,
            clave=clave,
            descendente=descendente,
        )

        tamano_izquierdo = frontera_menor - indice_bajo
        tamano_derecho = indice_alto - frontera_mayor

        if tamano_izquierdo < tamano_derecho:
            m5_quicksort_avance_zona_derecha(
                arreglo_datos,
                indice_bajo,
                frontera_menor - 1,
                clave=clave,
                descendente=descendente,
                generador_azar=generador_azar,
            )
            indice_bajo = frontera_mayor + 1
            continue

        m5_quicksort_avance_zona_derecha(
            arreglo_datos,
            frontera_mayor + 1,
            indice_alto,
            clave=clave,
            descendente=descendente,
            generador_azar=generador_azar,
        )
        indice_alto = frontera_menor - 1

    return arreglo_datos


def m6_quicksort_frontera_recursiva_desplazada(
    arreglo_datos,
    indice_bajo=0,
    indice_alto=None,
    clave=None,
    descendente=False,
    generador_azar=None,
):
    if len(arreglo_datos) <= 1:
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
            m6_quicksort_frontera_recursiva_desplazada(
                arreglo_datos,
                indice_bajo,
                frontera_menor - 1,
                clave=clave,
                descendente=descendente,
                generador_azar=generador_azar,
            )
            indice_bajo = frontera_mayor + 2
            continue

        m6_quicksort_frontera_recursiva_desplazada(
            arreglo_datos,
            frontera_mayor + 2,
            indice_alto,
            clave=clave,
            descendente=descendente,
            generador_azar=generador_azar,
        )
        indice_alto = frontera_menor - 1

    return arreglo_datos


CATALOGO_MUTANTES = (
    DefinicionMutante(
        identificador="M1_heapsort_frontera_bucle",
        algoritmo_base="heapsort",
        operacion="heapsort",
        tipo_error="sutil_frontera",
        descripcion="Detiene el bucle de extraccion de Heapsort en 1 en vez de 0.",
        funcion=m1_heapsort_frontera_bucle,
    ),
    DefinicionMutante(
        identificador="M2_heapsort_comparacion_hijo_derecho",
        algoritmo_base="heapsort",
        operacion="heapsort",
        tipo_error="sutil_condicion",
        descripcion="Compara hijo derecho contra indice_actual en lugar de indice_mayor.",
        funcion=m2_heapsort_comparacion_hijo_derecho,
    ),
    DefinicionMutante(
        identificador="M3_topk_tamano_heap_fijo",
        algoritmo_base="top_k",
        operacion="top_k",
        tipo_error="sutil_indice",
        descripcion="Mantiene tamano_arreglo fijo al restaurar el heap tras extraer.",
        funcion=m3_topk_tamano_heap_fijo,
    ),
    DefinicionMutante(
        identificador="M4_quicksort_particion_frontera_estricta",
        algoritmo_base="quicksort",
        operacion="quicksort",
        tipo_error="sutil_condicion_bucle",
        descripcion="Usa < en vez de <= en el bucle de particionar_3v.",
        funcion=m4_quicksort_particion_frontera_estricta,
    ),
    DefinicionMutante(
        identificador="M5_quicksort_avance_zona_derecha",
        algoritmo_base="quicksort",
        operacion="quicksort",
        tipo_error="sutil_orden_puntero",
        descripcion="Incrementa indice_exploracion tras intercambiar con frontera_mayor.",
        funcion=m5_quicksort_avance_zona_derecha,
    ),
    DefinicionMutante(
        identificador="M6_quicksort_frontera_recursiva_desplazada",
        algoritmo_base="quicksort",
        operacion="quicksort",
        tipo_error="frontera_recursiva",
        descripcion="Desplaza frontera_mayor + 2 en la llamada del subarreglo derecho.",
        funcion=m6_quicksort_frontera_recursiva_desplazada,
    ),
)

MAPA_MUTANTES = {
    mutante.identificador: mutante for mutante in CATALOGO_MUTANTES
}
