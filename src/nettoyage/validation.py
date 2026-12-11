"""Contrôles automatiques de la table propre. Toute anomalie lève une exception."""

from __future__ import annotations

import pandas as pd

from src import config
from src.nettoyage.regularite import BORNES_TAUX

# Mois absents de la source, connus et documentés dans docs/nettoyage.md.
TROUS_CONNUS = frozenset(pd.to_datetime(["2019-12-01", "2020-01-01", "2020-04-01", "2020-05-01"]))
COLONNES = ("mois", "ligne", "taux_ponctualite", "voyageurs_a_l_heure_pour_un_en_retard")


class ErreurValidation(ValueError):
    """Les données ne respectent pas les règles attendues."""


def mois_manquants(mois: pd.Series) -> set[pd.Timestamp]:
    """Mois absents entre le premier et le dernier mois de la série."""
    attendus = pd.date_range(mois.min(), mois.max(), freq="MS")
    return set(attendus) - set(mois)


def problemes(df: pd.DataFrame) -> list[str]:
    """Retourne la liste de toutes les anomalies (vide si tout va bien)."""
    absentes = [c for c in COLONNES if c not in df.columns]
    if absentes:
        return [f"colonnes absentes : {absentes}"]
    if df.empty:
        return ["table vide"]
    if not pd.api.types.is_datetime64_any_dtype(df["mois"]):
        return ["la colonne mois n'est pas de type date"]
    if not pd.api.types.is_numeric_dtype(df["taux_ponctualite"]):
        return ["la colonne taux_ponctualite n'est pas numérique"]

    erreurs = []
    if df[["mois", "ligne", "taux_ponctualite"]].isna().any().any():
        erreurs.append("valeurs manquantes dans mois, ligne ou taux_ponctualite")
    hors = ~df["taux_ponctualite"].dropna().between(*BORNES_TAUX)
    if hors.any():
        erreurs.append(f"{int(hors.sum())} taux hors de {BORNES_TAUX}")
    doublons = int(df.duplicated(["mois", "ligne"]).sum())
    if doublons:
        erreurs.append(f"{doublons} doublons (mois, ligne)")
    if set(df["ligne"]) != set(config.LIGNES):
        erreurs.append(f"lignes présentes {sorted(set(df['ligne']))}, attendues {config.LIGNES}")

    for ligne, groupe in df.groupby("ligne"):
        nouveaux = mois_manquants(groupe["mois"]) - TROUS_CONNUS
        if nouveaux:
            liste = ", ".join(sorted(m.strftime("%Y-%m") for m in nouveaux))
            erreurs.append(f"ligne {ligne} : mois manquants non documentés : {liste}")
    if df.groupby("ligne")["mois"].max().nunique() > 1:
        erreurs.append("les lignes ne s'arrêtent pas au même mois")
    return erreurs


def valider(df: pd.DataFrame) -> None:
    """Lève ErreurValidation avec toutes les anomalies trouvées."""
    erreurs = problemes(df)
    if erreurs:
        raise ErreurValidation("Validation échouée :\n- " + "\n- ".join(erreurs))


def problemes_meteo(df: pd.DataFrame, part_vent_manquant_max: float = 0.02) -> list[str]:
    """Anomalies de la météo quotidienne : doublons, jours manquants, incohérences, trous."""
    colonnes = ("jour", "pluie_mm", "tmin", "tmax", "tmoy", "vent_moy_ms", "vent_max_ms")
    absentes = [c for c in colonnes if c not in df.columns]
    if absentes:
        return [f"colonnes absentes : {absentes}"]
    if df.empty:
        return ["table vide"]
    erreurs = []
    doublons = int(df["jour"].duplicated().sum())
    if doublons:
        erreurs.append(f"{doublons} jours en double")
    attendus = pd.date_range(df["jour"].min(), df["jour"].max(), freq="D")
    manquants = attendus.difference(pd.DatetimeIndex(df["jour"]))
    if len(manquants):
        erreurs.append(f"{len(manquants)} jours absents, dont {manquants[0]:%Y-%m-%d}")
    for colonne in ("pluie_mm", "tmin", "tmax"):
        vides = int(df[colonne].isna().sum())
        if vides:
            erreurs.append(f"{vides} valeurs manquantes dans {colonne}")
    incoherents = int((df["tmin"] > df["tmax"]).sum())
    if incoherents:
        erreurs.append(f"{incoherents} jours avec tmin > tmax")
    part_vent = df["vent_max_ms"].isna().mean()
    if part_vent > part_vent_manquant_max:
        erreurs.append(f"vent maximal manquant sur {part_vent:.1%} des jours")
    return erreurs


def valider_meteo(df: pd.DataFrame) -> None:
    """Lève ErreurValidation avec toutes les anomalies de la météo."""
    erreurs = problemes_meteo(df)
    if erreurs:
        raise ErreurValidation("Validation de la météo échouée :\n- " + "\n- ".join(erreurs))
