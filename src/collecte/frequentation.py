"""Collecte de la fréquentation : validations sur le réseau ferré d'Île-de-France (2015-2025).

Sources (Île-de-France Mobilités, data.iledefrance-mobilites.fr) :
- « Historique des validations sur le réseau ferré » : un zip par année, validations par jour,
  par arrêt et par titre de transport ;
- « Arrêts et lignes associées » : référentiel qui relie chaque arrêt aux lignes qui le desservent.

Les validations ne portent pas de numéro de ligne : le lien avec le RER A ou E passe par ce
référentiel (voir docs/sources.md). Usage : python -m src.collecte.frequentation [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import requests

from src import config
from src.collecte.utils import TIMEOUT_S, configurer_journal, telecharger

journal = logging.getLogger(__name__)

API = "https://data.iledefrance-mobilites.fr/api/explore/v2.1/catalog/datasets/"
URL_HISTORIQUE = API + "histo-validations-reseau-ferre/records?limit=50&select=annee,reseau_ferre"
URL_REFERENTIEL = API + "arrets-lignes/exports/csv?use_labels=true"
DOSSIER = config.RAW_DIR / "validations"
FICHIER_REFERENTIEL = DOSSIER / "arrets_lignes.csv"
TRENTE_JOURS_S = 30 * 24 * 3600


def lister_annees() -> dict[int, str]:
    """Adresse du zip de chaque année, telle que publiée par IDFM."""
    reponse = requests.get(URL_HISTORIQUE, timeout=TIMEOUT_S)
    reponse.raise_for_status()
    return {
        int(ligne["annee"]): ligne["reseau_ferre"]["url"]
        for ligne in reponse.json()["results"]
        if ligne.get("reseau_ferre")
    }


def collecter(force: bool = False, dossier: Path = DOSSIER) -> list[Path]:
    """Télécharge un zip par année et le référentiel arrêts-lignes (renouvelé tous les 30 jours)."""
    chemins = [
        telecharger(
            URL_REFERENTIEL, dossier / FICHIER_REFERENTIEL.name, force, age_max_s=TRENTE_JOURS_S
        )
    ]
    for annee, url in sorted(lister_annees().items()):
        chemins.append(telecharger(url, dossier / f"data-rf-{annee}.zip", force))
    return chemins


def main() -> None:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--force", action="store_true", help="retélécharge même si présent")
    arguments = parseur.parse_args()
    configurer_journal()
    collecter(force=arguments.force)


if __name__ == "__main__":
    main()
