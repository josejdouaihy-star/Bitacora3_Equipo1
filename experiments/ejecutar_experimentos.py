import argparse
import csv
import gc
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as graficador

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algorithms.eventos_sidor import clave_prioridad_evento, generar_lote_eventos_sidor
from algorithms.heapsort import heapsort, top_k
from algorithms.quicksort import quicksort
from algorithms.quicksort_lomuto import quicksort_lomuto
from validators.validador_heap_topk import ValidadorHeapYTopK
from validators.validador_orden_multiconjunto import ValidadorOrdenYMulticonjunto

sys.setrecursionlimit(20000)


def construir_lote_familia(familia, tamano, semilla_base):
    generador = random.Random(semilla_base + tamano)
    if familia == "aleatoria_uniforme":
        return [generador.randint(-100000, 100000) for indice_item in range(tamano)], None
    if familia == "ordenada_ascendente":
        return list(range(tamano)), None
    if familia == "ordenada_inversa":
        return list(range(tamano - 1, -1, -1)), None
    if familia == "inundacion_repetidos":
        return [generador.choice((940, 940, 940, 820, 960)) for indice_item in range(tamano)], None
    if familia == "rafaga_sidor":
        return generar_lote_eventos_sidor(tamano, semilla=semilla_base), clave_prioridad_evento
    raise ValueError(f"Familia desconocida: {familia}")


def medir_corrida_unica(algoritmo_nombre, funcion_algoritmo, datos_entrada, funcion_clave, descendente):
    validador_orden = ValidadorOrdenYMulticonjunto()
    validador_heap = ValidadorHeapYTopK()
    copia_datos = list(datos_entrada)

    gc.collect()
    gc.disable()
    tiempo_inicio = time.perf_counter()
    if algoritmo_nombre == "sorted_timsort":
        resultado = sorted(copia_datos, key=funcion_clave, reverse=descendente)
    elif algoritmo_nombre == "top_k_10":
        resultado = funcion_algoritmo(copia_datos, 10, clave=funcion_clave)
    elif algoritmo_nombre == "quicksort_lomuto":
        resultado = funcion_algoritmo(copia_datos, clave=funcion_clave)
    elif algoritmo_nombre == "quicksort_3v":
        resultado = funcion_algoritmo(
            copia_datos,
            clave=funcion_clave,
            descendente=descendente,
            generador_azar=random.Random(2026),
        )
    else:
        resultado = funcion_algoritmo(copia_datos, clave=funcion_clave, descendente=descendente)
    tiempo_fin = time.perf_counter()
    gc.enable()

    if algoritmo_nombre == "top_k_10":
        validacion = validador_heap.validar_top_k(datos_entrada, resultado, 10, clave=funcion_clave)
    else:
        validacion = validador_orden.validar(
            datos_entrada,
            resultado,
            clave=funcion_clave,
            descendente=descendente,
        )
    if not validacion.es_valido:
        raise AssertionError(f"Fallo de validacion en experimento {algoritmo_nombre}: {validacion.motivo}")

    return (tiempo_fin - tiempo_inicio) * 1000.0


def calcular_estadisticos(tiempos_ms):
    arreglo_np = np.array(tiempos_ms, dtype=float)
    cuartil_25 = float(np.percentile(arreglo_np, 25))
    cuartil_75 = float(np.percentile(arreglo_np, 75))
    return {
        "mediana_ms": float(statistics.median(tiempos_ms)),
        "iqr_ms": float(cuartil_75 - cuartil_25),
        "min_ms": float(min(tiempos_ms)),
        "max_ms": float(max(tiempos_ms)),
        "media_ms": float(statistics.mean(tiempos_ms)),
        "desviacion_ms": float(statistics.stdev(tiempos_ms)) if len(tiempos_ms) > 1 else 0.0,
    }


def detectar_ambiente():
    return {
        "sistema_operativo": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "procesador": platform.processor() or "desconocido",
        "python_version": f"{platform.python_version()} ({platform.python_implementation()})",
        "numpy_version": np.__version__,
        "matplotlib_version": matplotlib.__version__,
    }


