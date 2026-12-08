import numpy as np
import pandas as pd

from src.analyse import prevision
from src.analyse.series import serie_reguliere


def test_ets_et_sarima_proches_d_une_saison_stable():
    mois = pd.date_range("2016-01-01", periods=96, freq="MS")
    bruit = np.random.default_rng(0).normal(0, 0.2, len(mois))
    valeurs = 85 + 3 * np.sin(2 * np.pi * mois.month.to_numpy() / 12) + bruit
    df = pd.DataFrame({"mois": mois, "taux_ponctualite": valeurs})
    passe = serie_reguliere(df.iloc[:-1])
    for modele in (prevision.ets, prevision.sarima):
        assert abs(modele(passe, 1) - valeurs[-1]) < 1.0
