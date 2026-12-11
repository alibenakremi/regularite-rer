"""Régénère tout le projet : collecte, base, nettoyage, validation et figures.

Usage : python -m src.main [--force]
"""

from __future__ import annotations

import argparse
import logging

from src import figures, stockage
from src.analyse import descriptif
from src.collecte import calendrier, frequentation, meteo, regularite_mensuelle
from src.collecte.utils import configurer_journal

journal = logging.getLogger(__name__)


def executer(force: bool = False) -> None:
    """Enchaîne les étapes du pipeline. `force` retélécharge les sources."""
    regularite_mensuelle.collecter(force=force)
    meteo.collecter(force=force)
    calendrier.collecter(force=force)
    frequentation.collecter(force=force)
    con = stockage.connecter()
    try:
        stockage.creer_schema(con)
        stockage.charger_regularite_mensuelle(con)
        stockage.construire_regularite_propre(con)
        stockage.charger_meteo(con)
        stockage.charger_calendrier(con)
        stockage.charger_frequentation(con)
        figures.generer(descriptif.charger_mensuel(con))
    finally:
        con.close()
    journal.info("Terminé.")


def main() -> None:
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--force", action="store_true", help="retélécharge les sources")
    arguments = parseur.parse_args()
    configurer_journal()
    executer(force=arguments.force)


if __name__ == "__main__":
    main()
