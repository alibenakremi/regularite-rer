import numpy as np
import pandas as pd

from src.analyse import ruptures


def serie(valeurs, debut="2015-01-01"):
    mois = pd.date_range(debut, periods=len(valeurs), freq="MS")
    return pd.DataFrame({"mois": mois, "taux_ponctualite": valeurs})


def test_rupture_unique_detectee():
    bruit = np.random.default_rng(0).normal(0, 1, 80)
    valeurs = np.r_[np.full(40, 75.0), np.full(40, 88.0)] + bruit
    assert ruptures.detecter_ruptures(valeurs) == [40]


def test_pas_de_rupture_sur_du_bruit():
    valeurs = np.random.default_rng(1).normal(90, 1, 120)
    assert ruptures.detecter_ruptures(valeurs) == []


def test_segments():
    r = ruptures.segments(serie([70.0] * 24 + [90.0] * 24))
    assert list(r["moyenne"]) == [70.0, 90.0]
