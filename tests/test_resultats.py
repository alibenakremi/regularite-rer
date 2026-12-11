from src import resultats


def test_annotations_decoupees_et_recomposables(capsys):
    texte = "x" * 9000
    resultats.annoter(texte)
    lignes = capsys.readouterr().out.strip().splitlines()
    assert len(lignes) == 3
    assert lignes[0].startswith("::notice title=Résultats 1/3::")
    assert all(len(ligne) < 4000 for ligne in lignes)
    assert "".join(ligne.split("::", 2)[2] for ligne in lignes) == texte


def test_arrondi_des_resultats():
    import pandas as pd

    sortie = resultats._arrondir({"a": [1.23456789, pd.Timestamp("2020-03-01")], "b": 5})
    assert sortie == {"a": [1.235, "2020-03"], "b": 5}
