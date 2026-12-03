"""Chemins et constantes partagés par tout le projet."""

from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

DATA_DIR = RACINE / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "regularite.duckdb"
SQL_DIR = RACINE / "sql"
FIGURES_DIR = RACINE / "figures"

LIGNES = ("A", "E")
