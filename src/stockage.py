"""Stockage DuckDB : création du schéma et chargement des données brutes."""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb

from src import config
from src.collecte.regularite_mensuelle import FICHIER as CSV_MENSUEL
from src.nettoyage.regularite import nettoyer
from src.nettoyage.validation import valider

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


def main() -> None:
    from src.collecte.utils import configurer_journal

    configurer_journal()
    con = connecter()
    creer_schema(con)
    charger_regularite_mensuelle(con)
    construire_regularite_propre(con)
    con.close()


if __name__ == "__main__":
    main()
