import numpy as np
import pandas as pd

from src.analyse import comparaison


def table(a, e):
    mois = pd.date_range("2015-01-01", periods=len(a), freq="MS")
    return pd.concat(
        [
            pd.DataFrame({"mois": mois, "ligne": nom, "taux_ponctualite": v})
            for nom, v in (("A", a), ("E", e))
        ]
    )


def test_delta_de_cliff_extremes():
    assert comparaison.delta_de_cliff([3, 4], [1, 2]) == 1.0
    assert comparaison.delta_de_cliff([1, 2], [3, 4]) == -1.0
    assert comparaison.delta_de_cliff([1, 2], [1, 2]) == 0.0


def test_comparer_ecart_net():
    a = np.linspace(70, 80, 36)
    r = comparaison.comparer(table(a, a + 15))
    assert r["part_mois_premiere_devant"] == 1.0
    assert r["ecart_median"] == 15.0
    assert r["p_wilcoxon_apparie"] < 0.001


def test_effet_du_mois():
    mois = pd.date_range("2015-01-01", periods=60, freq="MS")
    saison = pd.DataFrame({"mois": mois, "taux_ponctualite": 80 + (mois.month == 8) * 10.0})
    assert comparaison.effet_du_mois(saison)["p_value"] < 0.001
