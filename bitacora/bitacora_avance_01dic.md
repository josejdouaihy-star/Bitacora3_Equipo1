# Bitacora de Avance — Producto 1 (Martes 1 de diciembre de 2026)

## 1. Ficha Tecnica y Trazabilidad
- **Identificador de bitacora:** `BIT-G1-2026-12-01-V0.1`
- **Equipo:** Equipo 1 · Linea de Ordenamiento (SIDOR)
- **Algoritmos y versiones auditadas:**
  - Nucleo profundo: `heapsort` (`max_heapify` iterativo + `build_max_heap`), `top_k` (`Theta(n + k log n)`) en `algorithms/heapsort.py`; `quicksort` aleatorizado con particion ternaria de 3 vias (`particionar_3v`) en `algorithms/quicksort.py`.
  - Contraste experimental: `quicksort_lomuto` en `algorithms/quicksort_lomuto.py`.
  - Dominio: `EventoSidor` con clave `(criticidad, -marca_tiempo, -identificador)` en `algorithms/eventos_sidor.py`.
- **Repositorio / etiqueta objetivo:** `https://github.com/josejdouaihy-star/Bitacora3_Equipo1` · rama `main` · etiqueta `v0.1-parte1`.
- **Python y dependencias fijadas (`requirements.txt`):** Python `3.12.16 (CPython)`, `pytest==9.2.0`, `hypothesis==6.150.3` (Python puro `py3-none-any`), `matplotlib==3.11.2`, `numpy==2.5.5`.
- **Sistema Operativo y Hardware:** Windows 11 (AMD64), CPU `Intel64 Family 6 Model 186 Stepping 2, GenuineIntel` (13th Gen Intel Core i5-13420H), GPU NVIDIA GeForce RTX 3050 6GB Laptop GPU, Ollama `0.40.19` con `qwen2.5-coder:3b`.
- **Semillas fijadas:** `2026` (pruebas, experimentos, generador SIDOR y Quicksort; Ollama `seed=2027` en Iteracion 1 y `2028` en Iteracion 2).

---

## 2. Hipotesis Formuladas
1. **H1 (Correccion estructural del nucleo):** `heapsort` y `quicksort` preservan el multiconjunto original y el orden total para la clave SIDOR, y `top_k` cumple el certificado lineal de corte (`maximo excluido <= minimo incluido`).
2. **H2 (Deteccion iterativa de mutantes sutiles):** Los casos base de la iteracion 1 (vacio, unitario, secuencia ordenada pequena y `k=1`) mas los casos que propone el LLM no bastan para cazar todos los mutantes sutiles; en particular el limite de heap en extraccion parcial (`M3`, `top_k`). Una segunda iteracion con casos adversos dirigidos reducira `FN` de `> 0` a `0`.
3. **H3 (Contraste experimental — Localidad, peor caso y duplicados):** En `inundacion_repetidos`, `quicksort_3v` exhibe crecimiento lineal `Theta(n)` frente a `heapsort`, mientras `quicksort_lomuto` se degrada cuadraticamente `O(n^2)` en listas ordenadas e inversas; `top_k_10` supera en velocidad al ordenamiento completo en `rafaga_sidor`.

---

