"""Prévision à un mois et évaluation en validation glissante.

Les réglages des modèles sont fixés à l'avance : aucun n'est choisi d'après les erreurs
mesurées sur la période de test.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from src.analyse.series import serie_reguliere

Modele = Callable[[pd.Series, int], float]
RETARDS = (1, 2, 3, 12)


def naif_dernier_mois(passe: pd.Series, horizon: int) -> float:
    """Référence : le mois prochain ressemble au dernier mois connu."""
    return float(passe.iloc[-1])


def naif_saisonnier(passe: pd.Series, horizon: int) -> float:
    """Référence : même valeur que le même mois de l'année précédente (horizon <= 12)."""
    return float(passe.iloc[-12 + horizon - 1])


def ets(passe: pd.Series, horizon: int) -> float:
    """Lissage exponentiel avec saisonnalité additive, sans tendance."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    modele = ExponentialSmoothing(
        passe, trend=None, seasonal="add", seasonal_periods=12, initialization_method="estimated"
    ).fit()
    return float(modele.forecast(horizon).iloc[-1])


def sarima(passe: pd.Series, horizon: int) -> float:
    """SARIMA (0,1,1)(0,1,1)12, le modèle dit « airline »."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    modele = SARIMAX(passe, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12)).fit(disp=False)
    return float(modele.forecast(horizon).iloc[-1])


def _variables(valeurs: np.ndarray, position: int, mois: int) -> list[float]:
    indicatrices = [float(mois == m) for m in range(2, 13)]
    return [valeurs[position - r] for r in RETARDS] + indicatrices


def retards_ridge(passe: pd.Series, horizon: int) -> float:
    """Régression Ridge sur les retards 1, 2, 3, 12 et le mois, appliquée pas à pas."""
    valeurs = list(passe.to_numpy(dtype=float))
    debut = max(RETARDS)
    x = [_variables(valeurs, i, passe.index[i].month) for i in range(debut, len(valeurs))]
    modele = Ridge(alpha=1.0).fit(x, valeurs[debut:])
    date = passe.index[-1]
    for _ in range(horizon):
        date = date + pd.DateOffset(months=1)
        valeurs.append(float(modele.predict([_variables(valeurs, len(valeurs), date.month)])[0]))
    return valeurs[-1]


MODELES: dict[str, Modele] = {
    "naif_saisonnier": naif_saisonnier,
    "naif_dernier_mois": naif_dernier_mois,
    "ets": ets,
    "sarima": sarima,
    "retards_ridge": retards_ridge,
}


def validation_glissante(
    df: pd.DataFrame, modeles: dict[str, Modele], nb_test: int = 48
) -> pd.DataFrame:
    """Prévoit chacun des `nb_test` derniers mois observés avec les seules données antérieures."""
    df = df.sort_values("mois")
    lignes = []
    for cible, reel in df[["mois", "taux_ponctualite"]].tail(nb_test).itertuples(index=False):
        passe = serie_reguliere(df[df["mois"] < cible])
        dernier = passe.index[-1]
        horizon = (cible.year - dernier.year) * 12 + cible.month - dernier.month
        for nom, modele in modeles.items():
            prevu = modele(passe, horizon)
            lignes.append({"mois": cible, "modele": nom, "reel": reel, "prevu": prevu})
    return pd.DataFrame(lignes)


def erreurs(previsions: pd.DataFrame, reference: str = "naif_saisonnier") -> pd.DataFrame:
    """MAE et RMSE par modèle, et rapport de MAE à la référence (< 1 : meilleur)."""
    ecarts = previsions.assign(e=previsions["prevu"] - previsions["reel"])
    table = ecarts.groupby("modele")["e"].agg(
        mae=lambda e: e.abs().mean(), rmse=lambda e: float(np.sqrt((e**2).mean()))
    )
    table["mae_sur_reference"] = table["mae"] / table.loc[reference, "mae"]
    return table.sort_values("mae").reset_index()
