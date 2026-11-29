.PHONY: run test eval install clean help

PYTHON ?= python
UVICORN ?= uvicorn

help:
	@echo "AI Game Master - Available commands:"
	@echo "  make run    - Launch the FastAPI server and web interface"
	@echo "  make test   - Run all pytest test suites"
	@echo "  make eval   - Execute the benchmark evaluation suite"
	@echo "  make install- Install required dependencies"
	@echo "  make clean  - Remove caches and temporary files"

run:
	$(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

test:
	$(PYTHON) -m pytest -v

eval:
	$(PYTHON) eval/run_eval.py

install:
	$(PYTHON) -m pip install -r requirements.txt

clean:
	rm -rf __pycache__ .pytest_cache app/**/__pycache__ tests/__pycache__
