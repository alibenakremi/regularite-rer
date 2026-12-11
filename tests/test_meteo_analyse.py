import numpy as np
import pandas as pd

from src.analyse import meteo


def test_holm_sur_un_exemple_connu():
    assert meteo.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    assert meteo.holm([0.5]) == [0.5]
    assert all(p <= 1 for p in meteo.holm([0.6, 0.9, 0.99]))


def serie(n=160, seed=0):
    rng = np.random.default_rng(seed)
    mois = pd.date_range("2013-01-01", periods=n, freq="MS")
    saison = 2 * np.sin(2 * np.pi * mois.month.to_numpy() / 12)
    gel = rng.poisson(3, n).astype(float)
    bruit = rng.normal(0, 0.5, n)
    return pd.DataFrame(
        {
            "mois": mois,
            "taux_ponctualite": 90 + saison - 1.0 * gel + bruit,
            "jours_gel": gel,
            "hasard": rng.normal(0, 1, n),
            "saison_seule": saison + rng.normal(0, 0.1, n),
        }
    )


def test_lien_reel_detecte_et_hasard_ignore():
    r = meteo.correlations(serie(), ("jours_gel", "hasard")).set_index("variable")
    assert r.loc["jours_gel", "rho"] < -0.5
    assert r.loc["jours_gel", "p_holm"] < 0.001
    assert r.loc["hasard", "p_holm"] > 0.05


def test_la_saison_seule_ne_cree_pas_de_correlation():
    r = meteo.correlations(serie(), ("saison_seule",)).iloc[0]
    assert abs(r["rho"]) < 0.3


def test_valeurs_manquantes_ignorees():
    s = serie()
    s.loc[:50, "jours_gel"] = np.nan
    r = meteo.correlations(s, ("jours_gel",)).iloc[0]
    assert r["nb_mois"] == len(s) - 51


def test_critiques_et_extremes():
    rng = np.random.default_rng(3)
    mois = pd.date_range("2013-01-01", periods=168, freq="MS")
    lignes = []
    for ligne in ("A", "E"):
        taux = 90 + rng.normal(0, 0.3, len(mois))
        gel = np.zeros(len(mois))
        for i in (30, 70, 110):  # trois mois très mauvais, tous avec un extrême
            taux[i] -= 12
            gel[i] = 20
        lignes.append(
            pd.DataFrame(
                {
                    "mois": mois,
                    "ligne": ligne,
                    "taux_ponctualite": taux,
                    "pluie_totale_mm": 50.0,
                    "jours_forte_pluie": 0.0,
                    "jours_gel": gel,
                    "jours_chaleur": 0.0,
                    "jours_vent_fort": 0.0,
                }
            )
        )
    r = meteo.critiques_et_extremes(pd.concat(lignes))
    assert r["critiques_avec_extreme"] == 6 and r["part_critiques"] >= 0.8
    assert r["part_autres"] < 0.1 and r["p_fisher"] < 0.001
