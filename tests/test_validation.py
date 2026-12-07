import pandas as pd
import pytest

from src.nettoyage.validation import ErreurValidation, problemes, valider


def table(debut="2019-10-01", fin="2020-07-01", sans=()):
    mois = [m for m in pd.date_range(debut, fin, freq="MS") if m.strftime("%Y-%m") not in sans]
    return pd.DataFrame(
        [
            {
                "mois": m,
                "ligne": ligne,
                "taux_ponctualite": 90.0,
                "voyageurs_a_l_heure_pour_un_en_retard": 9.0,
            }
            for ligne in ("A", "E")
            for m in mois
        ]
    )


TROUS = ("2019-12", "2020-01", "2020-04", "2020-05")


def test_trous_connus_acceptes():
    valider(table(sans=TROUS))


def test_trou_inconnu_refuse():
    with pytest.raises(ErreurValidation, match="2020-06"):
        valider(table(sans=TROUS + ("2020-06",)))


def test_taux_hors_bornes_et_doublon():
    df = table()
    df.loc[0, "taux_ponctualite"] = 101.0
    df = pd.concat([df, df.iloc[[1]]])
    message = " ".join(problemes(df))
    assert "hors de" in message and "doublons" in message


def test_ligne_absente():
    df = table()
    assert any("attendues" in p for p in problemes(df[df["ligne"] == "A"]))


def test_types_et_table_vide():
    df = table()
    assert problemes(df.assign(mois=df["mois"].astype(str)))
    assert problemes(df.iloc[0:0]) == ["table vide"]
    assert "colonnes absentes" in problemes(df.drop(columns="mois"))[0]
