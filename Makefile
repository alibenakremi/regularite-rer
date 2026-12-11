# Commandes du projet. Sous Windows sans make : lancer directement les commandes `python -m ...`.
PYTHON ?= python

.PHONY: all install donnees figures resultats test lint dashboard

all: install donnees resultats test

install:  ## installe le projet et les outils de développement
	$(PYTHON) -m pip install -e ".[dev]"

donnees:  ## télécharge, nettoie, valide, charge la base et dessine les figures
	$(PYTHON) -m src.main

figures:  ## redessine les figures dans figures/
	$(PYTHON) -m src.figures

resultats:  ## recalcule tous les chiffres (JSON sur la sortie standard)
	$(PYTHON) -m src.resultats

test:  ## tests et contrôle de style
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m pytest

lint:  ## corrige le style automatiquement
	$(PYTHON) -m ruff check --fix .
	$(PYTHON) -m ruff format .

dashboard:  ## ouvre le tableau de bord (après `make donnees`)
	$(PYTHON) -m streamlit run src/dashboard.py
