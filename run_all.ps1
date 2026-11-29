$ErrorActionPreference = "Stop"

if (Test-Path ".venv\Scripts\python.exe") {
    $PythonBin = ".\.venv\Scripts\python.exe"
} else {
    $PythonBin = "python"
}

Write-Host "=== [1/3] Ejecutando suite pytest, Hypothesis, negativas y diferenciales ==="
& $PythonBin -m pytest -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== [2/3] Ejecutando Agente de Auditoria Algoritmica (replay determinista) ==="
& $PythonBin -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== [3/3] Ejecutando experimentos reproducibles (mediana e IQR) ==="
& $PythonBin -m experiments.ejecutar_experimentos --modo preliminar --semilla 2026
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