## 3. Comandos Exactos de Reproduccion
```powershell
.\run_all.bat
```
*(Equivalente en PowerShell sin politica restrictiva: `powershell -ExecutionPolicy Bypass -File .\run_all.ps1`)*
Equivalente paso a paso:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m agent.orquestador --modo ollama --max-iteraciones 3 --semilla 2026
.\.venv\Scripts\python.exe -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026
.\.venv\Scripts\python.exe -m experiments.ejecutar_experimentos --modo preliminar --semilla 2026
```

---

## 4. Ciclo del Agente y Matriz de Deteccion (Iteracion 1 vs Iteracion 2)

- **Criterio de parada declarado:** `iteraciones >= 2` AND `FN == 0` AND `FP == 0` (con tope `max_iteraciones = 3`).
- **Trazabilidad completa:** `logs/auditoria.jsonl`, `logs/matriz_deteccion.json` y `logs/ollama_respuestas_reales.json`.

| Iteracion | Modo / Modelo | Casos | VP | FP | FN | VN | Mutantes no detectados (FN) | Hipotesis (Acep / Rech / SinEv) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **1** | `ollama` / `replay` (`qwen2.5-coder:3b`) | 13 | 5 | 0 | 1 | 3 | `M3_topk_tamano_heap_fijo` | 5 / 0 / 1 |
| **2** | `ollama` / `replay` (`qwen2.5-coder:3b`) | 29 | 6 | 0 | 0 | 3 | Ninguno (`[]`) | 3 / 1 / 0 |

### Detalle del Banco de 6 Mutantes
| Mutante | Algoritmo | Tipo de error | Estado I1 -> I2 | Validador / Caso detector principal |
| :--- | :--- | :--- | :---: | :--- |
| `M1_heapsort_frontera_bucle` | `heapsort` | Sutil de frontera (`range(..., 1, -1)`) | VP -> VP | `ValidadorOrdenYMulticonjunto` (`I1_ordenado_3_heap`) |
| `M2_heapsort_comparacion_hijo_derecho` | `heapsort` | Sutil de condicion (`indice_actual` vs `indice_mayor`) | VP -> VP | `ValidadorOrdenYMulticonjunto` (`LLM_I1_heap_3`: `[5, 3, 8, 1, 2]` en I1; `I2_heap_izq_mayor_der` en I2) |
| `M3_topk_tamano_heap_fijo` | `top_k` | Sutil de indice (`tamano_arreglo` fijo) | **FN -> VP** | `ValidadorHeapYTopK` (`I2_topk_corte_multiple`, `k=4`) |
| `M4_quicksort_particion_frontera_estricta` | `quicksort` | Sutil de condicion de bucle (`<` vs `<=`) | VP -> VP | `ValidadorOrdenYMulticonjunto` (`I1_ordenado_3_qs`) |
| `M5_quicksort_avance_zona_derecha` | `quicksort` | Sutil de puntero (salta evaluacion tras swap) | VP -> VP | `ValidadorOrdenYMulticonjunto` (`I1_ordenado_3_qs`) |
| `M6_quicksort_frontera_recursiva_desplazada` | `quicksort` | Error de frontera recursiva (`frontera_mayor + 2`) | VP -> VP | `ValidadorOrdenYMulticonjunto` (`I1_ordenado_3_qs`) |

---

## 5. Matriz Minima de Cobertura de Pruebas (7 Tipos)

| Tipo | Registro minimo (evidencia en `tests/` y `validators/`) |
| :--- | :--- |
| **Caso normal** | `tests/test_propiedades.py::test_caso_normal_enteros_y_sidor`: lista mixta y lote SIDOR `n=500` con `top_k` verificados por `ValidadorOrdenYMulticonjunto` y `ValidadorHeapYTopK`. |
| **Caso limite** | `tests/test_propiedades.py::test_caso_limite_pares_y_top_k_bordes`: pares `[2, 1]`, `[1, 2]`, `[7, 7]` y `top_k` con `k=0`, `k=n`, `k>n`. |
| **Entrada vacia/minima** | `tests/test_propiedades.py::test_entrada_vacia_y_minima`: `[]` y `[42]` en `heapsort`, `quicksort` y `top_k` sin error de indice ni recursion infinita. |
| **Entrada invalida** | `tests/test_propiedades.py::test_entradas_invalidas_rechazadas`: `k < 0` (`ValueError`), `k=True`, `None`, string y lista heterogenea (`TypeError`); ademas **>= 4 pruebas negativas por validador** en `tests/test_validadores.py` (12 pruebas negativas totales). |
| **Caso adverso** | `tests/test_propiedades.py::test_casos_adversos_ordenado_inverso_e_inundacion`: `[0..499]`, `[499..0]`, inundacion `[940]*2000` y rafaga SIDOR. |
| **Mutante sutil** | `M2_heapsort_comparacion_hijo_derecho` y `M3_topk_tamano_heap_fijo` en `mutants/banco_mutantes.py`, verificados por `tests/test_agente_y_mutantes.py::test_todos_los_mutantes_son_detectados_por_evaluador`. |
| **Diferencial** | `tests/test_diferencial.py`: comparacion contra `sorted()` y `heapq.nlargest()` en enteros y lotes SIDOR (`n=1000`, `n=5000`); condicion: orden total determinista sin `NaN`. |

---

## 6. Estudio Experimental Preliminar (Mediana e IQR)

- **Familias:** `aleatoria_uniforme`, `ordenada_ascendente`, `ordenada_inversa`, `inundacion_repetidos`, `rafaga_sidor`.
- **Tamanos:** `[500, 1000, 2500, 5000]` (para `quicksort_lomuto` en familias cuadraticas se acota a `[250, 500, 1000, 1500]` por seguridad de pila y tiempo).
- **Repeticiones:** `7` por configuracion (`gc.collect()` + `gc.disable()` + `time.perf_counter()`).
- **Ambiente de la medicion vigente** (`experiments/resumen_experimentos.json`): Windows 11 (AMD64), procesador `Intel64 Family 6 Model 186 Stepping 2` (Intel Core i5-13420H), CPython `3.12.16`, `numpy 2.5.5`, `matplotlib 3.11.2`.
- **Datos crudos:** `experiments/datos_crudos.csv`, resumen en `experiments/resumen_experimentos.json` y grafica en `experiments/graficas/comparativa_familias.png`.

### Hallazgos Medidos Destacados (Mediana ± IQR en ms)
| Familia | Tamano (`n`) | `heapsort` (ms) | `quicksort_3v` (ms) | `quicksort_lomuto` (ms) | `top_k_10` (ms) | `sorted_timsort` (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `aleatoria_uniforme` | 5000 | 23.3415 (IQR 3.3250) | 14.7944 (IQR 7.8985) | 6.6644 (IQR 1.2613) | — | 0.5123 (IQR 0.0300) |
| `ordenada_ascendente` | 1500 / 5000 | 14.8278 (IQR 1.3775) | 15.4399 (IQR 1.4547) | **118.0958 (n=1500, IQR 2.0823)** | — | 0.0639 (IQR 0.0168) |
| `ordenada_inversa` | 1500 / 5000 | 12.5780 (IQR 2.5510) | 14.2131 (IQR 0.7332) | **118.5233 (n=1500, IQR 15.4414)** | — | 0.0526 (IQR 0.0103) |
| `inundacion_repetidos` | 1500 / 5000 | 10.2253 (IQR 1.1565) | **1.4584 (IQR 0.0877)** | **53.4840 (n=1500, IQR 11.8963)** | — | 0.3471 (IQR 0.2814) |
| `rafaga_sidor` | 5000 | 30.0773 (IQR 1.9989) | 21.5491 (IQR 0.6917) | — | **3.3700 (IQR 0.2406)** | 1.8268 (IQR 0.3989) |

---

## 7. Limitaciones, Decisiones Humanas y Nivel de IA

- **Limitaciones declaradas:**
  1. Las implementaciones propias estan escritas en Python puro, por lo que sus constantes de tiempo no compiten directamente contra `sorted()` (Timsort implementado en C), aunque si permiten comparar sus ordenes de crecimiento relativos.
  2. La medicion preliminar llega hasta `n=5000` (y `n=1500` en Lomuto adverso); una medicion hasta 5000 muestra tendencia empirica, pero **no** sustituye la demostracion formal de cotas asintoticas.
  3. El agente valida sobre un banco conocido de 6 mutantes: alcanzar `FN=0` demuestra cobertura sobre ese catalogo, no ausencia absoluta de cualquier otro bug no modelado (riesgo de sobreajuste a revisar en el Producto 2).
- **Nivel de IA y semaforo:** Nivel C (`qwen2.5-coder:3b` local en Ollama + asistente en desarrollo). Detalle completo y caso real rechazado (`H_I2_2` y `H_I1_6`) en `logs/registro_ia.md`.
- **Decisiones humanas y justificacion:**
  1. Mantener el nucleo `heapsort`, `top_k` y `quicksort` 3 vias alineado con la Bitacora 2 y usar `quicksort_lomuto` solo como control experimental de peor caso.
  2. Exigir validadores independientes sin `sorted()` en `ValidadorOrdenYMulticonjunto`, `ValidadorHeapYTopK` y `ValidadorParticionTernaria` para evitar validacion circular.
  3. Revisar y eliminar el filtro que descartaba listas desordenadas del LLM en la iteracion 1 (`agent/generador.py`, 29 de noviembre), permitiendo que la propuesta `[5, 3, 8, 1, 2]` aporte una deteccion real sobre `M2` desde la primera iteracion y dejando solo a `M3` como falso negativo natural para la iteracion 2.
  4. Configurar el comando unico por defecto con `--modo replay` para garantizar reproducibilidad inmediata desde clon limpio sin depender de que el evaluador tenga Ollama instalado o GPU libre.
