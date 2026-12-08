import numpy as np
import pandas as pd

from src.analyse import tendance


def serie(valeurs, debut="2015-01-01"):
    mois = pd.date_range(debut, periods=len(valeurs), freq="MS")
    return pd.DataFrame({"mois": mois, "taux_ponctualite": valeurs})


def test_pente_retrouvee():
    r = tendance.tendance_lineaire(serie(80 + np.arange(60) / 12 * 2))
    assert abs(r["pente_par_an"] - 2.0) < 1e-6
    assert r["ic_bas"] <= r["pente_par_an"] <= r["ic_haut"]


def test_temps_respecte_les_trous():
    df = serie(np.zeros(6)).drop(index=[2, 3])
    assert list(tendance.annees_ecoulees(df["mois"]) * 12) == [0, 1, 4, 5]
