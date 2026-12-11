import numpy as np
import pandas as pd
import pytest

pytest.importorskip("statsmodels.api", exc_type=ImportError)

from src.analyse import explicatif  # noqa: E402


def serie(n=144, seed=0):
    rng = np.random.default_rng(seed)
    mois = pd.date_range("2013-01-01", periods=n, freq="MS")
    gel = rng.poisson(3, n).astype(float)
    pluie = rng.gamma(4, 12, n)
    y = 80 + 0.5 * np.arange(n) / 12 - 1.0 * (gel - gel.mean()) / gel.std()
    y += rng.normal(0, 0.3, n)
    return pd.DataFrame(
        {
            "mois": mois,
            "taux_ponctualite": y,
            "jours_gel": gel,
            "pluie_totale_mm": pluie,
            "jours_vacances": rng.integers(0, 15, n).astype(float),
        }
    )


def coefficients(resultat):
    return {c["terme"]: c for c in resultat["coefficients"]}


def test_retrouve_les_coefficients_vrais():
    r = explicatif.ajuster(serie(), ("jours_gel", "pluie_totale_mm"))
    c = coefficients(r)
    assert abs(c["tendance"]["coef"] - 0.5) < 0.1
    assert abs(c["z_jours_gel"]["coef"] + 1.0) < 0.15
    assert c["z_jours_gel"]["ic_bas"] < -1.0 < c["z_jours_gel"]["ic_haut"] + 0.3
    assert c["z_pluie_totale_mm"]["p"] > 0.01  # variable sans effet
    assert r["r2"] > 0.8 and r["vif_max"] < 3


def test_effets_annee_remplacent_la_tendance():
    r = explicatif.ajuster(serie(), ("jours_gel",), effets_annee=True)
    assert "tendance" not in coefficients(r)
    assert abs(coefficients(r)["z_jours_gel"]["coef"] + 1.0) < 0.15


def test_variable_partiellement_manquante_reduit_l_echantillon():
    s = serie()
    s.loc[:59, "jours_vacances"] = np.nan
    r = explicatif.ajuster(s, ("jours_gel", "jours_vacances"))
    assert r["nb_mois"] == len(s) - 60
