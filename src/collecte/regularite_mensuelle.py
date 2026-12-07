"""Collecte de la ponctualité mensuelle Transilien / RER (SNCF Voyageurs).

Source : https://www.data.gouv.fr/datasets/regularite-mensuelle-transilien
Licence ODbL. Voir docs/sources.md pour la couverture exacte.

Usage : python -m src.collecte.regularite_mensuelle [--force]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src import config
from src.collecte.utils import configurer_journal, telecharger

URL = (
    "https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/"
    "ponctualite-mensuelle-transilien/exports/csv?use_labels=true"
)
FICHIER = config.RAW_DIR / "regularite_mensuelle_transilien.csv"


def collecter(force: bool = False, destination: Path = FICHIER) -> Path:
    """Télécharge le CSV mensuel dans data/raw/ (sans le retélécharger s'il existe)."""
    return telecharger(URL, destination, force=force)


def main() -> None:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--force", action="store_true", help="retélécharge même si présent")
    arguments = parseur.parse_args()
    configurer_journal()
    collecter(force=arguments.force)


if __name__ == "__main__":
    main()
