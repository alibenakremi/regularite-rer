import pandas as pd
import pytest

from src.nettoyage import regularite


def brut():
    return pd.DataFrame(
        {
            "date_mois": ["2020-01", "2020-01", "2020-01", "2020-02", "2020-02", "2020-03"],
            "service": ["RER", "RER", "Transilien", "RER", "RER", "RER"],
            "ligne": ["A", "E", "H", "A", "A", "E"],
            "nom_ligne": ["RER A", "RER E", "H", "RER A", "RER A", "RER E"],
            "taux_ponctualite": [80.0, 90.0, 85.0, 81.0, 81.0, None],
            "voyageurs_a_l_heure_pour_un_en_retard": [4.0, 9.0, 5.0, 4.2, 4.2, None],
        }
    )


def test_filtre_ne_garde_que_rer_a_et_e():
    df, etape = regularite.filtrer_lignes_etudiees(brut())
    assert set(df["ligne"]) == {"A", "E"}
    assert etape.lignes_touchees == 1


def test_mois_converti_en_date():
    df, _ = regularite.convertir_mois(brut())
    assert df["mois"].iloc[0] == pd.Timestamp("2020-01-01")


def test_mois_invalide_leve_une_erreur():
    mauvais = brut()
    mauvais.loc[0, "date_mois"] = "janvier"
    with pytest.raises(ValueError):
        regularite.convertir_mois(mauvais)


def test_doublons_supprimes():
    df, _ = regularite.convertir_mois(brut())
    df, etape = regularite.supprimer_doublons(df)
    assert etape.lignes_touchees == 1
    assert not df.duplicated(["mois", "ligne"]).any()


def test_manquants_et_bornes():
    df, _ = regularite.convertir_mois(brut())
    df, manquants = regularite.supprimer_valeurs_manquantes(df)
    assert manquants.lignes_touchees == 1
    df.loc[df.index[0], "taux_ponctualite"] = 120.0
    _, bornes = regularite.supprimer_hors_bornes(df)
    assert bornes.lignes_touchees == 1


def test_nettoyer_bout_en_bout():
    propre, etapes = regularite.nettoyer(brut())
    assert list(propre.columns) == [
        "mois",
        "ligne",
        "taux_ponctualite",
        "voyageurs_a_l_heure_pour_un_en_retard",
    ]
    assert len(propre) == 3  # A jan, A fév (doublon retiré), E jan ; E mars manquant retiré
    assert [e.lignes_touchees for e in etapes] == [1, 5, 1, 1, 0]
    assert propre.equals(propre.sort_values(["ligne", "mois"]).reset_index(drop=True))
