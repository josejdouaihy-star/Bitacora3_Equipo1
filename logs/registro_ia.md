# Registro de Uso de IA y Semaforo — Equipo 1 (SIDOR)

## 1. Declaracion de Nivel de IA
- **Nivel declarado:** **Nivel C (LLM local en tiempo de ejecucion + asistente de desarrollo)**.
- **Modelo local ejecutado por el agente:** `qwen2.5-coder:3b` (1.9 GB, Ollama `0.40.19`) en `http://127.0.0.1:11434`.
- **Respaldo reproducible sin red/Ollama:** `--modo replay` reproduce exactamente las respuestas reales capturadas en `logs/ollama_respuestas_reales.json`.
- **Regla de aislamiento:** El `EjecutorAislado` corre en subproceso `python -I`, sin credenciales y con sockets de red bloqueados (`PermissionError`).

---

## 2. Semaforo de Uso de IA

| ID | Actividad / Uso | Herramienta / Modelo | Semaforo | Verificacion determinista / Control humano |
| :--- | :--- | :--- | :--- | :--- |
| **IA-01** | Generacion de hipotesis, casos enteros y hallazgos en Iteracion 1 e Iteracion 2 | Ollama local (`qwen2.5-coder:3b`, `temperature=0.1`, `seed=2027/2028`) | **AMBAR** | Cada salida fue parseada en JSON y evaluada por `EvaluadorDeterminista` y 3 validadores independientes (`logs/auditoria.jsonl`). |
| **IA-02** | Asistencia en estructuracion del codigo (`agent/`, `validators/`, `mutants/`, `tests/`, `experiments/`) | Asistente de codigo en sesion local | **VERDE** | Todo el codigo fue inspeccionado, verificado por AST (0 variables de 1 letra, 0 comentarios) y validado con `pytest` (29/29 PASS). |
| **IA-03** | Afirmacion no verificable del generador (`H_I1_6`: `complejidad_universal_sin_modelo` = `O(n log n)`) | Ollama local (`qwen2.5-coder:3b`) | **AMBAR** | Marcada como `SIN_EVIDENCIA` por carecer de oraculo determinista en el evaluador (`logs/auditoria.jsonl` linea 38). |
| **IA-04** | Afirmacion falsa del generador (`H_I2_2`: `heapsort.estabilidad_relativa = true`) | Ollama local (`qwen2.5-coder:3b`) | **ROJO (Rechazada)** | Refutada deterministamente con contraejemplo reproducible (`logs/auditoria.jsonl` linea 125). |
| **IA-05** | Juicio humano, limites experimentales y decision de parada | Equipo 1 (humanos) | **VERDE** | Redactado y asumido integramente por el equipo; nunca delegado a IA. |

---

## 3. Caso Real Documentado: Afirmacion Falsa y Afirmacion No Verificable Rechazadas por el Sistema

> **Garantia de integridad:** Las respuestas siguientes fueron generadas en vivo por `qwen2.5-coder:3b` el `2026-11-29` durante la corrida `--modo ollama --semilla 2026` y guardadas sin alteracion en `logs/ollama_respuestas_reales.json`.

### Caso A (Rechazo con contraejemplo determinista — Iteracion 2, `H_I2_2`)
* **Prompt enviado a `qwen2.5-coder:3b` (`seed=2028`, `temperature=0.1`):**
  > *"Contexto: Esta es la iteracion 2. En la iteracion previa quedaron sin detectar estos mutantes (Falsos Negativos): ['M2_heapsort_comparacion_hijo_derecho', 'M3_topk_tamano_heap_fijo']. Propone casos de frontera, topologias de heap y vectores adversos para detectarlos."* (solicitando evaluar `estabilidad_relativa` `true/false` para `heapsort` y `quicksort`).
* **Respuesta real del LLM (`logs/ollama_respuestas_reales.json`, objeto `iteracion: 2`):**
  ```json
  {
    "propiedad": "estabilidad_relativa",
    "algoritmo": "heapsort",
    "valor_esperado": "true",
    "justificacion": "Heapsort es estable en términos de la relación entre elementos iguales."
  }
  ```
* **Veredicto del `EvaluadorDeterminista` (`RECHAZADA`):**
  * El evaluador ejecuto `heapsort` con la clave `lambda elemento: elemento[0]` sobre la secuencia de pares `(clave, indice_original)`:
    `entrada_pares = [(2, 0), (1, 1), (2, 2), (1, 3), (3, 4), (2, 5)]`
  * Salida observada:
    `salida_pares = [(1, 1), (1, 3), (2, 2), (2, 0), (2, 5), (3, 4)]`
  * Para la clave `2`, los indices originales quedaron en orden `[2, 0, 5]` en lugar de `[0, 2, 5]`.
  * **Evidencia en disco:** `logs/auditoria.jsonl` (linea 125) y `logs/matriz_deteccion.json` (`H_I2_2`).
  * **Nota critica adicional sobre la Iteracion 1 (`H_I1_1`):** en la Iteracion 1, aunque `valor_esperado` fue `"true"`, el LLM redacto en prosa *"Heapsort ordena los elementos en un orden específico y no permite duplicados"*, lo cual tambien es conceptualmente falso porque Heapsort preserva duplicados (multiconjunto).

### Caso B (Rechazo como `SIN_EVIDENCIA` — Iteracion 1, `H_I1_6`)
* **Respuesta real del LLM (`logs/ollama_respuestas_reales.json`, objeto `iteracion: 1`):**
  ```json
  {
    "propiedad": "complejidad_universal_sin_modelo",
    "algoritmo": "heapsort",
    "valor_esperado": "O(n log n)",
    "justificacion": "Heapsort tiene una complejidad de tiempo O(n log n)."
  }
  ```
* **Veredicto del `EvaluadorDeterminista` (`SIN_EVIDENCIA`):**
  * Ninguna medicion finita ni validador de salida por si solo demuestra una cota asintotica universal sin modelo de costos formal; por lo tanto, el evaluador rechaza aceptarla como evidencia automatica (`logs/auditoria.jsonl` linea 38).

### Como reproducir este rechazo
```powershell
.\.venv\Scripts\python.exe -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026
```
*(O en vivo contra Ollama local con `--modo ollama`).*
