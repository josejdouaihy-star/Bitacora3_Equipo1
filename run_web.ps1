$ErrorActionPreference = "Stop"

$PythonVenv = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $PythonVenv)) {
    Write-Host "=== Creando entorno virtual .venv e instalando dependencias ==="
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $PythonVenv -m pip install --upgrade pip
    & $PythonVenv -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

& $PythonVenv -c "import fastapi, uvicorn, reportlab, httpx, python_multipart" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "=== Instalando dependencias de API y reportes en .venv ==="
    & $PythonVenv -m pip install --force-reinstall -r requirements.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "=============================================================================="
Write-Host "  Centro de Computo COMPUDOR · Pantalla Web y Swagger UI"
Write-Host "  Panel COMPUDOR : http://127.0.0.1:8000/"
Write-Host "  Portal DEMO    : http://127.0.0.1:8000/cliente-compudor"
Write-Host "  Swagger API    : http://127.0.0.1:8000/docs"
Write-Host "  Presiona Ctrl+C para detener el servidor."
Write-Host "=============================================================================="

& $PythonVenv -m api.servidor --host 127.0.0.1 --puerto 8000
