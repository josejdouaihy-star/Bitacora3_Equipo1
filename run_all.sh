#!/usr/bin/env bash
set -euo pipefail

if [ -x ".venv/Scripts/python.exe" ]; then
  PY_BIN=".venv/Scripts/python.exe"
elif [ -x ".venv/bin/python" ]; then
  PY_BIN=".venv/bin/python"
else
  echo "=== [0/3] Creando entorno virtual .venv e instalando dependencias ==="
  python -m venv .venv || python3 -m venv .venv
  if [ -x ".venv/Scripts/python.exe" ]; then
    PY_BIN=".venv/Scripts/python.exe"
  else
    PY_BIN=".venv/bin/python"
  fi
  "$PY_BIN" -m pip install -r requirements.txt
fi

if ! "$PY_BIN" -c "import pytest, hypothesis, matplotlib, numpy, fastapi, uvicorn, reportlab, httpx, python_multipart" 2>/dev/null; then
  "$PY_BIN" -m pip install --force-reinstall -r requirements.txt
fi

echo "=== [1/3] Ejecutando suite pytest, Hypothesis, negativas y diferenciales ==="
"$PY_BIN" -m pytest -v

echo "=== [2/3] Ejecutando Agente de Auditoria Algoritmica (replay determinista) ==="
"$PY_BIN" -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026

echo "=== [3/3] Ejecutando experimentos reproducibles (mediana e IQR) ==="
"$PY_BIN" experiments/ejecutar_experimentos.py --modo preliminar --semilla 2026
