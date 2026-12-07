"""Outils partagés par les scripts de collecte : journalisation et téléchargement idempotent."""

from __future__ import annotations

import logging
from pathlib import Path

import requests

TIMEOUT_S = 60
CHUNK = 1024 * 256


def configurer_journal(niveau: int = logging.INFO) -> None:
    """Configure un journal lisible sur la sortie standard."""
    logging.basicConfig(
        level=niveau,
        format="%(asctime)s %(levelname)s %(name)s : %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def telecharger(url: str, destination: Path, force: bool = False) -> Path:
    """Télécharge `url` vers `destination`.

    Idempotent : si le fichier existe déjà et que `force` est faux, rien n'est téléchargé.
    Le fichier est d'abord écrit en `.part` puis renommé, pour ne jamais laisser un
    fichier tronqué sous le nom final en cas d'échec.
    """
    journal = logging.getLogger(__name__)
    if destination.exists() and not force:
        journal.info("Déjà présent, rien à faire : %s", destination)
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    partiel = destination.with_name(destination.name + ".part")
    journal.info("Téléchargement : %s", url)
    try:
        with requests.get(url, stream=True, timeout=TIMEOUT_S) as reponse:
            reponse.raise_for_status()
            with open(partiel, "wb") as fichier:
                for morceau in reponse.iter_content(chunk_size=CHUNK):
                    fichier.write(morceau)
        partiel.replace(destination)
    finally:
        partiel.unlink(missing_ok=True)

    journal.info("Écrit : %s (%d octets)", destination, destination.stat().st_size)
    return destination
