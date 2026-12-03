import json
import urllib.error
import urllib.request

from agent.modelos import CasoEntradaAuditoria, HipotesisAuditoria


class GeneradorAuditoria:
    def __init__(
        self,
        url_ollama="http://127.0.0.1:11434",
        modelo_ollama="qwen2.5-coder:3b",
        semilla=2026,
    ):
        self.url_ollama = url_ollama.rstrip("/")
        self.modelo_ollama = modelo_ollama
        self.semilla = semilla

    def ollama_disponible(self):
        try:
            solicitud = urllib.request.Request(f"{self.url_ollama}/api/tags", method="GET")
            with urllib.request.urlopen(solicitud, timeout=2.0) as respuesta:
                datos = json.loads(respuesta.read().decode("utf-8"))
                modelos = [item.get("name", "") for item in datos.get("models", [])]
                return any(self.modelo_ollama.split(":")[0] in nombre for nombre in modelos)
        except Exception:
            return False

    def construir_prompt_iteracion(self, iteracion, mutantes_no_detectados):
        if iteracion == 1:
            contexto_previo = (
                "Esta es la iteracion 1. Se auditan heapsort, quicksort (3 vias) y top_k "
                "para priorizacion de eventos SIDOR (clave: criticidad, -marca_tiempo, -id)."
            )
        else:
            contexto_previo = (
                f"Esta es la iteracion {iteracion}. En la iteracion previa quedaron sin detectar "
                f"estos mutantes (Falsos Negativos): {mutantes_no_detectados}. "
                "Propone casos de frontera, topologias de heap y vectores adversos para detectarlos."
            )

        return (
            "Eres un asistente de auditoria algoritmica. Responde EXCLUSIVAMENTE en JSON valido "
            "y compacto (sin texto largo) con estas tres claves exactas:\n"
            '1) "afirmaciones": exactamente 4 objetos {"propiedad", "algoritmo", "valor_esperado", "justificacion"} '
            "(justificacion de maximo 12 palabras). "
            'Usa valores de "propiedad" de esta lista: "orden_y_multiconjunto", "estabilidad_relativa", '
            '"invariante_heap", "invariante_particion_3v", "corte_top_k", "complejidad_universal_sin_modelo". '
            'En "algoritmo" usa "heapsort", "quicksort" o "top_k". '
            'Incluye explicitamente la evaluacion de "estabilidad_relativa" (true/false) para heapsort y quicksort.\n'
            '2) "casos_enteros": exactamente 3 listas pequenas de enteros (ej. [2, 1], [3, 1, 2, 1]).\n'
            '3) "hallazgos_revision": exactamente 2 frases breves sobre posibles riesgos de frontera o indices.\n'
            f"Contexto: {contexto_previo}"
        )

    def consultar_ollama(self, iteracion, mutantes_no_detectados):
        prompt = self.construir_prompt_iteracion(iteracion, mutantes_no_detectados)
        cuerpo = json.dumps(
            {
                "model": self.modelo_ollama,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "seed": self.semilla + iteracion,
                    "num_ctx": 2048,
                    "num_predict": 750,
                },
            },
            ensure_ascii=False,
        ).encode("utf-8")

        solicitud = urllib.request.Request(
            f"{self.url_ollama}/api/generate",
            data=cuerpo,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(solicitud, timeout=180.0) as respuesta:
            paquete = json.loads(respuesta.read().decode("utf-8"))

        texto_respuesta = paquete.get("response", "{}")
        error_parseo = ""
        try:
            datos_parseados = json.loads(texto_respuesta)
        except json.JSONDecodeError as error_json:
            datos_parseados = {}
            error_parseo = str(error_json)
        return {
            "iteracion": iteracion,
            "modelo": self.modelo_ollama,
            "prompt": prompt,
            "parametros": {"temperature": 0.1, "seed": self.semilla + iteracion, "format": "json"},
            "respuesta_cruda": texto_respuesta,
            "respuesta_json": datos_parseados,
            "error_parseo": error_parseo,
            "eval_count": paquete.get("eval_count"),
            "total_duration_ns": paquete.get("total_duration"),
        }

    def construir_casos_base_iteracion(self, iteracion):
        if iteracion == 1:
            return [
                CasoEntradaAuditoria("I1_vacio_heap", "vacia", "heapsort", []),
                CasoEntradaAuditoria("I1_vacio_qs", "vacia", "quicksort", []),
                CasoEntradaAuditoria("I1_unitario_heap", "unitaria", "heapsort", [42]),
                CasoEntradaAuditoria("I1_unitario_qs", "unitaria", "quicksort", [42]),
                CasoEntradaAuditoria("I1_ordenado_3_heap", "ordenada", "heapsort", [1, 2, 3]),
                CasoEntradaAuditoria("I1_ordenado_3_qs", "ordenada", "quicksort", [1, 2, 3]),
                CasoEntradaAuditoria("I1_topk_1", "limite_k1", "top_k", [10, 50, 30], cantidad_top=1),
            ]

        return [
            CasoEntradaAuditoria("I2_par_invertido_heap", "limite_par", "heapsort", [2, 1]),
            CasoEntradaAuditoria(
                "I2_heap_izq_mayor_der",
                "adverso_heap",
                "heapsort",
                [1, 30, 20, 5, 4, 2, 1],
            ),
            CasoEntradaAuditoria(
                "I2_mixto_duplicados_heap",
                "duplicados",
                "heapsort",
                [14, 8, 25, 3, 19, 25, 7, 11, 2],
            ),
            CasoEntradaAuditoria(
                "I2_topk_corte_multiple",
                "corte_topk",
                "top_k",
                [10, 90, 30, 70, 50, 85],
                cantidad_top=4,
            ),
            CasoEntradaAuditoria("I2_par_invertido_qs", "limite_par", "quicksort", [2, 1]),
            CasoEntradaAuditoria(
                "I2_qs_frontera_variada",
                "adverso_particion",
                "quicksort",
                [5, 3, 8, 5, 1, 9, 2, 7, 4, 6],
            ),
            CasoEntradaAuditoria(
                "I2_qs_inundacion_y_extremos",
                "inundacion",
                "quicksort",
                [940, 100, 940, 960, 940, 20, 940, 500],
            ),
            CasoEntradaAuditoria(
                "I2_sidor_heapsort_desc",
                "sidor_rafaga",
                "heapsort",
                [],
                descendente=True,
                usar_eventos_sidor=True,
                cantidad_eventos=120,
                semilla=self.semilla,
            ),
            CasoEntradaAuditoria(
                "I2_sidor_quicksort_desc",
                "sidor_rafaga",
                "quicksort",
                [],
                descendente=True,
                usar_eventos_sidor=True,
                cantidad_eventos=120,
                semilla=self.semilla,
            ),
            CasoEntradaAuditoria(
                "I2_sidor_topk",
                "sidor_topk",
                "top_k",
                [],
                cantidad_top=10,
                usar_eventos_sidor=True,
                cantidad_eventos=120,
                semilla=self.semilla,
            ),
        ]

    def normalizar_valor_esperado(self, valor_crudo):
        if isinstance(valor_crudo, str):
            texto_limpio = valor_crudo.strip().lower()
            if texto_limpio == "true":
                return True
            if texto_limpio == "false":
                return False
        return valor_crudo

    def convertir_afirmaciones_llm(self, iteracion, respuesta_json, origen):
        hipotesis_generadas = []
        afirmaciones = respuesta_json.get("afirmaciones", [])
        if isinstance(afirmaciones, list):
            for indice_afirmacion, item in enumerate(afirmaciones):
                if not isinstance(item, dict):
                    continue
                valor_normalizado = self.normalizar_valor_esperado(item.get("valor_esperado"))
                hipotesis_generadas.append(
                    HipotesisAuditoria(
                        identificador=f"H_I{iteracion}_{indice_afirmacion + 1}",
                        propiedad=str(item.get("propiedad", "desconocida")),
                        algoritmo_objetivo=str(item.get("algoritmo", "heapsort")),
                        valor_esperado=valor_normalizado,
                        justificacion=str(item.get("justificacion", "")),
                        origen=origen,
                    )
                )
        return hipotesis_generadas

    def convertir_casos_llm(self, iteracion, respuesta_json):
        casos_extra = []
        listas_crudas = respuesta_json.get("casos_enteros", [])
        if isinstance(listas_crudas, list):
            for indice_lista, lista_item in enumerate(listas_crudas[:5]):
                if isinstance(lista_item, list) and all(
                    isinstance(numero, int) and not isinstance(numero, bool)
                    for numero in lista_item
                ):
                    casos_extra.append(
                        CasoEntradaAuditoria(
                            identificador=f"LLM_I{iteracion}_heap_{indice_lista + 1}",
                            familia="propuesta_llm",
                            operacion="heapsort",
                            datos=list(lista_item),
                        )
                    )
                    casos_extra.append(
                        CasoEntradaAuditoria(
                            identificador=f"LLM_I{iteracion}_qs_{indice_lista + 1}",
                            familia="propuesta_llm",
                            operacion="quicksort",
                            datos=list(lista_item),
                        )
                    )
        return casos_extra

    def generar_propuesta(
        self,
        iteracion,
        modo,
        mutantes_no_detectados,
        registro,
        fallback_auto="replay",
    ):
        casos = self.construir_casos_base_iteracion(iteracion)
        hipotesis = []
        registro_llm = None
        modo_efectivo = modo
        modelo_usado = "programatico"

        if modo == "auto":
            if self.ollama_disponible():
                modo_efectivo = "ollama"
            elif fallback_auto == "programatico":
                modo_efectivo = "programatico"
            elif registro.cargar_respuestas_replay():
                modo_efectivo = "replay"
            else:
                modo_efectivo = "programatico"

        fallback_activado = modo == "auto" and modo_efectivo != "ollama"

        if modo_efectivo == "ollama":
            registro_llm = self.consultar_ollama(iteracion, mutantes_no_detectados)
            registro.registrar_interaccion_llm(registro_llm)
            modelo_usado = self.modelo_ollama
            respuesta_json = registro_llm["respuesta_json"]
            hipotesis.extend(self.convertir_afirmaciones_llm(iteracion, respuesta_json, "ollama"))
            casos.extend(self.convertir_casos_llm(iteracion, respuesta_json))
        elif modo_efectivo == "replay":
            respuestas_previas = registro.cargar_respuestas_replay()
            coincidencia = next(
                (item for item in respuestas_previas if item.get("iteracion") == iteracion),
                None,
            )
            if coincidencia is not None:
                modelo_usado = str(coincidencia.get("modelo", self.modelo_ollama))
                respuesta_json = coincidencia.get("respuesta_json", {})
                hipotesis.extend(self.convertir_afirmaciones_llm(iteracion, respuesta_json, "replay_ollama"))
                casos.extend(self.convertir_casos_llm(iteracion, respuesta_json))
            else:
                modo_efectivo = "programatico"

        if not hipotesis:
            hipotesis = self.generar_hipotesis_programaticas(iteracion)

        return {
            "modo_efectivo": modo_efectivo,
            "modelo_usado": modelo_usado,
            "fallback_activado": fallback_activado,
            "casos": casos,
            "hipotesis": hipotesis,
            "registro_llm": registro_llm,
        }

    def generar_hipotesis_programaticas(self, iteracion):
        if iteracion == 1:
            return [
                HipotesisAuditoria(
                    identificador="H_P1_1",
                    propiedad="orden_y_multiconjunto",
                    algoritmo_objetivo="heapsort",
                    valor_esperado=True,
                    justificacion="Heapsort debe ordenar y preservar elementos.",
                    origen="programatico",
                ),
                HipotesisAuditoria(
                    identificador="H_P1_2",
                    propiedad="invariante_heap",
                    algoritmo_objetivo="heapsort",
                    valor_esperado=True,
                    justificacion="Cada paso mantiene prefijo Max-Heap y sufijo ordenado.",
                    origen="programatico",
                ),
            ]
        return [
            HipotesisAuditoria(
                identificador="H_P2_1",
                propiedad="invariante_particion_3v",
                algoritmo_objetivo="quicksort",
                valor_esperado=True,
                justificacion="La particion ternaria separa estrictamente en <, == y >.",
                origen="programatico",
            ),
            HipotesisAuditoria(
                identificador="H_P2_2",
                propiedad="corte_top_k",
                algoritmo_objetivo="top_k",
                valor_esperado=True,
                justificacion="Ningun elemento excluido supera el umbral minimo del top_k.",
                origen="programatico",
            ),
        ]
