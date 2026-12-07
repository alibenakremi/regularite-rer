import pandas as pd
import pytest

from src import stockage
from src.analyse import descriptif


@pytest.fixture
def con(tmp_path):
    connexion = stockage.connecter(tmp_path / "t.duckdb")
    stockage.creer_schema(connexion)
    mois = pd.date_range("2018-01-01", "2019-12-01", freq="MS").delete(5)  # trou : 2018-06
    for i, m in enumerate(mois):
        connexion.execute(
            "INSERT INTO regularite_mensuelle VALUES (?, 'A', ?, 1.0)", [m.date(), 50.0 + i]
        )
    return connexion


def test_fenetre_glissante_ignore_les_trous(con):
    ligne = con.execute(
        "SELECT mois_disponibles FROM regularite_glissante WHERE mois = DATE '2018-12-01'"
    ).fetchone()
    assert ligne[0] == 11  # 12 mois calendaires, dont un absent


def test_ecart_un_an_nul_si_mois_precedent_absent(con):
    ecart = dict(con.execute("SELECT mois, ecart_un_an FROM regularite_glissante").fetchall())
    assert ecart[pd.Timestamp("2019-06-01").date()] is None
    assert ecart[pd.Timestamp("2019-07-01").date()] == 12.0  # 2019-07 contre 2018-07


def test_resume(con):
    r = descriptif.resume(descriptif.charger_mensuel(con)).iloc[0]
    assert r["nb_mois"] == 23
    assert r["minimum"] == 50.0 and r["maximum"] == 72.0
