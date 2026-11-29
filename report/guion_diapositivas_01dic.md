# Guion de Exposicion y Demo en Vivo — Producto 1 (Martes 1 de diciembre de 2026)

**Grupo 1 · Ordenamiento (SIDOR)**  
**Formato exigido:** 10 minutos de exposicion + 5 minutos de preguntas · **Maximo 5 diapositivas** · Orden de exposicion: **1.º (G1–G7)**

---

## Estructura de las 5 Diapositivas

### Diapositiva 1: Problema, Alcance y Nucleo (Puntos 1 y 3)
* **Caso industrial SIDOR:** Priorizacion de eventos criticos de planta en ventanas de 60 s con clave total determinista `(criticidad, -marca_tiempo, -identificador)`.
* **Nucleo auditado (auditoria profunda):**
  * `heapsort` + `top_k` (`Theta(n + k log n)`, Tablero Gerencial `S1`).
  * `quicksort` aleatorizado con particion ternaria de 3 vias (`particionar_3v`, Reporte `S2`).
* **Algoritmo de comparacion:** `quicksort_lomuto` (control experimental para demostrar la degradacion `O(n^2)`).
* **Validadores deterministas (que prueban y que NO):**
  * `ValidadorOrdenYMulticonjunto`: prueba monotonia y preservacion de frecuencias; **no** prueba complejidad temporal.
  * `ValidadorHeapYTopK`: prueba propiedad Max-Heap paso a paso y certificado lineal `O(n)` de corte `top_k`.
  * `ValidadorParticionTernaria`: prueba los 3 segmentos (`<`, `==`, `>`) y multiconjunto; **no** acota profundidad de pila por si solo.

### Diapositiva 2: Arquitectura del Agente y Nivel de IA (Punto 2)
* Diagrama de flujo:
  `Generador (Ollama qwen2.5-coder:3b local / replay) -> Ejecutor Aislado (python -I, sin red, sin credenciales) -> Evaluador Determinista (3 validadores + diferencial) -> Registro (JSONL + matriz) -> Juicio Humano`.
* **Ciclo con criterio de parada:** `proponer -> ejecutar -> verificar -> corregir`, se detiene cuando `iteraciones >= 2`, `FN == 0` y `FP == 0`.
* **Nivel de IA declarado:** Nivel C (Ollama local en RTX 3050 + asistente en desarrollo), con semaforo en `logs/registro_ia.md`.

### Diapositiva 3: Banco de Mutantes y Primera Matriz de Deteccion (Punto 5)
* Tabla de los 6 mutantes sembrados (`M1` a `M6`), destacando los errores sutiles de frontera (`M1`, `M4`), condicion (`M2`), indice (`M3`) y puntero (`M5`).
* Contraste **Iteracion 1 vs. Iteracion 2**: mostrar que en la Iteracion 1 los casos simples dejan mutantes sutiles como **Falsos Negativos (FN)** y en la Iteracion 2 el ciclo corrige la bateria logrando `VP=6, FP=0, FN=0, VN=3`.

### Diapositiva 4: Caso Real de Afirmacion Rechazada + Medicion Preliminar (Puntos 6 y 7)
* **Izquierda:** Caso real donde Ollama (`qwen2.5-coder:3b`) emitio una afirmacion falsa o no verificable y el Evaluador determinista la rechazo con evidencia reproducible en `logs/auditoria.jsonl` (prohibido fabricar errores).
* **Derecha:** Grafica `experiments/graficas/comparativa_familias.png` (mediana e IQR sobre 7 repeticiones, semilla `2026`) + **limites de interpretacion** (nuestras implementaciones son en Python puro, por lo que `sorted()` en C es mas rapido en constantes, y las mediciones preliminares hasta `n=5000` muestran la tendencia empirica pero no sustituyen demostracion asintotica).

### Diapositiva 5: Riesgos y Plan hacia el Viernes 4 de diciembre (Punto 8)
* **Riesgos identificados:** variabilidad termica/CPU en laptop al escalar a `n >= 20000`, dependencia de Ollama local en vivo (mitigada con `--modo replay`), y posible sobreajuste de pruebas al catalogo de mutantes conocido.
* **Plan miercoles–jueves:** ampliar experimentos (`--modo completo`), analisis critico vinculado a Unidad 5, consolidar bitacora final, informe PDF (<= 12 paginas) y video de respaldo (`v1.0-final`).

---

## Guion de Demo en Vivo (3 minutos exactos)

1. **(0:00 – 0:45) Mostrar repositorio y ejecutar el agente:**
   ```powershell
   .\.venv\Scripts\python.exe -m agent.orquestador --modo ollama --semilla 2026
   ```
   *(Respaldo sin red/contingencia: `--modo replay`)*
2. **(0:45 – 1:30) Mostrar evolucion del ciclo y matriz:**
   Senalar en consola la Iteracion 1 (mutantes que escapan como FN y afirmacion rechazada del LLM) y la Iteracion 2 (correccion de casos adversos que alcanza `VP=6, FN=0`).
3. **(1:30 – 2:15) Abrir log JSONL y rechazo de mutante:**
   Mostrar `logs/auditoria.jsonl` y ejecutar una prueba negativa de validador/mutante con `pytest`:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests/test_validadores.py tests/test_agente_y_mutantes.py -v
   ```
4. **(2:15 – 3:00) Abrir bitacora parcial y registro de IA:**
   Mostrar `bitacora/bitacora_avance_01dic.md` y `logs/registro_ia.md` con el semaforo y las decisiones humanas del equipo.
