#!/usr/bin/env bash
set -euo pipefail

if [ -x ".venv/Scripts/python.exe" ]; then
  PY_BIN=".venv/Scripts/python.exe"
elif [ -x ".venv/bin/python" ]; then
  PY_BIN=".venv/bin/python"
else
  PY_BIN="python"
fi

echo "=== [1/3] Ejecutando suite pytest, Hypothesis, negativas y diferenciales ==="
"$PY_BIN" -m pytest -v

echo "=== [2/3] Ejecutando Agente de Auditoria Algoritmica (replay determinista) ==="
"$PY_BIN" -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026

echo "=== [3/3] Ejecutando experimentos reproducibles (mediana e IQR) ==="
"$PY_BIN" experiments/ejecutar_experimentos.py --modo preliminar --semilla 2026
