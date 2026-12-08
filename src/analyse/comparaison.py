"""Comparaison des deux lignes : tests non paramétriques et taille d'effet."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def delta_de_cliff(x: np.ndarray, y: np.ndarray) -> float:
    """Taille d'effet entre -1 et 1 : P(x > y) - P(x < y)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return float(np.sign(x[:, None] - y[None, :]).mean())


def comparer(df: pd.DataFrame, premiere: str = "E", seconde: str = "A") -> dict[str, float]:
    """Compare les taux mensuels des deux lignes sur les mois qu'elles ont en commun.

    - Mann-Whitney : compare les deux distributions.
    - Wilcoxon apparié : compare mois par mois (les deux lignes subissent le même calendrier).
    Les deux tests supposent des observations indépendantes, ce qui n'est pas le cas d'une série
    mensuelle : les p-values sont à lire comme des ordres de grandeur.
    """
    table = df.pivot(index="mois", columns="ligne", values="taux_ponctualite").dropna()
    x, y = table[premiere].to_numpy(), table[seconde].to_numpy()
    return {
        "nb_mois": len(table),
        "ecart_median": float(np.median(x - y)),
        "part_mois_premiere_devant": float((x > y).mean()),
        "p_mann_whitney": float(stats.mannwhitneyu(x, y).pvalue),
        "p_wilcoxon_apparie": float(stats.wilcoxon(x, y).pvalue),
        "delta_cliff": delta_de_cliff(x, y),
    }


def effet_du_mois(serie: pd.DataFrame) -> dict[str, float]:
    """Kruskal-Wallis entre les douze mois de l'année, avec epsilon² comme taille d'effet."""
    groupes = [g["taux_ponctualite"].to_numpy() for _, g in serie.groupby(serie["mois"].dt.month)]
    h, p = stats.kruskal(*groupes)
    n = sum(len(g) for g in groupes)
    return {"h": float(h), "p_value": float(p), "epsilon2": float(h / (n - 1))}
