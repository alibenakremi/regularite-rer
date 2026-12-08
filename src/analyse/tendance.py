"""Tendance linéaire d'une série mensuelle."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm


def annees_ecoulees(mois: pd.Series) -> np.ndarray:
    """Temps en années depuis le premier mois, à partir des vraies dates (trous compris)."""
    debut = mois.min()
    return ((mois.dt.year - debut.year) * 12 + (mois.dt.month - debut.month)).to_numpy() / 12


def tendance_lineaire(serie: pd.DataFrame, retards_hac: int = 12) -> dict[str, float]:
    """Pente en points de ponctualité par an, avec intervalle de confiance à 95 %.

    Les erreurs standard sont de type HAC (Newey-West) car les mois successifs sont corrélés :
    des erreurs classiques donneraient un intervalle trop étroit.
    """
    x = sm.add_constant(annees_ecoulees(serie["mois"]))
    modele = sm.OLS(serie["taux_ponctualite"].to_numpy(), x).fit(
        cov_type="HAC", cov_kwds={"maxlags": retards_hac}
    )
    bas, haut = modele.conf_int()[1]
    return {
        "pente_par_an": float(modele.params[1]),
        "ic_bas": float(bas),
        "ic_haut": float(haut),
        "p_value": float(modele.pvalues[1]),
        "r2": float(modele.rsquared),
        "nb_mois": int(modele.nobs),
    }
