from src import stockage

CSV = (
    "﻿Date;Service;Ligne;Nom de la ligne;Taux de ponctualité;"
    "Nombre de voyageurs à l'heure pour un voyageur en retard\n"
    "2026-11;RER;A;RER A;86.422;6.365\n"
    "2026-11;RER;E;RER E;93.1;13.5\n"
    "2026-10;RER;A;RER A;;\n"
)


def test_chargement_et_idempotence(tmp_path):
    csv = tmp_path / "m.csv"
    csv.write_text(CSV, encoding="utf-8")
    con = stockage.connecter(tmp_path / "t.duckdb")
    stockage.creer_schema(con)
    assert stockage.charger_regularite_mensuelle(con, csv) == 3
    assert stockage.charger_regularite_mensuelle(con, csv) == 3  # pas de doublons
    ligne = con.execute(
        "SELECT taux_ponctualite FROM regularite_mensuelle_brut "
        "WHERE date_mois='2026-11' AND ligne='A'"
    ).fetchone()
    assert ligne[0] == 86.422
    manquant = con.execute(
        "SELECT count(*) FROM regularite_mensuelle_brut WHERE taux_ponctualite IS NULL"
    ).fetchone()
    assert manquant[0] == 1


def test_table_propre(tmp_path):
    csv = tmp_path / "m.csv"
    csv.write_text(CSV, encoding="utf-8")
    con = stockage.connecter(tmp_path / "t.duckdb")
    stockage.creer_schema(con)
    stockage.charger_regularite_mensuelle(con, csv)
    etapes = stockage.construire_regularite_propre(con)
    stockage.construire_regularite_propre(con)  # idempotent
    assert con.execute("SELECT count(*) FROM regularite_mensuelle").fetchone()[0] == 2
    assert etapes[3].lignes_touchees == 1  # le taux manquant de 2026-10
