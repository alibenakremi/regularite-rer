"""Collecte du calendrier : vacances scolaires (Zone C, Paris) et jours fériés.

Sources :
- Calendrier scolaire (data.education.gouv.fr, Licence Ouverte 2.0). Ne remonte qu'à l'année
  scolaire 2017-2018 : avant, les vacances ne sont pas connues par ce jeu.
- Jours fériés de métropole (calendrier.api.gouv.fr), un fichier par année.

Usage : python -m src.collecte.calendrier [--force]
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from src import config
from src.collecte.utils import configurer_journal, telecharger

URL_VACANCES = (
    "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/"
    "fr-en-calendrier-scolaire/exports/csv"
    "?where=location%3D%27Paris%27"
    "&select=description,start_date,end_date,zones,annee_scolaire,location"
)
URL_FERIES = "https://calendrier.api.gouv.fr/jours-feries/metropole/{annee}.json"
PREMIERE_ANNEE = 2013
TRENTE_JOURS_S = 30 * 24 * 3600

FICHIER_VACANCES = config.RAW_DIR / "vacances_scolaires_paris.csv"
DOSSIER_FERIES = config.RAW_DIR / "jours_feries"


def collecter(
    force: bool = False,
    dossier: Path = config.RAW_DIR,
    derniere_annee: int | None = None,
) -> list[Path]:
    """Télécharge les vacances (renouvelées tous les 30 jours) et un fichier de fériés par année."""
    derniere_annee = derniere_annee or date.today().year
    chemins = [
        telecharger(
            URL_VACANCES,
            dossier / FICHIER_VACANCES.name,
            force=force,
            age_max_s=TRENTE_JOURS_S,
        )
    ]
    for annee in range(PREMIERE_ANNEE, derniere_annee + 1):
        chemins.append(
            telecharger(
                URL_FERIES.format(annee=annee),
                dossier / "jours_feries" / f"{annee}.json",
                force=force,
            )
        )
    return chemins


def main() -> None:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--force", action="store_true", help="retélécharge même si présent")
    arguments = parseur.parse_args()
    configurer_journal()
    collecter(force=arguments.force)


if __name__ == "__main__":
    main()
