import csv
import heapq
import hashlib
import io
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from agent.generador import GeneradorAuditoria
from agent.orquestador import OrquestadorAuditoria
from algorithms.eventos_sidor import (
    ORIGENES_SIDOR,
    EventoSidor,
    calcular_criticidad,
    clave_prioridad_evento,
    construir_evento_individual,
    generar_lote_eventos_sidor,
)
from algorithms.heapsort import heapsort, top_k
from algorithms.quicksort import quicksort
from algorithms.quicksort_lomuto import quicksort_lomuto
from validators.validador_heap_topk import ValidadorHeapYTopK
from validators.validador_orden_multiconjunto import ValidadorOrdenYMulticonjunto


class ServicioAuditoriaSidor:
    def __init__(self, ruta_raiz=None):
        self.ruta_raiz = Path(ruta_raiz) if ruta_raiz else Path(__file__).resolve().parent.parent
        self.validador_orden = ValidadorOrdenYMulticonjunto()
        self.validador_heap = ValidadorHeapYTopK()
        self.ultimo_procesamiento = None
        self.ultima_auditoria = None
        self.estado_simulacion = {
            "activa": False,
            "tick": 0,
            "contador_id": 0,
            "tiempo_actual": int(time.time()),
            "semilla_base": 2026,
            "generador_aleatorio": random.Random(2026),
            "eventos_actuales": [],
            "ultimos_ids_inyectados": [],
            "ultimo_evento_tipo": "ninguno",
            "historial_rendimiento": [],
            "resultado_actual": None,
        }
        self.iniciar_simulacion(cantidad_inicial=30, cantidad_top=10, semilla=2026, incluir_lomuto=False)

    def clasificar_banda_criticidad(self, criticidad):
        if criticidad >= 700:
            return "CRITICO"
        if criticidad >= 300:
            return "ADVERTENCIA"
        return "INFORMATIVO"

    def serializar_evento(self, evento_obj, ids_nuevos=None):
        conjunto_nuevos = ids_nuevos or set()
        return {
            "identificador": evento_obj.identificador,
            "marca_tiempo": evento_obj.marca_tiempo,
            "origen": evento_obj.origen,
            "criticidad": evento_obj.criticidad,
            "banda": self.clasificar_banda_criticidad(evento_obj.criticidad),
            "reciente": evento_obj.identificador in conjunto_nuevos,
        }

    def construir_eventos_desde_entrada(self, lista_eventos_api):
        return [
            EventoSidor(
                identificador=int(item.identificador),
                marca_tiempo=int(item.marca_tiempo),
                origen=str(item.origen).strip(),
                criticidad=int(item.criticidad),
            )
            for item in lista_eventos_api
        ]

    def parsear_csv_eventos(self, contenido_csv):
        lector = csv.DictReader(io.StringIO(contenido_csv.strip()))
        if not lector.fieldnames:
            raise ValueError("El archivo CSV no contiene encabezados validos.")

        nombres_limpios = {nombre.strip().lower(): nombre for nombre in lector.fieldnames}
        requeridos = ("identificador", "marca_tiempo", "origen", "criticidad")
        faltantes = [columna for columna in requeridos if columna not in nombres_limpios]
        if faltantes:
            raise ValueError(f"Faltan columnas requeridas en CSV: {', '.join(faltantes)}")

        eventos_parseados = []
        for numero_fila, fila in enumerate(lector, start=2):
            try:
                criticidad_val = int(fila[nombres_limpios["criticidad"]].strip())
                if criticidad_val < 0 or criticidad_val > 1000:
                    raise ValueError(f"Criticidad fuera de rango [0, 1000] en fila {numero_fila}")
                origen_limpio = str(fila[nombres_limpios["origen"]]).strip()
                if not origen_limpio:
                    raise ValueError(f"Origen vacio en fila {numero_fila}")
                eventos_parseados.append(
                    EventoSidor(
                        identificador=int(fila[nombres_limpios["identificador"]].strip()),
                        marca_tiempo=int(fila[nombres_limpios["marca_tiempo"]].strip()),
                        origen=origen_limpio,
                        criticidad=criticidad_val,
                    )
                )
            except ValueError as error_fila:
                raise ValueError(f"Error en fila {numero_fila}: {error_fila}") from error_fila

        if not eventos_parseados:
            raise ValueError("El archivo CSV no contiene filas de eventos.")
        return eventos_parseados

    def consultar_estado_sistema(self):
        generador = GeneradorAuditoria()
        ollama_activo = generador.ollama_disponible()
        modo_recomendado = "ollama" if ollama_activo else "programatico"
        return {
            "estado": "operativo",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "modelo_llm": generador.modelo_ollama,
            "url_ollama": generador.url_ollama,
            "ollama_disponible": ollama_activo,
            "modo_auto_efectivo": modo_recomendado,
            "fallback_configurado": "qwen2.5-coder:3b -> programatico",
            "modos_soportados": ["auto", "ollama", "programatico", "replay"],
            "simulacion_eventos_actuales": len(self.estado_simulacion["eventos_actuales"]),
            "simulacion_tick_actual": self.estado_simulacion["tick"],
        }

    def medir_ejecucion(self, funcion_ejecutar):
        inicio = time.perf_counter()
        resultado = funcion_ejecutar()
        fin = time.perf_counter()
        return resultado, round((fin - inicio) * 1000.0, 4)

    def procesar_y_comparar_eventos(
        self,
        lista_eventos,
        cantidad_top=10,
        semilla=2026,
        incluir_lomuto=False,
        ids_nuevos=None,
        registrar_como_ultimo=True,
    ):
        total_eventos = len(lista_eventos)
        if total_eventos == 0:
            raise ValueError("Se requiere al menos un evento para procesar.")

        k_efectivo = min(cantidad_top, total_eventos)

        salida_topk, tiempo_topk_ms = self.medir_ejecucion(
            lambda: top_k(list(lista_eventos), k_efectivo, clave=clave_prioridad_evento)
        )
        salida_heapsort, tiempo_heapsort_ms = self.medir_ejecucion(
            lambda: heapsort(list(lista_eventos), clave=clave_prioridad_evento, descendente=True)
        )
        salida_quicksort, tiempo_quicksort_ms = self.medir_ejecucion(
            lambda: quicksort(
                list(lista_eventos),
                clave=clave_prioridad_evento,
                descendente=True,
                generador_azar=random.Random(semilla),
            )
        )
        salida_timsort, tiempo_timsort_ms = self.medir_ejecucion(
            lambda: sorted(lista_eventos, key=clave_prioridad_evento, reverse=True)
        )

        validacion_topk = self.validador_heap.validar_top_k(
            lista_eventos,
            salida_topk,
            k_efectivo,
            clave=clave_prioridad_evento,
        )
        validacion_heapsort = self.validador_orden.validar(
            lista_eventos,
            salida_heapsort,
            clave=clave_prioridad_evento,
            descendente=True,
        )
        validacion_quicksort = self.validador_orden.validar(
            lista_eventos,
            salida_quicksort,
            clave=clave_prioridad_evento,
            descendente=True,
        )
        referencia_heapq = heapq.nlargest(k_efectivo, lista_eventos, key=clave_prioridad_evento)
        diferencial_topk_ok = salida_topk == referencia_heapq
        diferencial_orden_ok = salida_heapsort == salida_timsort and salida_quicksort == salida_timsort
        coincidencia_hs_qs = salida_heapsort == salida_quicksort

        comparativa_algoritmos = [
            {
                "algoritmo": "top_k",
                "etiqueta": f"Top-K (Max-Heap parcial, k={k_efectivo})",
                "complejidad": "Theta(n + k log n)",
                "tiempo_ms": tiempo_topk_ms,
                "elementos_salida": len(salida_topk),
                "valido": validacion_topk.es_valido and diferencial_topk_ok,
                "validador": validacion_topk.validador,
                "motivo": validacion_topk.motivo,
            },
            {
                "algoritmo": "heapsort",
                "etiqueta": "Heapsort (In-place determinista)",
                "complejidad": "O(n log n) peor caso",
                "tiempo_ms": tiempo_heapsort_ms,
                "elementos_salida": len(salida_heapsort),
                "valido": validacion_heapsort.es_valido and diferencial_orden_ok,
                "validador": validacion_heapsort.validador,
                "motivo": validacion_heapsort.motivo,
            },
            {
                "algoritmo": "quicksort_3v",
                "etiqueta": "Quicksort 3 vias (Dijkstra aleatorizado)",
                "complejidad": "O(n log n) prom / Theta(n) repetidos",
                "tiempo_ms": tiempo_quicksort_ms,
                "elementos_salida": len(salida_quicksort),
                "valido": validacion_quicksort.es_valido and diferencial_orden_ok,
                "validador": validacion_quicksort.validador,
                "motivo": validacion_quicksort.motivo,
            },
            {
                "algoritmo": "sorted_timsort",
                "etiqueta": "sorted() Python (Referencia Timsort C)",
                "complejidad": "O(n log n) compilado en C",
                "tiempo_ms": tiempo_timsort_ms,
                "elementos_salida": len(salida_timsort),
                "valido": True,
                "validador": "ReferenciaNativa",
                "motivo": "Referencia diferencial oficial de Python",
            },
        ]

        if incluir_lomuto and total_eventos <= 2000:
            salida_lomuto, tiempo_lomuto_ms = self.medir_ejecucion(
                lambda: quicksort_lomuto(
                    list(lista_eventos),
                    clave=clave_prioridad_evento,
                )
            )
            validacion_lomuto = self.validador_orden.validar(
                lista_eventos,
                salida_lomuto,
                clave=clave_prioridad_evento,
                descendente=False,
            )
            comparativa_algoritmos.append(
                {
                    "algoritmo": "quicksort_lomuto",
                    "etiqueta": "Quicksort Lomuto (Control peor caso)",
                    "complejidad": "O(n^2) en ordenados/repetidos",
                    "tiempo_ms": tiempo_lomuto_ms,
                    "elementos_salida": len(salida_lomuto),
                    "valido": validacion_lomuto.es_valido,
                    "validador": validacion_lomuto.validador,
                    "motivo": validacion_lomuto.motivo,
                }
            )

        divisor_topk = max(tiempo_topk_ms, 0.0001)
        factor_heapsort_vs_topk = round(tiempo_heapsort_ms / divisor_topk, 2)
        factor_quicksort_vs_topk = round(tiempo_quicksort_ms / divisor_topk, 2)

        criticos = sum(1 for item in salida_heapsort if item.criticidad >= 700)
        advertencias = sum(1 for item in salida_heapsort if 300 <= item.criticidad < 700)
        informativos = sum(1 for item in salida_heapsort if item.criticidad < 300)

        tablero_s1 = [
            {"posicion": indice, **self.serializar_evento(item, ids_nuevos)}
            for indice, item in enumerate(salida_topk, start=1)
        ]
        reporte_s2 = [
            {"posicion": indice, **self.serializar_evento(item, ids_nuevos)}
            for indice, item in enumerate(salida_heapsort, start=1)
        ]

        resumen_resultado = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "total_eventos": total_eventos,
            "cantidad_top": k_efectivo,
            "semilla": semilla,
            "bandas": {
                "criticos": criticos,
                "advertencias": advertencias,
                "informativos": informativos,
            },
            "certificacion": {
                "top_k_valido": validacion_topk.es_valido and diferencial_topk_ok,
                "heapsort_valido": validacion_heapsort.es_valido,
                "quicksort_valido": validacion_quicksort.es_valido,
                "coincidencia_heapsort_quicksort": coincidencia_hs_qs,
                "diferencial_timsort_ok": diferencial_orden_ok,
                "certificado_top_k": validacion_topk.certificado,
                "todos_aprobados": (
                    validacion_topk.es_valido
                    and validacion_heapsort.es_valido
                    and validacion_quicksort.es_valido
                    and coincidencia_hs_qs
                    and diferencial_orden_ok
                ),
            },
            "aceleracion_topk": {
                "vs_heapsort": factor_heapsort_vs_topk,
                "vs_quicksort_3v": factor_quicksort_vs_topk,
            },
            "comparativa_algoritmos": comparativa_algoritmos,
            "tablero_s1": tablero_s1,
            "reporte_s2": reporte_s2,
        }

        if registrar_como_ultimo:
            self.ultimo_procesamiento = resumen_resultado
        return resumen_resultado

    def iniciar_simulacion(
        self,
        cantidad_inicial=25,
        cantidad_top=10,
        semilla=None,
        incluir_lomuto=False,
    ):
        inicio_turno = time.time()
        semilla_usada = semilla if semilla is not None else int(inicio_turno * 1000) % 1000000
        generador_rng = random.Random(semilla_usada)
        eventos_base = generar_lote_eventos_sidor(
            cantidad_inicial, semilla=semilla_usada, tiempo_base=int(inicio_turno)
        )
        tiempo_maximo = max((item.marca_tiempo for item in eventos_base), default=int(inicio_turno))

        self.estado_simulacion = {
            "activa": True,
            "tick": 1,
            "contador_id": len(eventos_base),
            "tiempo_actual": tiempo_maximo + 1,
            "semilla_base": semilla_usada,
            "generador_aleatorio": generador_rng,
            "eventos_actuales": list(eventos_base),
            "ultimos_ids_inyectados": [],
            "ultimo_evento_tipo": "inicio_turno",
            "historial_rendimiento": [],
            "resultado_actual": None,
        }

        resultado = self.procesar_y_comparar_eventos(
            self.estado_simulacion["eventos_actuales"],
            cantidad_top=cantidad_top,
            semilla=semilla_usada,
            incluir_lomuto=incluir_lomuto,
            ids_nuevos=set(),
            registrar_como_ultimo=True,
        )
        self.registrar_punto_historial(resultado, tipo_rafaga="inicio_turno", cantidad_inyectada=cantidad_inicial)
        self.estado_simulacion["resultado_actual"] = resultado
        return self.obtener_estado_simulacion()

    def generar_alertas_simuladas(self, cantidad_nuevas, tipo_rafaga):
        generador_rng = self.estado_simulacion["generador_aleatorio"]
        eventos_generados = []

        for paso_actual in range(cantidad_nuevas):
            self.estado_simulacion["contador_id"] += 1
            self.estado_simulacion["tiempo_actual"] += generador_rng.randint(1, 3)
            nuevo_id = self.estado_simulacion["contador_id"]
            marca_actual = self.estado_simulacion["tiempo_actual"]

            if tipo_rafaga == "emergencia_critica":
                criticidad_emergencia = calcular_criticidad(
                    generador_rng.randint(5, 6),
                    3,
                    generador_rng.randint(1, 4),
                )
                criticidad_final = max(920, min(999, criticidad_emergencia + generador_rng.randint(0, 39)))
                origen_emergencia = generador_rng.choice(("alto_horno", "enlace_planta"))
                eventos_generados.append(
                    EventoSidor(
                        identificador=nuevo_id,
                        marca_tiempo=marca_actual,
                        origen=origen_emergencia,
                        criticidad=criticidad_final,
                    )
                )
            elif tipo_rafaga == "avalancha_repetidos":
                eventos_generados.append(
                    EventoSidor(
                        identificador=nuevo_id,
                        marca_tiempo=marca_actual,
                        origen="alto_horno",
                        criticidad=940,
                    )
                )
            else:
                eventos_generados.append(
                    construir_evento_individual(
                        indice_evento=nuevo_id,
                        tiempo_base=marca_actual,
                        generador=generador_rng,
                    )
                )

        return eventos_generados

    def registrar_punto_historial(self, resultado, tipo_rafaga, cantidad_inyectada):
        tiempos = {
            item["algoritmo"]: item["tiempo_ms"]
            for item in resultado["comparativa_algoritmos"]
        }
        tablero = resultado["tablero_s1"]
        crit_maxima = tablero[0]["criticidad"] if tablero else 0
        punto = {
            "tick": self.estado_simulacion["tick"],
            "tipo_rafaga": tipo_rafaga,
            "inyectadas": cantidad_inyectada,
            "total_eventos": resultado["total_eventos"],
            "top_k_ms": tiempos.get("top_k", 0.0),
            "heapsort_ms": tiempos.get("heapsort", 0.0),
            "quicksort_3v_ms": tiempos.get("quicksort_3v", 0.0),
            "sorted_timsort_ms": tiempos.get("sorted_timsort", 0.0),
            "top_1_criticidad": crit_maxima,
            "certificados_ok": resultado["certificacion"]["todos_aprobados"],
        }
        historial = self.estado_simulacion["historial_rendimiento"]
        historial.append(punto)
        if len(historial) > 40:
            self.estado_simulacion["historial_rendimiento"] = historial[-40:]

    def ejecutar_tick_simulacion(
        self,
        cantidad_nuevas=5,
        tipo_rafaga="aleatoria",
        cantidad_top=10,
        incluir_lomuto=False,
    ):
        nuevas_alertas = self.generar_alertas_simuladas(cantidad_nuevas, tipo_rafaga)
        self.estado_simulacion["tick"] += 1
        self.estado_simulacion["eventos_actuales"].extend(nuevas_alertas)
        ids_recientes = [item.identificador for item in nuevas_alertas]
        self.estado_simulacion["ultimos_ids_inyectados"] = ids_recientes
        self.estado_simulacion["ultimo_evento_tipo"] = tipo_rafaga

        resultado = self.procesar_y_comparar_eventos(
            self.estado_simulacion["eventos_actuales"],
            cantidad_top=cantidad_top,
            semilla=self.estado_simulacion["semilla_base"],
            incluir_lomuto=incluir_lomuto,
            ids_nuevos=set(ids_recientes),
            registrar_como_ultimo=True,
        )
        self.registrar_punto_historial(
            resultado,
            tipo_rafaga=tipo_rafaga,
            cantidad_inyectada=len(nuevas_alertas),
        )
        self.estado_simulacion["resultado_actual"] = resultado
        return {
            **self.obtener_estado_simulacion(),
            "alertas_inyectadas": [self.serializar_evento(item) for item in nuevas_alertas],
        }

    def obtener_estado_simulacion(self):
        resultado = self.estado_simulacion["resultado_actual"]
        for seccion in ("tablero_s1", "reporte_s2"):
            for evento in resultado[seccion]:
                if "detalle" not in evento:
                    identidad = f"{self.estado_simulacion['semilla_base']}:{evento['identificador']}:{evento['marca_tiempo']}:{evento['origen']}"
                    rng = random.Random(hashlib.sha256(identidad.encode()).digest())
                    latencia = rng.randint(8, 2400)
                    reintentos = rng.randint(0, 12)
                    evento["detalle"] = {
                        "tipo": "Telemetría simulada",
                        "equipo": f"{evento['origen'].upper()}-{rng.randint(1, 48):02d}",
                        "canal": f"Canal {rng.randint(1, 16):02d}",
                        "latencia_ms": latencia,
                        "reintentos": reintentos,
                        "perdida_paquetes_pct": round(rng.uniform(0, 18), 2),
                        "descripcion": f"Evento registrado en {evento['origen'].replace('_', ' ')} con criticidad {evento['criticidad']}/1000. La muestra simulada registró {latencia} ms de latencia y {reintentos} reintentos.",
                    }
        return {
            "activa": self.estado_simulacion["activa"],
            "tick": self.estado_simulacion["tick"],
            "semilla_base": self.estado_simulacion["semilla_base"],
            "ultimo_evento_tipo": self.estado_simulacion["ultimo_evento_tipo"],
            "ultimos_ids_inyectados": list(self.estado_simulacion["ultimos_ids_inyectados"]),
            "historial_rendimiento": list(self.estado_simulacion["historial_rendimiento"]),
            "resultado": self.estado_simulacion["resultado_actual"],
        }

    def ejecutar_auditoria_agente(
        self,
        modo="auto",
        fallback_auto="programatico",
        max_iteraciones=3,
        semilla=2026,
        persistir_archivos=False,
    ):
        orquestador = OrquestadorAuditoria(semilla=semilla)
        resultado = orquestador.ejecutar_ciclo(
            modo=modo,
            max_iteraciones=max_iteraciones,
            fallback_auto=fallback_auto,
            persistir_archivos=persistir_archivos,
        )
        self.ultima_auditoria = resultado
        return resultado

    def leer_ultima_auditoria_disco(self):
        ruta_matriz = self.ruta_raiz / "logs" / "matriz_deteccion.json"
        ruta_jsonl = self.ruta_raiz / "logs" / "auditoria.jsonl"
        datos_matriz = None
        ultimos_eventos = []

        if ruta_matriz.exists():
            datos_matriz = json.loads(ruta_matriz.read_text(encoding="utf-8"))
        elif self.ultima_auditoria is not None:
            datos_matriz = self.ultima_auditoria

        if ruta_jsonl.exists():
            lineas = ruta_jsonl.read_text(encoding="utf-8").splitlines()
            for linea in lineas[-40:]:
                if linea.strip():
                    ultimos_eventos.append(json.loads(linea))
        elif datos_matriz and "ultimos_eventos_jsonl" in datos_matriz:
            ultimos_eventos = datos_matriz["ultimos_eventos_jsonl"]

        return {
            "matriz": datos_matriz,
            "ultimos_eventos_jsonl": ultimos_eventos,
            "origenes_permitidos": list(ORIGENES_SIDOR),
        }

    def leer_resumen_experimentos(self):
        ruta_resumen = self.ruta_raiz / "experiments" / "resumen_experimentos.json"
        if not ruta_resumen.exists():
            return {"disponible": False, "resumen": [], "ambiente": {}}
        contenido = json.loads(ruta_resumen.read_text(encoding="utf-8"))
        return {
            "disponible": True,
            "ruta_grafica": "/graficas/comparativa_familias.png",
            **contenido,
        }
