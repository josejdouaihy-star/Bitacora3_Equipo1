import json
import os
import random
import socket
import sys
import time
import urllib.request
from pathlib import Path

RAIZ_PROYECTO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROYECTO not in sys.path:
    sys.path.insert(0, RAIZ_PROYECTO)

from algorithms.eventos_sidor import clave_prioridad_evento, generar_lote_eventos_sidor
from algorithms.heapsort import heapsort, top_k
from algorithms.quicksort import particionar_3v, quicksort
from algorithms.quicksort_lomuto import quicksort_lomuto
from mutants.banco_mutantes import MAPA_MUTANTES


def bloquear_conexion_red(*argumentos, **argumentos_clave):
    raise PermissionError("Red bloqueada en ejecutor aislado")


def activar_bloqueo_red():
    socket.socket = bloquear_conexion_red
    socket.create_connection = bloquear_conexion_red
    urllib.request.urlopen = bloquear_conexion_red


def serializar_evento_o_valor(elemento):
    if hasattr(elemento, "identificador") and hasattr(elemento, "criticidad"):
        return {
            "identificador": elemento.identificador,
            "marca_tiempo": elemento.marca_tiempo,
            "origen": elemento.origen,
            "criticidad": elemento.criticidad,
        }
    return elemento


def resolver_objetivo(nombre_objetivo):
    catalogo_correcto = {
        "heapsort": heapsort,
        "top_k": top_k,
        "quicksort": quicksort,
        "particionar_3v": particionar_3v,
        "quicksort_lomuto": quicksort_lomuto,
    }
    if nombre_objetivo in catalogo_correcto:
        return catalogo_correcto[nombre_objetivo]
    if nombre_objetivo in MAPA_MUTANTES:
        return MAPA_MUTANTES[nombre_objetivo].funcion
    raise ValueError(f"Objetivo desconocido en trabajador aislado: {nombre_objetivo}")


def ejecutar_carga_trabajo(carga):
    nombre_objetivo = carga["objetivo"]
    operacion = carga["operacion"]
    descendente = bool(carga.get("descendente", False))
    cantidad_top = int(carga.get("cantidad_top", 10))
    usar_eventos_sidor = bool(carga.get("usar_eventos_sidor", False))
    semilla = int(carga.get("semilla", 2026))
    funcion_objetivo = resolver_objetivo(nombre_objetivo)

    if usar_eventos_sidor:
        cantidad_eventos = int(carga.get("cantidad_eventos", 100))
        datos_entrada = generar_lote_eventos_sidor(cantidad_eventos, semilla=semilla)
        funcion_clave = clave_prioridad_evento
    else:
        datos_entrada = list(carga["datos"])
        funcion_clave = None

    copia_trabajo = list(datos_entrada)
    tiempo_inicio = time.perf_counter()

    if operacion == "heapsort":
        salida_cruda = funcion_objetivo(copia_trabajo, clave=funcion_clave, descendente=descendente)
    elif operacion == "quicksort":
        generador_local = random.Random(semilla)
        salida_cruda = funcion_objetivo(
            copia_trabajo,
            clave=funcion_clave,
            descendente=descendente,
            generador_azar=generador_local,
        )
    elif operacion == "top_k":
        salida_cruda = funcion_objetivo(copia_trabajo, cantidad_top, clave=funcion_clave)
    elif operacion == "particionar_3v":
        if len(copia_trabajo) == 0:
            salida_cruda = {"arreglo": [], "frontera_menor": 0, "frontera_mayor": -1}
        else:
            frontera_menor, frontera_mayor = funcion_objetivo(
                copia_trabajo,
                0,
                len(copia_trabajo) - 1,
                clave=funcion_clave,
                descendente=descendente,
            )
            salida_cruda = {
                "arreglo": [serializar_evento_o_valor(item) for item in copia_trabajo],
                "frontera_menor": frontera_menor,
                "frontera_mayor": frontera_mayor,
            }
    elif operacion == "quicksort_lomuto":
        salida_cruda = funcion_objetivo(copia_trabajo, clave=funcion_clave)
    elif operacion == "probar_red_bloqueada":
        socket.create_connection(("127.0.0.1", 11434), timeout=1)
        salida_cruda = []
    elif operacion == "inspeccionar_entorno":
        salida_cruda = sorted(os.environ.keys())
    else:
        raise ValueError(f"Operacion no soportada: {operacion}")

    tiempo_fin = time.perf_counter()
    duracion_ms = (tiempo_fin - tiempo_inicio) * 1000.0

    if isinstance(salida_cruda, list):
        salida_serializada = [serializar_evento_o_valor(item) for item in salida_cruda]
    else:
        salida_serializada = salida_cruda

    return {
        "exito_ejecucion": True,
        "salida": salida_serializada,
        "tiempo_ms": round(duracion_ms, 6),
        "error": "",
        "tipo_error": "",
        "entorno_aislado": {
            "variables_entorno_visibles": len(os.environ),
            "directorio_trabajo": os.getcwd(),
            "red_bloqueada": True,
        },
    }


def punto_entrada():
    activar_bloqueo_red()
    texto_entrada = sys.stdin.read()
    carga = json.loads(texto_entrada)
    try:
        respuesta = ejecutar_carga_trabajo(carga)
    except Exception as error_ejecucion:
        respuesta = {
            "exito_ejecucion": False,
            "salida": [],
            "tiempo_ms": 0.0,
            "error": str(error_ejecucion),
            "tipo_error": type(error_ejecucion).__name__,
            "entorno_aislado": {
                "variables_entorno_visibles": len(os.environ),
                "directorio_trabajo": os.getcwd(),
                "red_bloqueada": True,
            },
        }
    sys.stdout.write(json.dumps(respuesta, ensure_ascii=False))


if __name__ == "__main__":
    punto_entrada()
