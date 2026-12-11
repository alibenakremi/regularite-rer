"""Nettoyage du calendrier : vacances scolaires et jours fériés."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.nettoyage.regularite import Etape

FUSEAU = "Europe/Paris"


def preparer_vacances(brut: pd.DataFrame) -> tuple[pd.DataFrame, list[Etape]]:
    """Périodes de vacances en jours locaux [debut, fin[ (la fin est le jour de reprise).

    - Ne garde que les « Vacances de/d' ... » : ni les ponts, ni les lignes « Début des ... ».
    - Convertit les horodatages UTC en dates de Paris.
    - Si une même période de départ a deux fins (vacances d'été, selon enseignants ou élèves),
      garde la plus tardive.
    """
    etapes = []
    est_vacances = brut["description"].str.match(r"^Vacances d", na=False)
    etapes.append(
        Etape("lignes qui ne sont pas des vacances supprimées", int((~est_vacances).sum()))
    )
    df = brut[est_vacances].copy()
    for source, cible in (("start_date", "debut"), ("end_date", "fin")):
        df[cible] = pd.to_datetime(df[source], utc=True).dt.tz_convert(FUSEAU).dt.tz_localize(None)
        df[cible] = df[cible].dt.normalize()
    avant = len(df)
    df = df.sort_values("fin").drop_duplicates(["description", "debut"], keep="last")
    etapes.append(Etape("périodes en double ou à deux fins fusionnées", avant - len(df)))
    propre = df[["description", "debut", "fin"]].sort_values("debut").reset_index(drop=True)
    return propre, etapes


def lire_feries(dossier: Path) -> pd.DataFrame:
    """Lit un fichier JSON {« AAAA-MM-JJ »: nom} par année et les rassemble."""
    lignes = []
    for fichier in sorted(dossier.glob("*.json")):
        for jour, nom in json.loads(fichier.read_text(encoding="utf-8")).items():
            lignes.append({"jour": pd.Timestamp(jour), "nom": nom})
    return pd.DataFrame(lignes, columns=["jour", "nom"]).sort_values("jour").reset_index(drop=True)
