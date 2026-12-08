import numpy as np
import pandas as pd

from src.analyse import saisonnalite
from src.analyse.series import serie_reguliere


def table():
    mois = pd.date_range("2016-01-01", periods=96, freq="MS")
    bruit = np.random.default_rng(0).normal(0, 0.2, len(mois))
    valeurs = 85 + 3 * np.sin(2 * np.pi * mois.month.to_numpy() / 12) + bruit
    return pd.DataFrame({"mois": mois, "taux_ponctualite": valeurs})


def test_serie_reguliere_interpole_les_trous():
    df = table().iloc[:6].drop(index=2)
    serie = serie_reguliere(df)
    assert len(serie) == 6
    assert np.isclose(serie.iloc[2], (serie.iloc[1] + serie.iloc[3]) / 2)


def test_stl_recompose_la_serie():
    c = saisonnalite.decomposer(table().drop(index=10))
    assert np.allclose(c["tendance"] + c["saison"] + c["residu"], c["valeur"])
    assert (~c["observe"]).sum() == 1
    assert saisonnalite.forces(c)["force_saison"] > 0.9