def ejecutar_experimentos(modo="preliminar", semilla_base=2026):
    raiz = Path(__file__).resolve().parent.parent
    dir_experimentos = raiz / "experiments"
    dir_graficas = dir_experimentos / "graficas"
    dir_graficas.mkdir(parents=True, exist_ok=True)

    if modo == "completo":
        tamanos_generales = [500, 1000, 2500, 5000, 10000]
        tamanos_lomuto_adverso = [250, 500, 1000, 1500]
        repeticiones = 9
    else:
        tamanos_generales = [500, 1000, 2500, 5000]
        tamanos_lomuto_adverso = [250, 500, 1000, 1500]
        repeticiones = 7

    familias = (
        "aleatoria_uniforme",
        "ordenada_ascendente",
        "ordenada_inversa",
        "inundacion_repetidos",
        "rafaga_sidor",
    )

    catalogo_algoritmos = [
        ("heapsort", heapsort),
        ("quicksort_3v", quicksort),
        ("quicksort_lomuto", quicksort_lomuto),
        ("sorted_timsort", sorted),
    ]

    filas_crudas = []
    resumen_agregado = []

    for familia in familias:
        descendente = familia == "rafaga_sidor"
        for nombre_algoritmo, funcion_algoritmo in catalogo_algoritmos:
            es_lomuto_adverso = (
                nombre_algoritmo == "quicksort_lomuto"
                and familia in ("ordenada_ascendente", "ordenada_inversa", "inundacion_repetidos")
            )
            if nombre_algoritmo == "quicksort_lomuto" and familia == "rafaga_sidor":
                continue

            lista_tamanos = tamanos_lomuto_adverso if es_lomuto_adverso else tamanos_generales
            for tamano in lista_tamanos:
                datos_entrada, funcion_clave = construir_lote_familia(familia, tamano, semilla_base)
                tiempos_corrida = []
                for numero_rep in range(1, repeticiones + 1):
                    duracion_ms = medir_corrida_unica(
                        nombre_algoritmo,
                        funcion_algoritmo,
                        datos_entrada,
                        funcion_clave,
                        descendente,
                    )
                    tiempos_corrida.append(duracion_ms)
                    filas_crudas.append(
                        {
                            "familia": familia,
                            "algoritmo": nombre_algoritmo,
                            "tamano": tamano,
                            "repeticion": numero_rep,
                            "semilla": semilla_base,
                            "tiempo_ms": round(duracion_ms, 6),
                        }
                    )

                estadisticos = calcular_estadisticos(tiempos_corrida)
                resumen_agregado.append(
                    {
                        "familia": familia,
                        "algoritmo": nombre_algoritmo,
                        "tamano": tamano,
                        "repeticiones": repeticiones,
                        **{clave_est: round(valor_est, 6) for clave_est, valor_est in estadisticos.items()},
                    }
                )

        if familia == "rafaga_sidor":
            for tamano in tamanos_generales:
                datos_entrada, funcion_clave = construir_lote_familia(familia, tamano, semilla_base)
                tiempos_topk = []
                for numero_rep in range(1, repeticiones + 1):
                    duracion_ms = medir_corrida_unica(
                        "top_k_10",
                        top_k,
                        datos_entrada,
                        funcion_clave,
                        True,
                    )
                    tiempos_topk.append(duracion_ms)
                    filas_crudas.append(
                        {
                            "familia": familia,
                            "algoritmo": "top_k_10",
                            "tamano": tamano,
                            "repeticion": numero_rep,
                            "semilla": semilla_base,
                            "tiempo_ms": round(duracion_ms, 6),
                        }
                    )
                estadisticos = calcular_estadisticos(tiempos_topk)
                resumen_agregado.append(
                    {
                        "familia": familia,
                        "algoritmo": "top_k_10",
                        "tamano": tamano,
                        "repeticiones": repeticiones,
                        **{clave_est: round(valor_est, 6) for clave_est, valor_est in estadisticos.items()},
                    }
                )

    ruta_csv = dir_experimentos / "datos_crudos.csv"
    with ruta_csv.open("w", newline="", encoding="utf-8") as archivo_csv:
        escritor = csv.DictWriter(
            archivo_csv,
            fieldnames=["familia", "algoritmo", "tamano", "repeticion", "semilla", "tiempo_ms"],
        )
        escritor.writeheader()
        escritor.writerows(filas_crudas)

    ambiente = detectar_ambiente()
    paquete_resumen = {
        "modo": modo,
        "semilla": semilla_base,
        "repeticiones": repeticiones,
        "ambiente": ambiente,
        "resumen": resumen_agregado,
    }
    ruta_json = dir_experimentos / "resumen_experimentos.json"
    ruta_json.write_text(json.dumps(paquete_resumen, indent=2, ensure_ascii=False), encoding="utf-8")

    ruta_grafica = dir_graficas / "comparativa_familias.png"
    generar_grafica(resumen_agregado, ruta_grafica)
    imprimir_resumen(paquete_resumen, ruta_csv, ruta_grafica)


