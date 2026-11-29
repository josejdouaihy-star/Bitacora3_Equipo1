from algorithms.heapsort import build_max_heap, top_k
from algorithms.quicksort import particionar_3v
from validators import (
    ValidadorHeapYTopK,
    ValidadorOrdenYMulticonjunto,
    ValidadorParticionTernaria,
)


def test_validador_orden_positivo():
    validador = ValidadorOrdenYMulticonjunto()
    entrada = [10, -2, 5, 5, 0]
    salida_asc = [-2, 0, 5, 5, 10]
    salida_desc = [10, 5, 5, 0, -2]

    resultado_asc = validador.validar(entrada, salida_asc, descendente=False)
    resultado_desc = validador.validar(entrada, salida_desc, descendente=True)

    assert resultado_asc.es_valido is True
    assert resultado_asc.certificado["monotonia_verificada"] is True
    assert resultado_desc.es_valido is True


def test_validador_orden_negativo_desordenado():
    validador = ValidadorOrdenYMulticonjunto()
    resultado = validador.validar([3, 1, 2], [1, 3, 2])
    assert resultado.es_valido is False
    assert "monotonia" in resultado.motivo.lower()


def test_validador_orden_negativo_longitud_distinta():
    validador = ValidadorOrdenYMulticonjunto()
    resultado = validador.validar([3, 1, 2], [1, 2])
    assert resultado.es_valido is False
    assert "longitud" in resultado.motivo.lower()


def test_validador_orden_negativo_elemento_alterado():
    validador = ValidadorOrdenYMulticonjunto()
    resultado = validador.validar([3, 1, 2], [1, 2, 99])
    assert resultado.es_valido is False
    assert "multiconjunto" in resultado.motivo.lower()


def test_validador_orden_negativo_sentido_invertido():
    validador = ValidadorOrdenYMulticonjunto()
    resultado = validador.validar([3, 1, 2], [1, 2, 3], descendente=True)
    assert resultado.es_valido is False


def test_validador_heap_y_topk_positivo():
    validador = ValidadorHeapYTopK()
    datos = [14, 8, 25, 3, 19, 25, 7, 11, 2]
    copia_heap = list(datos)
    build_max_heap(copia_heap)

    resultado_heap = validador.validar_max_heap(copia_heap)
    resultado_traza = validador.validar_traza_heapsort(datos)
    salida_top = top_k(datos, 4)
    resultado_top = validador.validar_top_k(datos, salida_top, 4)

    assert resultado_heap.es_valido is True
    assert resultado_traza.es_valido is True
    assert resultado_top.es_valido is True


def test_validador_heap_negativo_hijo_izquierdo_mayor():
    validador = ValidadorHeapYTopK()
    heap_roto = [10, 50, 20, 5, 3]
    resultado = validador.validar_max_heap(heap_roto)
    assert resultado.es_valido is False
    assert "izquierdo" in resultado.motivo.lower()


def test_validador_heap_negativo_hijo_derecho_mayor():
    validador = ValidadorHeapYTopK()
    heap_roto = [30, 20, 90, 10, 5]
    resultado = validador.validar_max_heap(heap_roto)
    assert resultado.es_valido is False
    assert "derecho" in resultado.motivo.lower()


def test_validador_topk_negativo_omite_maximo():
    validador = ValidadorHeapYTopK()
    datos = [10, 90, 30, 70, 50]
    salida_alterada = [70, 50, 30]
    resultado = validador.validar_top_k(datos, salida_alterada, 3)
    assert resultado.es_valido is False
    assert "umbral" in resultado.motivo.lower()


def test_validador_topk_negativo_longitud_o_elemento_falso():
    validador = ValidadorHeapYTopK()
    datos = [10, 90, 30, 70, 50]
    resultado_corto = validador.validar_top_k(datos, [90, 70], 3)
    resultado_falso = validador.validar_top_k(datos, [90, 90, 70], 3)
    assert resultado_corto.es_valido is False
    assert resultado_falso.es_valido is False


def test_validador_particion_ternaria_positivo():
    validador = ValidadorParticionTernaria()
    original = [50, 20, 50, 80, 10, 50, 90, 30]
    particionado = list(original)
    pivote = particionado[0]
    frontera_menor, frontera_mayor = particionar_3v(particionado, 0, len(particionado) - 1)

    resultado = validador.validar(
        original,
        particionado,
        0,
        len(particionado) - 1,
        frontera_menor,
        frontera_mayor,
        pivote,
    )
    assert resultado.es_valido is True


def test_validador_particion_negativo_izquierda_invalida():
    validador = ValidadorParticionTernaria()
    original = [50, 20, 50, 80, 10]
    alterado = [99, 10, 50, 50, 80]
    resultado = validador.validar(original, alterado, 0, 4, 2, 3, 50)
    assert resultado.es_valido is False
    assert "izquierdo" in resultado.motivo.lower()


def test_validador_particion_negativo_centro_impuro():
    validador = ValidadorParticionTernaria()
    original = [50, 20, 50, 80, 10]
    alterado = [10, 20, 45, 50, 80]
    resultado = validador.validar(original, alterado, 0, 4, 2, 3, 50)
    assert resultado.es_valido is False
    assert "central" in resultado.motivo.lower()


def test_validador_particion_negativo_derecha_invalida():
    validador = ValidadorParticionTernaria()
    original = [50, 20, 50, 80, 10]
    alterado = [10, 20, 50, 50, 5]
    resultado = validador.validar(original, alterado, 0, 4, 2, 3, 50)
    assert resultado.es_valido is False
    assert "derecho" in resultado.motivo.lower()


def test_validador_particion_negativo_multiconjunto_alterado():
    validador = ValidadorParticionTernaria()
    original = [50, 20, 50, 80, 10]
    alterado = [10, 20, 50, 50, 99]
    resultado = validador.validar(original, alterado, 0, 4, 2, 3, 50)
    assert resultado.es_valido is False
    assert "multiconjunto" in resultado.motivo.lower()
