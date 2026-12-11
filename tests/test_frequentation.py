import numpy as np
import pandas as pd

from src import stockage
from src.analyse import frequentation
from src.nettoyage import validations


def test_vue_garde_les_mois_complets(tmp_path):
    con = stockage.connecter(tmp_path / "t.duckdb")
    stockage.creer_schema(con)
    con.execute(
        "INSERT INTO arrets_lignes VALUES ('X', 'RapidTransit', 'A'), ('Y', 'RapidTransit', 'A'),"
        " ('Z', 'RapidTransit', 'A'), ('Z', 'Metro', '1'), ('W', 'RapidTransit', 'E')"
    )
    lignes = []
    for jour in pd.date_range("2016-01-01", "2016-03-31"):
        for arret in ("X", "Y", "Z", "W"):
            lignes.append({"jour": jour, "nom_arret": arret, "nb_vald": 10})
    df = pd.DataFrame(lignes)
    janvier_x = (df["jour"] == "2016-01-31") & (df["nom_arret"] == "X")
    fevrier_y = (df["jour"].dt.month == 2) & (df["nom_arret"] == "Y")
    mars_jour = df["jour"] == "2016-03-15"
    # janvier : un jour manque à X (compté zéro) ; février : Y absente tout le mois ;
    # mars : plus aucune gare un jour entier.
    con.register("v", df[~janvier_x & ~fevrier_y & ~mars_jour])
    con.execute("INSERT INTO validations_quotidiennes SELECT * FROM v")
    a = con.execute("SELECT mois, validations FROM frequentation_mensuelle WHERE ligne='A'")
    # Z est aussi sur le métro : exclue. Février (gare absente) et mars (jour absent) sont écartés.
    assert [(str(m), v) for m, v in a.fetchall()] == [("2016-01-01", 2 * 31 * 10 - 10)]
    e = con.execute("SELECT count(*) FROM frequentation_mensuelle WHERE ligne='E'").fetchone()
    assert e[0] == 2  # la gare de E est présente tous les jours en janvier et en février


def test_lecture_de_formats_differents():
    tab = (
        "JOUR\tCODE\tLIBELLE_ARRET\tlda\tNB_VALD\n"
        "01/07/2019\t1\tAchères-Ville \t5\t        12\n"
        "01/07/2019\t1\tAchères-Ville \t5\tMoins de 5\n"
    )
    pv = (
        "JOUR;LIBELLE_ARRET;ID_ZDC;NB_VALD\n"
        "2024-10-01;ACHERES VILLE;5.0;30\n"
        "2024-10-01;ACHERES VILLE;5.0;20\n"
    )
    a = validations.lire_texte(tab)
    assert a.table.iloc[0].to_dict() == {
        "jour": pd.Timestamp("2019-07-01"),
        "nom_arret": "ACHERES VILLE",
        "nb_vald": 12.0,
    }
    assert a.non_numeriques == 1
    b = validations.lire_texte(pv)
    assert b.table["nb_vald"].tolist() == [50.0]


def test_decodage_utf16_et_membres_utiles(tmp_path):
    import zipfile

    texte = "JOUR\tLIBELLE_ARRET\tNB_VALD\n01/07/23\tNATION\t7\n"
    chemin = tmp_path / "z.zip"
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("data-rf-2023/2023_S2_NB_FER.txt", texte.encode("utf-16"))
        z.writestr("data-rf-2023/2023_S2_PROFIL_FER.txt", b"x")
        z.writestr("data-rf-2023/2023_T1_NB_FER.xlsx", b"x")
        z.writestr("data-rf-2019.zip", b"x")
        z.writestr("data-rf-2023/2022_S1_NB_FER.txt", b"x")
    with zipfile.ZipFile(chemin) as z:
        noms = [i.filename for i in validations.membres_utiles(z, 2023)]
        assert noms == ["data-rf-2023/2023_S2_NB_FER.txt"]
        assert validations._decoder(z.read(noms[0])) == texte
    table, etapes = (
        validations.lire_archives(tmp_path, range(2023, 2024)) if False else (None, None)
    )


def test_normaliser_nom():
    assert validations.normaliser_nom("Achères-Ville ") == "ACHERES VILLE"
    assert validations.normaliser_nom("Noisy-le-Grand - Mont d'Est") == "NOISY LE GRAND MONT D EST"


def serie(n=96, seed=0, lien=0.0):
    rng = np.random.default_rng(seed)
    mois = pd.date_range("2015-01-01", periods=n, freq="MS")
    choc = rng.normal(0, 0.05, n)
    validations_ = np.exp(15 + 0.01 * np.arange(n) + choc)
    taux = 85 + lien * choc * 100 + rng.normal(0, 0.5, n)
    return pd.DataFrame(
        {"mois": mois, "taux_ponctualite": taux, "validations": validations_, "nb_arrets": 5}
    )


def test_lien_detecte_et_absence_de_lien():
    assert frequentation.lien(serie(lien=1.0))["rho"] > 0.5
    r = frequentation.lien(serie(lien=0.0))
    assert abs(r["rho"]) < 0.3


def test_decalage_et_exclusion_des_mois_de_crise():
    s = serie(lien=1.0)
    assert frequentation.lien(s, sans_covid=True)["nb_mois"] < frequentation.lien(s)["nb_mois"]
    assert frequentation.lien(s, retard_mois=1)["nb_mois"] <= len(s)
    t = frequentation.tous_les_liens(s)
    assert len(t) == 4 and (t["p_holm"] >= t["p"]).all()
