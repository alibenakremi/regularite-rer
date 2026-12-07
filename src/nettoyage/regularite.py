"""Nettoyage de la ponctualité mensuelle Transilien / RER.

Chaque étape retourne le nombre de lignes qu'elle a touchées. Les décisions sont
consignées dans docs/nettoyage.md.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src import config

BORNES_TAUX = (0.0, 100.0)


@dataclass(frozen=True)
class Etape:
    nom: str
    lignes_touchees: int


def filtrer_lignes_etudiees(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Ne garde que les RER A et E (périmètre du projet)."""
    garde = (df["service"] == "RER") & (df["ligne"].isin(config.LIGNES))
    return df[garde].copy(), Etape("hors périmètre (autres lignes) supprimées", int((~garde).sum()))


def convertir_mois(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Convertit « AAAA-MM » en date du premier jour du mois. Échoue si un format est invalide."""
    out = df.copy()
    out["mois"] = pd.to_datetime(out["date_mois"], format="%Y-%m", errors="raise")
    return out.drop(columns="date_mois"), Etape("dates converties", len(out))


def supprimer_doublons(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Supprime les doublons exacts sur (mois, ligne)."""
    avant = len(df)
    out = df.drop_duplicates(subset=["mois", "ligne"], keep="first")
    return out, Etape("doublons (mois, ligne) supprimés", avant - len(out))


def supprimer_valeurs_manquantes(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Supprime les mois sans taux de ponctualité. Aucune imputation."""
    avant = len(df)
    out = df.dropna(subset=["taux_ponctualite"])
    return out, Etape("taux manquants supprimés", avant - len(out))


def supprimer_hors_bornes(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Supprime les taux hors de [0, 100] %."""
    bas, haut = BORNES_TAUX
    ok = df["taux_ponctualite"].between(bas, haut)
    return df[ok], Etape("taux hors [0, 100] supprimés", int((~ok).sum()))


def nettoyer(brut: pd.DataFrame) -> tuple[pd.DataFrame, list[Etape]]:
    """Enchaîne toutes les étapes. Retourne la table propre et le rapport par étape."""
    df, etapes = brut, []
    for fonction in (
        filtrer_lignes_etudiees,
        convertir_mois,
        supprimer_doublons,
        supprimer_valeurs_manquantes,
        supprimer_hors_bornes,
    ):
        df, etape = fonction(df)
        etapes.append(etape)
    propre = (
        df[["mois", "ligne", "taux_ponctualite", "voyageurs_a_l_heure_pour_un_en_retard"]]
        .sort_values(["ligne", "mois"])
        .reset_index(drop=True)
    )
    return propre, etapes
