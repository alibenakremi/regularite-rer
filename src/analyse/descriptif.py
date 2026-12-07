"""Statistiques descriptives par ligne et par période."""

from __future__ import annotations

import duckdb
import pandas as pd


def charger_mensuel(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Table propre, triée par ligne puis par mois."""
    df = con.execute("SELECT * FROM regularite_mensuelle ORDER BY ligne, mois").df()
    df["mois"] = pd.to_datetime(df["mois"])
    return df


def resume(df: pd.DataFrame, par: list[str] | str = "ligne") -> pd.DataFrame:
    """Effectif, moyenne, médiane, dispersion et extrêmes du taux de ponctualité."""
    stats = df.groupby(par)["taux_ponctualite"].agg(
        nb_mois="count",
        moyenne="mean",
        mediane="median",
        ecart_type="std",
        q1=lambda s: s.quantile(0.25),
        q3=lambda s: s.quantile(0.75),
        minimum="min",
        maximum="max",
    )
    return stats.reset_index()
