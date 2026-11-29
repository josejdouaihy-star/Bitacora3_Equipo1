import pytest
from hypothesis import given, seed, settings
from hypothesis import strategies as estrategias_hypothesis

from algorithms.eventos_sidor import clave_prioridad_evento, generar_lote_eventos_sidor
from algorithms.heapsort import heapsort, top_k
from algorithms.quicksort import particionar_3v, quicksort
from validators import (
    ValidadorHeapYTopK,
    ValidadorOrdenYMulticonjunto,
    ValidadorParticionTernaria,
)


def test_caso_normal_enteros_y_sidor():
    validador_orden = ValidadorOrdenYMulticonjunto()
    validador_heap = ValidadorHeapYTopK()

    entrada = [15, -3, 8, 15, 0, 42, -10]
    copia_heap = list(entrada)
    copia_qs = list(entrada)
    heapsort(copia_heap)
    quicksort(copia_qs)

    assert validador_orden.validar(entrada, copia_heap).es_valido is True
    assert validador_orden.validar(entrada, copia_qs).es_valido is True

    lote_sidor = generar_lote_eventos_sidor(500, semilla=2026)
    tablero = top_k(lote_sidor, 10, clave=clave_prioridad_evento)
    assert tablero[0].criticidad == 960
    assert tablero[0].origen == "enlace_planta"
    assert validador_heap.validar_top_k(lote_sidor, tablero, 10, clave=clave_prioridad_evento).es_valido is True


def test_caso_limite_pares_y_top_k_bordes():
    validador_orden = ValidadorOrdenYMulticonjunto()
    validador_heap = ValidadorHeapYTopK()

    for pareja in ([2, 1], [1, 2], [7, 7]):
        copia_heap = list(pareja)
        copia_qs = list(pareja)
        heapsort(copia_heap)
        quicksort(copia_qs)
        assert validador_orden.validar(pareja, copia_heap).es_valido is True
        assert validador_orden.validar(pareja, copia_qs).es_valido is True

    base = [10, 50, 30, 90, 20]
    assert top_k(base, 0) == []
    assert validador_heap.validar_top_k(base, top_k(base, 5), 5).es_valido is True
    assert validador_heap.validar_top_k(base, top_k(base, 20), 20).es_valido is True


def test_entrada_vacia_y_minima():
    assert heapsort([]) == []
    assert quicksort([]) == []
    assert top_k([], 5) == []
    assert heapsort([42]) == [42]
    assert quicksort([42]) == [42]
    assert top_k([42], 5) == [42]


def test_entradas_invalidas_rechazadas():
    with pytest.raises(ValueError):
        top_k([10, 20, 30], -1)
    with pytest.raises(TypeError):
        top_k([10, 20, 30], True)
    with pytest.raises(TypeError):
        heapsort(None)
    with pytest.raises(TypeError):
        quicksort("no_es_lista")
    with pytest.raises(TypeError):
        heapsort([1, "texto"])
    with pytest.raises(TypeError):
        quicksort([1, "texto"])


def test_casos_adversos_ordenado_inverso_e_inundacion():
    validador_orden = ValidadorOrdenYMulticonjunto()
    validador_heap = ValidadorHeapYTopK()

    ordenado = list(range(500))
    invertido = list(range(499, -1, -1))
    inundacion = [940] * 2000

    for familia in (ordenado, invertido, inundacion):
        copia_heap = list(familia)
        copia_qs = list(familia)
        heapsort(copia_heap)
        quicksort(copia_qs)
        assert validador_orden.validar(familia, copia_heap).es_valido is True
        assert validador_orden.validar(familia, copia_qs).es_valido is True

    assert validador_heap.validar_top_k(inundacion, top_k(inundacion, 10), 10).es_valido is True


@seed(2026)
@settings(max_examples=100, derandomize=True)
@given(estrategias_hypothesis.lists(estrategias_hypothesis.integers(min_value=-1000, max_value=1000)))
def test_propiedad_hypothesis_orden_y_multiconjunto(lista_generada):
    validador = ValidadorOrdenYMulticonjunto()
    copia_heap = list(lista_generada)
    copia_qs = list(lista_generada)

    heapsort(copia_heap)
    quicksort(copia_qs)

    assert validador.validar(lista_generada, copia_heap).es_valido is True
    assert validador.validar(lista_generada, copia_qs).es_valido is True


@seed(2026)
@settings(max_examples=100, derandomize=True)
@given(
    estrategias_hypothesis.lists(
        estrategias_hypothesis.integers(min_value=-500, max_value=500),
        min_size=1,
        max_size=120,
    )
)
def test_propiedad_hypothesis_particion_ternaria(lista_generada):
    validador = ValidadorParticionTernaria()
    copia = list(lista_generada)
    pivote = copia[0]
    frontera_menor, frontera_mayor = particionar_3v(copia, 0, len(copia) - 1)
    assert validador.validar(
        lista_generada,
        copia,
        0,
        len(copia) - 1,
        frontera_menor,
        frontera_mayor,
        pivote,
    ).es_valido is True


@seed(2026)
@settings(max_examples=100, derandomize=True)
@given(
    estrategias_hypothesis.lists(
        estrategias_hypothesis.integers(min_value=0, max_value=1000),
        max_size=200,
    ),
    estrategias_hypothesis.integers(min_value=0, max_value=50),
)
def test_propiedad_hypothesis_certificado_top_k(lista_generada, cantidad_top):
    validador = ValidadorHeapYTopK()
    salida = top_k(lista_generada, cantidad_top)
    assert validador.validar_top_k(lista_generada, salida, cantidad_top).es_valido is True
