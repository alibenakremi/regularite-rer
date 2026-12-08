"""Mois critiques : écarts robustes par rapport au niveau habituel du moment."""

from __future__ import annotations

import numpy as np
import pandas as pd

# 1,4826 rend l'écart absolu médian comparable à un écart-type pour des données normales.
FACTEUR_MAD = 1.4826


def scores_robustes(serie: pd.DataFrame, demi_fenetre: int = 12) -> pd.DataFrame:
    """Écart de chaque mois à la médiane des mois voisins, en unités robustes.

    La référence est la médiane des mois situés à moins de `demi_fenetre` mois (avant et après),
    pour ne pas confondre un mauvais mois avec une mauvaise période. La dispersion est l'écart
    absolu médian (MAD) de tous les écarts de la série.
    """
    serie = serie.sort_values("mois").reset_index(drop=True)
    index_mois = (serie["mois"].dt.year * 12 + serie["mois"].dt.month).to_numpy()
    valeurs = serie["taux_ponctualite"].to_numpy(dtype=float)
    reference = np.array(
        [np.median(valeurs[np.abs(index_mois - m) <= demi_fenetre]) for m in index_mois]
    )
    ecarts = valeurs - reference
    mad = np.median(np.abs(ecarts - np.median(ecarts)))
    out = serie[["mois", "taux_ponctualite"]].copy()
    out["reference"] = reference
    out["ecart"] = ecarts
    out["score"] = ecarts / (FACTEUR_MAD * mad) if mad > 0 else 0.0
    return out


def mois_critiques(serie: pd.DataFrame, seuil: float = -2.5, **options) -> pd.DataFrame:
    """Mois anormalement mauvais (score sous le seuil), du pire au moins grave."""
    scores = scores_robustes(serie, **options)
    return scores[scores["score"] < seuil].sort_values("score").reset_index(drop=True)
