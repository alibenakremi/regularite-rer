"""Décomposition STL : tendance, saisonnalité et résidu."""

from __future__ import annotations

import pandas as pd
from statsmodels.tsa.seasonal import STL

from src.analyse.series import serie_reguliere


def decomposer(df: pd.DataFrame) -> pd.DataFrame:
    """Décompose la série d'une ligne. La colonne `observe` est fausse pour les mois interpolés."""
    serie = serie_reguliere(df)
    resultat = STL(serie, period=12, robust=True).fit()
    return pd.DataFrame(
        {
            "valeur": serie,
            "tendance": resultat.trend,
            "saison": resultat.seasonal,
            "residu": resultat.resid,
            "observe": serie.index.isin(df["mois"]),
        }
    )


def forces(composantes: pd.DataFrame) -> dict[str, float]:
    """Force de la tendance et de la saisonnalité, entre 0 et 1 (Hyndman et Athanasopoulos)."""
    residu = composantes["residu"]

    def force(composante: pd.Series) -> float:
        return float(max(0.0, 1 - residu.var() / (composante + residu).var()))

    return {
        "force_tendance": force(composantes["tendance"]),
        "force_saison": force(composantes["saison"]),
    }
