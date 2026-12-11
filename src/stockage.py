"""Stockage DuckDB : création du schéma et chargement des données brutes."""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb
import pandas as pd

from src import config
from src.collecte.regularite_mensuelle import FICHIER as CSV_MENSUEL
from src.nettoyage import calendrier as nettoyage_calendrier
from src.nettoyage import meteo as nettoyage_meteo
from src.nettoyage import validations as nettoyage_validations
from src.nettoyage.regularite import nettoyer
from src.nettoyage.validation import valider, valider_meteo

journal = logging.getLogger(__name__)


def connecter(chemin: Path = config.DB_PATH) -> duckdb.DuckDBPyConnection:
    """Ouvre (et crée si besoin) la base locale."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(chemin))


def creer_schema(con: duckdb.DuckDBPyConnection) -> None:
    """Exécute tous les scripts sql/*.sql dans l'ordre alphabétique."""
    for script in sorted(config.SQL_DIR.glob("*.sql")):
        journal.info("Schéma : %s", script.name)
        con.execute(script.read_text(encoding="utf-8"))


def charger_regularite_mensuelle(con: duckdb.DuckDBPyConnection, csv: Path = CSV_MENSUEL) -> int:
    """Recharge la table brute depuis le CSV. Idempotent : la table est vidée avant."""
    con.execute("DELETE FROM regularite_mensuelle_brut")
    con.execute(
        """
        INSERT INTO regularite_mensuelle_brut
        SELECT * FROM read_csv(?, delim=';', header=true, encoding='utf-8',
            columns={
                'date_mois': 'VARCHAR', 'service': 'VARCHAR', 'ligne': 'VARCHAR',
                'nom_ligne': 'VARCHAR', 'taux_ponctualite': 'DOUBLE',
                'voyageurs_a_l_heure_pour_un_en_retard': 'DOUBLE'
            })
        """,
        [str(csv)],
    )
    n = con.execute("SELECT count(*) FROM regularite_mensuelle_brut").fetchone()[0]
    journal.info("regularite_mensuelle_brut : %d lignes", n)
    return n


def construire_regularite_propre(con: duckdb.DuckDBPyConnection) -> list:
    """Nettoie la table brute et recharge regularite_mensuelle. Retourne le rapport par étape."""
    brut = con.execute("SELECT * FROM regularite_mensuelle_brut").df()
    propre, etapes = nettoyer(brut)
    valider(propre)  # échoue avant d'écrire quoi que ce soit
    con.execute("DELETE FROM regularite_mensuelle")
    con.register("propre_df", propre)
    con.execute("INSERT INTO regularite_mensuelle SELECT * FROM propre_df")
    con.unregister("propre_df")
    for etape in etapes:
        journal.info("Nettoyage : %s -> %d", etape.nom, etape.lignes_touchees)
    journal.info("regularite_mensuelle : %d lignes", len(propre))
    return etapes


def charger_meteo(con: duckdb.DuckDBPyConnection, dossier: Path = config.RAW_DIR) -> list:
    """Lit les fichiers météo bruts, nettoie, valide et recharge meteo_quotidienne."""
    colonnes = ["NUM_POSTE", *nettoyage_meteo.COLONNES]
    brut = pd.concat(
        pd.read_csv(f, sep=";", usecols=colonnes, dtype={"NUM_POSTE": str})
        for f in sorted(dossier.glob("meteo_75_*.csv.gz"))
    )
    propre, etapes = nettoyage_meteo.nettoyer(brut)
    valider_meteo(propre)
    con.execute("DELETE FROM meteo_quotidienne")
    con.register("meteo_df", propre)
    con.execute("INSERT INTO meteo_quotidienne SELECT * FROM meteo_df")
    con.unregister("meteo_df")
    for etape in etapes:
        journal.info("Météo : %s -> %d", etape.nom, etape.lignes_touchees)
    journal.info("meteo_quotidienne : %d jours", len(propre))
    return etapes


def charger_calendrier(con: duckdb.DuckDBPyConnection, dossier: Path = config.RAW_DIR) -> list:
    """Charge les vacances scolaires et les jours fériés."""
    brut = pd.read_csv(dossier / "vacances_scolaires_paris.csv", sep=";", encoding="utf-8-sig")
    vacances, etapes = nettoyage_calendrier.preparer_vacances(brut)
    feries = nettoyage_calendrier.lire_feries(dossier / "jours_feries")
    for table, df in (("vacances_scolaires", vacances), ("jours_feries", feries)):
        con.execute(f"DELETE FROM {table}")
        con.register("calendrier_df", df)
        con.execute(f"INSERT INTO {table} SELECT * FROM calendrier_df")
        con.unregister("calendrier_df")
        journal.info("%s : %d lignes", table, len(df))
    for etape in etapes:
        journal.info("Calendrier : %s -> %d", etape.nom, etape.lignes_touchees)
    return etapes


def charger_frequentation(
    con: duckdb.DuckDBPyConnection,
    dossier: Path = config.RAW_DIR / "validations",
    annees: range = range(2015, 2025),
) -> list:
    """Charge les validations quotidiennes par arrêt (2015-2024) et le référentiel des lignes."""
    quotidien, etapes = nettoyage_validations.lire_archives(dossier, annees)
    referentiel = nettoyage_validations.preparer_referentiel(
        pd.read_csv(dossier / "arrets_lignes.csv", sep=";", dtype=str)
    )
    for table, df in (("validations_quotidiennes", quotidien), ("arrets_lignes", referentiel)):
        con.execute(f"DELETE FROM {table}")
        con.register("frequentation_df", df)
        con.execute(f"INSERT INTO {table} SELECT * FROM frequentation_df")
        con.unregister("frequentation_df")
        journal.info("%s : %d lignes", table, len(df))
    for etape in etapes:
        journal.info("Validations : %s -> %d", etape.nom, etape.lignes_touchees)
    return etapes


def main() -> None:
    from src.collecte.utils import configurer_journal

    configurer_journal()
    con = connecter()
    creer_schema(con)
    charger_regularite_mensuelle(con)
    construire_regularite_propre(con)
    charger_meteo(con)
    charger_calendrier(con)
    charger_frequentation(con)
    con.close()


if __name__ == "__main__":
    main()
