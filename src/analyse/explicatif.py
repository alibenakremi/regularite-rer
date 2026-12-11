"""Modèle explicatif : ponctualité mensuelle, tendance, mois, météo et calendrier.

Les variables explicatives sont centrées-réduites : un coefficient se lit comme la variation de
ponctualité (en points) pour une variation d'un écart-type de la variable. Les erreurs standard
sont robustes à l'autocorrélation (HAC, Newey-West).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

from src.analyse.tendance import annees_ecoulees

METEO_MODELE = ("pluie_totale_mm", "jours_gel", "jours_chaleur", "jours_vent_fort")
CALENDRIER_MODELE = ("jours_vacances", "jours_feries_semaine")


def preparer(serie: pd.DataFrame, variables: tuple[str, ...]) -> pd.DataFrame:
    """Table de travail : mois complets pour les variables, variables centrées-réduites."""
    df = serie.sort_values("mois").dropna(subset=list(variables)).reset_index(drop=True)
    df["tendance"] = annees_ecoulees(df["mois"])
    df["mois_cal"] = df["mois"].dt.month
    df["annee"] = df["mois"].dt.year
    for v in variables:
        df[f"z_{v}"] = (df[v] - df[v].mean()) / df[v].std()
    return df


def ajuster(
    serie: pd.DataFrame,
    variables: tuple[str, ...] = METEO_MODELE,
    effets_annee: bool = False,
    retards_hac: int = 12,
) -> dict:
    """Ajuste le modèle et retourne les coefficients utiles et les diagnostics.

    - Par défaut : tendance linéaire + mois + variables.
    - `effets_annee=True` : une constante par année à la place de la tendance, de sorte que seules
      les variations à l'intérieur d'une année identifient les coefficients.
    """
    df = preparer(serie, variables)
    termes = ["C(annee)" if effets_annee else "tendance", "C(mois_cal)"]
    termes += [f"z_{v}" for v in variables]
    modele = smf.ols("taux_ponctualite ~ " + " + ".join(termes), data=df)
    res = modele.fit(cov_type="HAC", cov_kwds={"maxlags": retards_hac})

    noms = list(res.params.index)
    suivis = [n for n in noms if n == "tendance" or n.startswith("z_")]
    ic = res.conf_int()
    coefficients = [
        {
            "terme": n,
            "coef": float(res.params[n]),
            "ic_bas": float(ic.loc[n, 0]),
            "ic_haut": float(ic.loc[n, 1]),
            "p": float(res.pvalues[n]),
        }
        for n in suivis
    ]

    exog = np.asarray(modele.exog)
    vif = {n: float(variance_inflation_factor(exog, noms.index(n))) for n in suivis}
    indices_mois = [i for i, n in enumerate(noms) if n.startswith("C(mois_cal)")]
    p_mois = float(res.wald_test(np.eye(len(noms))[indices_mois], use_f=True, scalar=True).pvalue)
    return {
        "nb_mois": int(res.nobs),
        "r2": float(res.rsquared),
        "r2_ajuste": float(res.rsquared_adj),
        "durbin_watson": float(durbin_watson(res.resid)),
        "vif_max": max(vif.values()),
        "p_mois_joint": p_mois,
        "coefficients": coefficients,
    }
