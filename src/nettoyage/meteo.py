"""Nettoyage des relevés quotidiens de Météo-France (station Paris-Montsouris)."""

from __future__ import annotations

import pandas as pd

from src.nettoyage.regularite import Etape

STATION = "75114001"  # PARIS-MONTSOURIS
PREMIER_JOUR = pd.Timestamp("2013-01-01")  # début de la série de ponctualité
COLONNES = {
    "AAAAMMJJ": "jour",
    "RR": "pluie_mm",
    "TN": "tmin",
    "TX": "tmax",
    "TM": "tmoy",
    "FFM": "vent_moy_ms",
    "FXY": "vent_max_ms",
}
BORNES = {
    "pluie_mm": (0.0, 400.0),
    "tmin": (-40.0, 50.0),
    "tmax": (-40.0, 55.0),
    "tmoy": (-40.0, 50.0),
    "vent_moy_ms": (0.0, 60.0),
    "vent_max_ms": (0.0, 90.0),
}


def filtrer_station_periode(brut: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Garde Paris-Montsouris depuis 2013 et renomme les colonnes."""
    jours = pd.to_datetime(brut["AAAAMMJJ"].astype(str), format="%Y%m%d", errors="raise")
    garde = (brut["NUM_POSTE"].astype(str) == STATION) & (jours >= PREMIER_JOUR)
    out = brut.loc[garde, ["AAAAMMJJ", *[c for c in COLONNES if c != "AAAAMMJJ"]]].copy()
    out["AAAAMMJJ"] = jours[garde]
    return out.rename(columns=COLONNES), Etape(
        "hors station ou avant 2013 supprimées", int((~garde).sum())
    )


def supprimer_doublons(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Un seul relevé par jour (le dernier lu, en cas de chevauchement de fichiers)."""
    avant = len(df)
    out = df.drop_duplicates("jour", keep="last")
    return out, Etape("jours en double supprimés", avant - len(out))


def invalider_hors_bornes(df: pd.DataFrame) -> tuple[pd.DataFrame, Etape]:
    """Remplace par une valeur manquante les mesures impossibles (le reste du jour est gardé)."""
    out = df.copy()
    touchees = 0
    for colonne, (bas, haut) in BORNES.items():
        mauvais = out[colonne].notna() & ~out[colonne].between(bas, haut)
        touchees += int(mauvais.sum())
        out.loc[mauvais, colonne] = float("nan")
    return out, Etape("mesures hors bornes mises à vide", touchees)


def nettoyer(brut: pd.DataFrame) -> tuple[pd.DataFrame, list[Etape]]:
    """Enchaîne les étapes. Retourne la table propre triée par jour et le rapport."""
    df, etapes = brut, []
    for fonction in (filtrer_station_periode, supprimer_doublons, invalider_hors_bornes):
        df, etape = fonction(df)
        etapes.append(etape)
    return df.sort_values("jour").reset_index(drop=True), etapes
