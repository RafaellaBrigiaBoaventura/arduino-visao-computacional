PORT ?= COM5
FQBN ?= arduino:avr:uno
SKETCH ?= led
PYTHON = .venv\Scripts\python.exe

.DEFAULT_GOAL := help

.PHONY: help setup boards compile upload run preview all cofre-compile cofre-upload cofre-run cofre-preview cofre-all

help:
	@echo Comandos disponiveis (LED por Gestos):
	@echo   make setup    - Cria o .venv e instala as dependencias Python
	@echo   make boards   - Lista os Arduinos conectados
	@echo   make compile  - Compila o sketch do Arduino (led)
	@echo   make upload   - Compila e envia o sketch (led) para o Arduino ($(PORT))
	@echo   make run      - Executa o reconhecimento de gestos ($(PORT))
	@echo   make preview  - Executa apenas a camera de gestos sem Arduino
	@echo   make all      - Faz upload (led) e inicia o reconhecimento de gestos
	@echo.
	@echo Comandos disponiveis (Cofre Facial):
	@echo   make cofre-compile - Compila o sketch cofre/cofre.ino
	@echo   make cofre-upload  - Compila e envia o sketch cofre para o Arduino ($(PORT))
	@echo   make cofre-run     - Executa o cofre com reconhecimento facial ($(PORT))
	@echo   make cofre-preview - Executa apenas a camera do cofre sem Arduino
	@echo   make cofre-all     - Faz upload do cofre e inicia o reconhecimento facial

setup:
	python -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

boards:
	arduino-cli board list

compile:
	arduino-cli compile --fqbn $(FQBN) $(SKETCH)

upload:
	arduino-cli compile --fqbn $(FQBN) --upload -p $(PORT) $(SKETCH)

run:
	$(PYTHON) gestos.py --port $(PORT)

preview:
	$(PYTHON) gestos.py --no-serial

all: upload run

cofre-compile:
	arduino-cli compile --fqbn $(FQBN) cofre

cofre-upload:
	arduino-cli compile --fqbn $(FQBN) --upload -p $(PORT) cofre

cofre-run:
	$(PYTHON) cofre.py --port $(PORT)

cofre-preview:
	$(PYTHON) cofre.py --no-serial

cofre-all: cofre-upload cofre-run
