PYTHON ?= python
VENV_PY := .venv/Scripts/python.exe
PY_EXEC := $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(PYTHON))

.PHONY: all test agent agent-ollama experiments web

all: test agent experiments

test:
	$(PY_EXEC) -m pytest -v

agent:
	$(PY_EXEC) -m agent.orquestador --modo replay --max-iteraciones 3 --semilla 2026

agent-ollama:
	$(PY_EXEC) -m agent.orquestador --modo ollama --max-iteraciones 3 --semilla 2026

experiments:
	$(PY_EXEC) experiments/ejecutar_experimentos.py --modo preliminar --semilla 2026

web:
	$(PY_EXEC) -m api.servidor --host 127.0.0.1 --puerto 8000
