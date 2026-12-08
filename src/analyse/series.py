"""Mise en forme des séries mensuelles pour les modèles temporels."""

from __future__ import annotations

import pandas as pd


def serie_reguliere(df: pd.DataFrame) -> pd.Series:
    """Série à fréquence mensuelle stricte, les mois absents étant interpolés linéairement.

    L'interpolation ne sert qu'aux méthodes qui exigent une série sans trou (STL, modèles
    temporels). Les statistiques descriptives, elles, n'utilisent que les mois observés.
    """
    serie = df.set_index("mois")["taux_ponctualite"].sort_index()
    return serie.asfreq("MS").interpolate("linear")
