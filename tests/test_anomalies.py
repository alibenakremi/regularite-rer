import numpy as np
import pandas as pd

from src.analyse import anomalies


def serie(valeurs):
    mois = pd.date_range("2015-01-01", periods=len(valeurs), freq="MS")
    return pd.DataFrame({"mois": mois, "taux_ponctualite": valeurs})


def test_mois_anormal_detecte():
    valeurs = 90 + np.random.default_rng(0).normal(0, 0.5, 60)
    valeurs[30] = 70
    r = anomalies.mois_critiques(serie(valeurs))
    assert r["mois"].iloc[0] == pd.Timestamp("2017-07-01")


def test_changement_de_niveau_n_est_pas_une_anomalie():
    bruit = np.random.default_rng(1).normal(0, 1, 96)
    valeurs = np.r_[np.full(48, 70.0), np.full(48, 90.0)] + bruit
    r = anomalies.mois_critiques(serie(valeurs), seuil=-5)
    assert len(r) == 0 or r["mois"].between("2018-01-01", "2019-12-01").all()


def test_serie_constante():
    assert anomalies.mois_critiques(serie([90.0] * 24)).empty
