"""Collecte des données climatologiques quotidiennes de Météo-France (Paris, département 75).

Source : https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes
Licence Ouverte 2.0. Deux fichiers : l'historique jusqu'à fin 2024 et la période en cours,
qui est mise à jour chaque jour. La station retenue (Paris-Montsouris) est filtrée au nettoyage.

Usage : python -m src.collecte.meteo [--force]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src import config
from src.collecte.utils import configurer_journal, telecharger

BASE = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT/"
FICHIERS = {
    "meteo_75_historique.csv.gz": "Q_75_previous-1950-2024_RR-T-Vent.csv.gz",
    "meteo_75_en_cours.csv.gz": "Q_75_latest-2025-2026_RR-T-Vent.csv.gz",
}
UN_JOUR_S = 24 * 3600


def collecter(force: bool = False, dossier: Path = config.RAW_DIR) -> list[Path]:
    """Télécharge les deux fichiers ; celui de la période en cours est rafraîchi chaque jour."""
    chemins = []
    for local, distant in FICHIERS.items():
        age = UN_JOUR_S if "en_cours" in local else None
        chemins.append(telecharger(BASE + distant, dossier / local, force=force, age_max_s=age))
    return chemins


def main() -> None:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--force", action="store_true", help="retélécharge même si présent")
    arguments = parseur.parse_args()
    configurer_journal()
    collecter(force=arguments.force)


if __name__ == "__main__":
    main()
