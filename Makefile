.DEFAULT_GOAL := render
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: markdown analyze render reproduce test
markdown:
	$(PYTHON) submission/empirical/scripts/compose.py

analyze:
	$(PYTHON) submission/run.py --analysis-only

render:
	$(PYTHON) submission/run.py --render-only

reproduce:
	$(PYTHON) submission/run.py

test:
	$(PYTHON) submission/empirical/scripts/validate.py
	$(PYTHON) -m pytest -q submission/tests
