import heapq

from algorithms.eventos_sidor import clave_prioridad_evento, generar_lote_eventos_sidor
from algorithms.heapsort import heapsort, top_k
from algorithms.quicksort import quicksort


def test_diferencial_enteros_contra_sorted_y_heapq():
    lotes_prueba = [
        [],
        [5],
        [2, 1],
        [9, -1, 0, 9, 3, -1, 7, 2, 9],
        list(range(200, -1, -1)),
    ]
    for lote in lotes_prueba:
        referencia_asc = sorted(lote)
        referencia_desc = sorted(lote, reverse=True)
        referencia_top = heapq.nlargest(5, lote)

        assert heapsort(list(lote)) == referencia_asc
        assert quicksort(list(lote)) == referencia_asc
        assert heapsort(list(lote), descendente=True) == referencia_desc
        assert quicksort(list(lote), descendente=True) == referencia_desc
        assert top_k(lote, 5) == referencia_top


def test_diferencial_eventos_sidor_condiciones_y_limites():
    for tamano_lote in (1000, 5000):
        lote_eventos = generar_lote_eventos_sidor(tamano_lote, semilla=2026)
        referencia_s2 = sorted(lote_eventos, key=clave_prioridad_evento, reverse=True)
        referencia_s1 = heapq.nlargest(10, lote_eventos, key=clave_prioridad_evento)

        resultado_heapsort = heapsort(
            list(lote_eventos),
            clave=clave_prioridad_evento,
            descendente=True,
        )
        resultado_quicksort = quicksort(
            list(lote_eventos),
            clave=clave_prioridad_evento,
            descendente=True,
        )
        resultado_top_k = top_k(lote_eventos, 10, clave=clave_prioridad_evento)

        assert resultado_heapsort == referencia_s2
        assert resultado_quicksort == referencia_s2
        assert resultado_top_k == referencia_s1
