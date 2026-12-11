from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import stockage

APP = str(Path(__file__).resolve().parent.parent / "src" / "dashboard.py")


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = tmp_path / "t.duckdb"
    con = stockage.connecter(chemin)
    stockage.creer_schema(con)
    mois = pd.date_range("2018-01-01", periods=60, freq="MS")
    rng = np.random.default_rng(0)
    for ligne, niveau in (("A", 85.0), ("E", 92.0)):
        taux = niveau + rng.normal(0, 1.5, len(mois))
        taux[30] -= 15  # un mois critique
        df = pd.DataFrame({"mois": mois, "ligne": ligne, "taux_ponctualite": taux, "v": 5.0})
        con.register("t", df)
        con.execute(
            "INSERT INTO regularite_mensuelle SELECT mois, ligne, taux_ponctualite, v FROM t"
        )
        con.unregister("t")
    jours = pd.date_range("2018-01-01", "2022-12-31")
    meteo = pd.DataFrame(
        {"jour": jours, "pluie_mm": 1.0, "tmin": 5.0, "tmax": 15.0, "tmoy": 10.0,
         "vent_moy_ms": 3.0, "vent_max_ms": 6.0}
    )  # fmt: skip
    con.register("m", meteo)
    con.execute("INSERT INTO meteo_quotidienne SELECT * FROM m")
    con.close()
    monkeypatch.setenv("REGULARITE_DB", str(chemin))
    return chemin


def test_le_tableau_de_bord_s_affiche_sans_erreur(base):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    assert app.title[0].value == "Régularité des RER A et E"
    assert len(app.metric) == 2
    assert len(app.tabs) == 5


def test_filtre_sur_une_ligne(base):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(APP, default_timeout=60).run()
    app.sidebar.multiselect[0].set_value(["E"]).run()
    assert not app.exception
    assert len(app.metric) == 1
    assert "RER E" in app.metric[0].label


def test_base_absente(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("REGULARITE_DB", str(tmp_path / "absente.duckdb"))
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert "Base introuvable" in app.error[0].value
