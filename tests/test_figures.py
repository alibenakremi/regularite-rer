import numpy as np
import pandas as pd
import pytest

from src import figures

pytest.importorskip("statsmodels")


def test_toutes_les_figures_sont_ecrites(tmp_path):
    mois = pd.date_range("2018-01-01", periods=120, freq="MS").delete([23, 24])
    rng = np.random.default_rng(0)
    df = pd.concat(
        [
            pd.DataFrame(
                {"mois": mois, "ligne": ligne, "taux_ponctualite": rng.normal(niveau, 2, len(mois))}
            )
            for ligne, niveau in (("A", 85), ("E", 92))
        ]
    )
    chemins = figures.generer(df, tmp_path)
    assert len(chemins) == 7
    assert all(c.stat().st_size > 10_000 for c in chemins)
