import numpy as np
import pandas as pd

from src.analyse import prevision
from src.analyse.series import serie_reguliere


def table(n=72, debut="2018-01-01"):
    mois = pd.date_range(debut, periods=n, freq="MS")
    return pd.DataFrame({"mois": mois, "taux_ponctualite": 85 + mois.month.to_numpy() * 0.5})


def test_naifs():
    passe = serie_reguliere(table(24))
    assert prevision.naif_dernier_mois(passe, 1) == 91.0  # décembre
    assert prevision.naif_saisonnier(passe, 1) == 85.5  # janvier précédent
    assert prevision.naif_saisonnier(passe, 3) == 86.5  # mars précédent


def test_validation_glissante_sans_fuite():
    vus = []

    def espion(passe, horizon):
        vus.append(passe.index[-1])
        return 0.0

    df = table()
    r = prevision.validation_glissante(df, {"espion": espion}, nb_test=12)
    assert len(r) == 12
    assert all(dernier < cible for dernier, cible in zip(vus, r["mois"], strict=True))


def test_erreurs():
    previsions = pd.DataFrame(
        {"modele": ["naif_saisonnier"] * 2 + ["x"] * 2, "reel": 10.0, "prevu": [12, 8, 11, 9]}
    )
    r = prevision.erreurs(previsions).set_index("modele")
    assert r.loc["naif_saisonnier", "mae"] == 2
    assert r.loc["x", "mae_sur_reference"] == 0.5


def test_retards_ridge_suit_une_saison_stable():
    passe = serie_reguliere(table())
    assert np.isclose(prevision.retards_ridge(passe, 1), 85.5, atol=0.6)
