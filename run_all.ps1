$ErrorActionPreference = "Stop"

$PythonVenv = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $PythonVenv)) {
    Write-Host "=== [0/3] Creando entorno virtual .venv e instalando dependencias ==="
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $PythonVenv -m pip install --upgrade pip
    & $PythonVenv -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

& $PythonVenv -c "import pytest, hypothesis, matplotlib, numpy, fastapi, uvicorn, reportlab, httpx, python_multipart" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "=== [0/3] Instalando/reparando dependencias en .venv ==="
    & $PythonVenv -m pip install --force-reinstall -r requirements.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "=== [1/3] Ejecutando suite pytest, Hypothesis, negativas y diferenciales ==="
& $PythonVenv -m pytest -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== [2/3] Ejecutando Agente de Auditoria Algoritmica (replay determinista) ==="
& $PythonVenv -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== [3/3] Ejecutando experimentos reproducibles (mediana e IQR) ==="
& $PythonVenv -m experiments.ejecutar_experimentos --modo preliminar --semilla 2026
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