def generar_grafica(resumen_agregado, ruta_grafica):
    familias_panel = [
        ("aleatoria_uniforme", "A) Aleatoria Uniforme"),
        ("ordenada_ascendente", "B) Ordenada (Adversa Lomuto)"),
        ("inundacion_repetidos", "C) Inundacion Claves Repetidas"),
        ("rafaga_sidor", "D) Rafaga SIDOR (Eventos)"),
    ]
    estilos = {
        "heapsort": {"color": "#1f77b4", "marcador": "o", "linea": "-"},
        "quicksort_3v": {"color": "#2ca02c", "marcador": "^", "linea": "-"},
        "quicksort_lomuto": {"color": "#d62728", "marcador": "s", "linea": "--"},
        "top_k_10": {"color": "#9467bd", "marcador": "D", "linea": ":"},
        "sorted_timsort": {"color": "#7f7f7f", "marcador": "x", "linea": "-."},
    }

    figura, ejes = graficador.subplots(2, 2, figsize=(12, 8), dpi=220)
    lista_ejes = ejes.flatten()

    for indice_panel, (clave_familia, titulo_panel) in enumerate(familias_panel):
        eje_actual = lista_ejes[indice_panel]
        for nombre_algo, estilo in estilos.items():
            subconjunto = [
                fila
                for fila in resumen_agregado
                if fila["familia"] == clave_familia and fila["algoritmo"] == nombre_algo
            ]
            if not subconjunto:
                continue
            subconjunto.sort(key=lambda fila: fila["tamano"])
            tamanos = [fila["tamano"] for fila in subconjunto]
            medianas = [fila["mediana_ms"] for fila in subconjunto]
            dispersiones = [fila["iqr_ms"] for fila in subconjunto]
            eje_actual.errorbar(
                tamanos,
                medianas,
                yerr=dispersiones,
                label=nombre_algo,
                color=estilo["color"],
                marker=estilo["marcador"],
                linestyle=estilo["linea"],
                linewidth=1.6,
                capsize=3,
            )
        eje_actual.set_title(titulo_panel, fontsize=10, fontweight="bold")
        eje_actual.set_xlabel("Tamano de entrada (n)", fontsize=9)
        eje_actual.set_ylabel("Mediana +/- IQR (ms)", fontsize=9)
        eje_actual.grid(True, linestyle=":", alpha=0.6)
        eje_actual.legend(fontsize=8)

    figura.suptitle("Auditoria Experimental Equipo 1 (SIDOR) - Mediana e IQR (Semilla 2026)", fontsize=11, fontweight="bold")
    figura.tight_layout()
    figura.savefig(ruta_grafica, dpi=220)
    graficador.close(figura)


def imprimir_resumen(paquete_resumen, ruta_csv, ruta_grafica):
    ambiente = paquete_resumen["ambiente"]
    print("=" * 86)
    print("EXPERIMENTO REPRODUCIBLE - EQUIPO 1 (SIDOR)")
    print(f"SO: {ambiente['sistema_operativo']} | Python: {ambiente['python_version']}")
    print(f"Procesador: {ambiente['procesador']} | Semilla: {paquete_resumen['semilla']}")
    print("=" * 86)
    print(f"{'Familia':<22} | {'Algoritmo':<17} | {'n':>5} | {'Mediana(ms)':>11} | {'IQR(ms)':>9}")
    print("-" * 76)
    for fila in paquete_resumen["resumen"]:
        print(
            f"{fila['familia']:<22} | {fila['algoritmo']:<17} | "
            f"{fila['tamano']:>5} | {fila['mediana_ms']:>11.4f} | {fila['iqr_ms']:>9.4f}"
        )
    print("-" * 76)
    print(f"Datos crudos: {ruta_csv}")
    print(f"Grafica PNG : {ruta_grafica}")


def main():
    parser = argparse.ArgumentParser(description="Experimentos reproducibles Equipo 1")
    parser.add_argument("--modo", choices=["preliminar", "completo"], default="preliminar")
    parser.add_argument("--semilla", type=int, default=2026)
    argumentos = parser.parse_args()
    ejecutar_experimentos(modo=argumentos.modo, semilla_base=argumentos.semilla)


if __name__ == "__main__":
    main()
