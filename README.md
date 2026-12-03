# Agente de Auditoria Algoritmica — Equipo 1 (Linea de Ordenamiento · SIDOR)

**Maestria en Tecnologias de la Informacion — UNEG**  
**Asignatura:** Analisis y Diseno de Algoritmos (Cohorte X · 2026-III)  
**Docente:** Profa. MSc. Ana Isabel Sosa London  
**Estado:** Prototipo Funcional (`v0.1-parte1`)  

---

## Alcance del Nucleo Auditado
- **Nucleo de auditoria profunda:**
  - `heapsort` (`max_heapify` iterativo, `build_max_heap` en `O(n)`) y `top_k` (`Theta(n + k log n)`) para el Tablero Gerencial (`S1`).
  - `quicksort` aleatorizado con particion ternaria de Dijkstra (`particionar_3v`) y acotamiento de pila a `O(log n)` para el Reporte de Turno (`S2`).
- **Algoritmo de contraste experimental:** `quicksort_lomuto` (pivote determinista final) para evidenciar empiricamente el peor caso cuadratico `O(n^2)` en secuencias preordenadas e inundaciones de repetidos.
- **Clave determinista SIDOR:** `(criticidad, -marca_tiempo, -identificador)`.

---

## Arquitectura del Agente

| Componente | Modulo | Responsabilidad |
| :--- | :--- | :--- |
| **Generador** | `agent/generador.py` | Propone hipotesis, casos limite/adversos y hallazgos usando Ollama local (`qwen2.5-coder:3b`), `replay` reproducible o modo programatico. |
| **Ejecutor** | `agent/ejecutor.py`, `agent/trabajador_aislado.py` | Ejecuta algoritmos y mutantes en subproceso Python aislado (`-I`), entorno saneado sin credenciales, directorio temporal y bloqueo de sockets de red. |
| **Evaluador** | `agent/evaluador.py`, `validators/` | Verifica salidas e hipotesis con 3 validadores deterministas independientes y pruebas diferenciales (`sorted()`, `heapq.nlargest()`). Clasifica `VP`, `FP`, `FN`, `VN`. |
| **Registro** | `agent/registro.py`, `logs/` | Registra cada ciclo `proponer -> ejecutar -> verificar -> corregir` en `logs/auditoria.jsonl`, matriz en `logs/matriz_deteccion.json` y trazabilidad de IA en `logs/registro_ia.md`. |
| **Juicio humano** | `bitacora/`, `report/` | Interpretacion de resultados, limites, analisis critico y decisiones del equipo. |

---

## Nivel de IA Declarado y Aislamiento

- **Nivel de disponibilidad de IA:** **Nivel C (IA local + asistente de desarrollo)** — ejecucion local mediante **Ollama** (`qwen2.5-coder:3b`) en `http://127.0.0.1:11434` (sin envio de datos a la nube durante la ejecucion del agente) con respaldo reproducible (`--modo replay`) para clon limpio.
- **Entorno aislado del Ejecutor:** subproceso `python -I`, variables de entorno minimas (sin secretos/tokens), `cwd` temporal descartable, timeout estricto (8 s) y bloqueo activo de `socket` y `urllib.request`.

---

## Instalacion y Comando Unico (Desde Clon Limpio)

### Requisitos previos
- Python 3.12+ (en `PATH`). **Importante:** no copiar la carpeta `.venv` entre computadoras; los scripts crean `.venv` automaticamente con el Python local de cada equipo.
- *(Opcional para modo LLM en vivo)* Ollama local con `qwen2.5-coder:3b` (`ollama pull qwen2.5-coder:3b`). El comando unico usa `--modo replay` por defecto para correr 100% reproducible sin depender de Ollama ni internet.

### Comando unico desde clon limpio (crea `.venv`, instala dependencias, prueba, ejecuta agente y grafica)
- **Windows (sin bloqueo de politicas de PowerShell — Recomendado):**
  ```powershell
  .\run_all.bat
  ```
  *(O directamente en PowerShell con bypass de politica de ejecucion)*:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\run_all.ps1
  ```
- **Bash / Git Bash / Linux:**
  ```bash
  ./run_all.sh
  ```
- **Make:**
  ```bash
  make all
  ```

### Instalacion manual (si deseas correr comandos sueltos)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Comandos individuales utiles
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m agent.orquestador --modo ollama --semilla 2026
.\.venv\Scripts\python.exe -m agent.orquestador --modo replay --semilla 2026
.\.venv\Scripts\python.exe -m experiments.ejecutar_experimentos --modo preliminar --semilla 2026
```

### Pantalla Corporativa SIDOR, Portal Cliente DEMO y Swagger API (`/docs`)
Para levantar el servidor web con el tablero en vivo de alertas aleatorias, ejecucion de auditoria (`Qwen 2.5` con respaldo automatico programatico), comparativa de tiempos, descarga de informes (`PDF`/`CSV`/`JSON`), portal de prueba cliente y documentacion interactiva Swagger:

- **Windows (Recomendado — doble clic o terminal, sin bloqueo de ExecutionPolicy):**
  ```powershell
  .\run_web.bat
  ```
- **PowerShell directo:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\run_web.ps1
  ```
- **Make:**
  ```powershell
  make web
  ```
- **Python directo (si ya existe `.venv`):**
  ```powershell
  .\.venv\Scripts\python.exe -m api.servidor --host 127.0.0.1 --puerto 8000
  ```

Una vez iniciado el servidor, abre en tu navegador:
- **Pantalla Principal (Centro de Computo SIDOR):** `http://127.0.0.1:8000/`
- **Portal Cliente SIDOR - DEMO (prueba de integracion API + CSV + Inspector cURL):** `http://127.0.0.1:8000/cliente-sidor`
- **Documentacion Interactiva Swagger UI (OpenAPI):** `http://127.0.0.1:8000/docs`

---

## Estructura del Repositorio

- `algorithms/` — Implementaciones correctas (`eventos_sidor.py`, `heapsort.py`, `quicksort.py`, `quicksort_lomuto.py`).
- `validators/` — 3 validadores deterministas y certificados (`ValidadorOrdenYMulticonjunto`, `ValidadorHeapYTopK`, `ValidadorParticionTernaria`).
- `mutants/` — Banco de 6 mutantes sembrados (`M1` a `M6`, incluyendo errores sutiles de frontera, condicion, indice y puntero).
- `agent/` — Generador (`ollama`/`replay`/`programatico`/`auto`), Ejecutor aislado, Evaluador determinista, Registro JSONL y Orquestador.
- `api/` — API REST FastAPI, Swagger `/docs`, simulador dinamico de alertas y generador de informes descargables (`PDF`, `CSV`, `JSON`).
- `web/` — Pantalla web operativa con logo oficial de SIDOR (`index.html`), portal cliente demo (`cliente_sidor.html`), tableros S1/S2 y graficas en tiempo real.
- `tests/` — Pruebas `pytest`, `Hypothesis`, >= 4 pruebas negativas por validador, aislamiento, diferenciales y pruebas de API/Swagger.
- `experiments/` — Scripts reproducibles, `datos_crudos.csv`, `resumen_experimentos.json` y `graficas/`.
- `logs/` — Bitacora JSONL (`auditoria.jsonl`), `matriz_deteccion.json`, respuestas reales de Ollama y `registro_ia.md`.
- `bitacora/` — Avance del martes 1 de diciembre (`bitacora_avance_01dic.md`).
- `report/` — Carpeta reservada (vacia en `v0.1-parte1`) para el informe final PDF de la entrega `v1.0-final` (viernes 4 de diciembre).
