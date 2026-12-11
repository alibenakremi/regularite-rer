import json

import numpy as np
import pandas as pd
import pytest

from src import stockage
from src.nettoyage import calendrier, meteo
from src.nettoyage.validation import ErreurValidation, problemes_meteo, valider_meteo


def brut_meteo():
    jours = pd.date_range("2012-12-30", "2013-01-05")
    df = pd.DataFrame(
        {
            "NUM_POSTE": "75114001",
            "AAAAMMJJ": jours.strftime("%Y%m%d").astype(int),
            "RR": 1.0,
            "TN": 5.0,
            "TX": 10.0,
            "TM": 7.5,
            "FFM": 3.0,
            "FXY": 6.0,
        }
    )
    autre = df.iloc[[3]].assign(NUM_POSTE="75107005")
    return pd.concat([df, autre, df.iloc[[4]]]).reset_index(drop=True)


def test_nettoyage_meteo_filtre_et_dedoublonne():
    propre, etapes = meteo.nettoyer(brut_meteo())
    assert propre["jour"].min() == pd.Timestamp("2013-01-01")
    assert len(propre) == 5
    assert [e.lignes_touchees for e in etapes] == [3, 1, 0]
    assert list(propre.columns) == list(meteo.COLONNES.values())


def test_mesure_impossible_mise_a_vide_sans_perdre_le_jour():
    brut = brut_meteo()
    brut.loc[brut["AAAAMMJJ"] == 20130102, "RR"] = -5.0
    propre, etapes = meteo.nettoyer(brut)
    assert etapes[2].lignes_touchees == 1
    assert np.isnan(propre.loc[propre["jour"] == "2013-01-02", "pluie_mm"]).all()
    assert len(propre) == 5


def test_validation_meteo():
    propre, _ = meteo.nettoyer(brut_meteo())
    valider_meteo(propre)
    assert "jours absents" in " ".join(problemes_meteo(propre.drop(index=2)))
    assert "tmin > tmax" in " ".join(problemes_meteo(propre.assign(tmin=20.0)))
    with pytest.raises(ErreurValidation):
        valider_meteo(propre.assign(pluie_mm=np.nan))


def brut_vacances():
    lignes = [
        ("Vacances d'Hiver", "2024-02-09T23:00", "2024-02-25T23:00"),
        ("Pont de l'Ascension", "2024-05-08T22:00", "2024-05-12T22:00"),
        ("Vacances d'Été", "2024-07-05T22:00", "2024-08-29T22:00"),
        ("Vacances d'Été", "2024-07-05T22:00", "2024-09-01T22:00"),
        ("Début des Vacances d'Été", "2024-07-05T22:00", "2024-07-05T22:00"),
    ]
    return pd.DataFrame(
        [
            {"description": d, "start_date": f"{a}:00+00:00", "end_date": f"{b}:00+00:00"}
            for d, a, b in lignes
        ]
    )


def test_vacances_en_dates_de_paris():
    propre, etapes = calendrier.preparer_vacances(brut_vacances())
    assert [e.lignes_touchees for e in etapes] == [2, 1]
    assert list(propre["description"]) == ["Vacances d'Hiver", "Vacances d'Été"]
    hiver = propre.iloc[0]
    assert (hiver["debut"], hiver["fin"]) == (
        pd.Timestamp("2024-02-10"),
        pd.Timestamp("2024-02-26"),
    )
    assert propre.iloc[1]["fin"] == pd.Timestamp("2024-09-02")  # la fin la plus tardive


def test_lecture_des_feries(tmp_path):
    (tmp_path / "2024.json").write_text(json.dumps({"2024-05-01": "1er mai"}), encoding="utf-8")
    (tmp_path / "2023.json").write_text(json.dumps({"2023-12-25": "Noël"}), encoding="utf-8")
    df = calendrier.lire_feries(tmp_path)
    assert list(df["nom"]) == ["Noël", "1er mai"]


def test_contexte_mensuel(tmp_path):
    con = stockage.connecter(tmp_path / "t.duckdb")
    stockage.creer_schema(con)
    con.execute(
        "INSERT INTO regularite_mensuelle VALUES ('2018-02-01','A',80,1), ('2017-08-01','A',80,1)"
    )
    jours = pd.date_range("2018-02-01", "2018-02-28")
    pluie = [12.0 if j.day == 1 else (2.0 if j.day == 2 else 0.0) for j in jours]
    df = pd.DataFrame(
        {"jour": jours, "pluie_mm": pluie, "tmin": -1.0, "tmax": 31.0, "tmoy": 15.0,
         "vent_moy_ms": 3.0, "vent_max_ms": 10.0}
    )  # fmt: skip
    con.register("m", df)
    con.execute("INSERT INTO meteo_quotidienne SELECT * FROM m")
    con.execute(
        "INSERT INTO vacances_scolaires VALUES ('Vacances d''Hiver', '2018-02-17', '2018-03-05')"
    )
    con.execute(
        "INSERT INTO jours_feries VALUES ('2018-02-05', 'test'), ('2018-02-04', 'dimanche')"
    )
    ligne = (
        con.execute("SELECT * FROM contexte_mensuel WHERE mois = DATE '2018-02-01'").df().iloc[0]
    )
    assert ligne["jours_meteo"] == 28
    assert ligne["pluie_totale_mm"] == 14.0
    assert ligne["jours_pluie"] == 2 and ligne["jours_forte_pluie"] == 1
    assert (
        ligne["jours_gel"] == 28 and ligne["jours_chaleur"] == 28 and ligne["jours_vent_fort"] == 28
    )
    assert ligne["jours_vacances"] == 12  # du 17 au 28 février
    assert ligne["jours_feries_semaine"] == 1  # le dimanche n'est pas compté
    ancien = con.execute(
        "SELECT jours_vacances FROM contexte_mensuel WHERE mois = DATE '2017-08-01'"
    ).fetchone()
    assert ancien[0] is None  # calendrier scolaire inconnu avant 2017-09
