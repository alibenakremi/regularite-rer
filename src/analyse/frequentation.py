"""Lien entre la fréquentation (validations) et la ponctualité, mois par mois.

Indicateur : validations dans les gares où la ligne est la seule ligne ferrée (voir
sql/05_frequentation.sql). Ce n'est pas la fréquentation de la ligne entière : il manque les
gares de correspondance, et la période utilisable s'arrête fin 2022.
"""

from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

from src.analyse import anomalies, meteo
from src.analyse.series import sans_effet_du_mois

DEBUT_COVID = pd.Timestamp("2020-03-01")
FIN_COVID = pd.Timestamp("2021-12-01")


def charger_frequentation(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Validations mensuelles par ligne, jointes à la ponctualité (mois communs seulement)."""
    df = con.execute(
        """
        SELECT r.mois, r.ligne, r.taux_ponctualite, f.validations, f.nb_arrets
        FROM regularite_mensuelle AS r
        JOIN frequentation_mensuelle AS f USING (mois, ligne)
        ORDER BY r.ligne, r.mois
        """
    ).df()
    df["mois"] = pd.to_datetime(df["mois"])
    return df


def ecarts(serie: pd.DataFrame, retard_mois: int = 0) -> pd.DataFrame:
    """Écart de la ponctualité et de la fréquentation à leur niveau habituel du moment.

    Chaque grandeur est comparée à la médiane des mois voisins (±12 mois), ce qui retire les
    tendances et les chocs de long terme (dont la baisse de 2020), puis corrigée du mois de
    l'année. La fréquentation est prise en logarithme : l'écart est alors relatif.
    `retard_mois` décale la ponctualité : avec 1, on compare la fréquentation d'un mois à la
    ponctualité du mois précédent.
    """
    serie = serie.sort_values("mois").reset_index(drop=True)
    ponctualite = serie[["mois", "taux_ponctualite"]]
    log_validations = serie.assign(taux_ponctualite=np.log(serie["validations"]))[
        ["mois", "taux_ponctualite"]
    ]  # la fonction d'écart attend cette colonne ; il s'agit ici du logarithme des validations
    e_ponctualite = anomalies.scores_robustes(ponctualite).set_index("mois")["ecart"]
    e_validations = anomalies.scores_robustes(log_validations).set_index("mois")["ecart"]
    if retard_mois:
        e_ponctualite = e_ponctualite.shift(retard_mois, freq="MS")
    out = pd.concat(
        {"ponctualite": e_ponctualite, "validations": e_validations}, axis=1, sort=True
    ).dropna()
    mois_annee = out.index.month.to_series(index=out.index)
    return pd.DataFrame(
        {col: sans_effet_du_mois(out[col], mois_annee) for col in out.columns}
    ).reset_index(names="mois")


def lien(serie: pd.DataFrame, sans_covid: bool = False, retard_mois: int = 0) -> dict[str, float]:
    """Corrélation de Spearman entre les deux écarts."""
    e = ecarts(serie, retard_mois)
    if sans_covid:
        e = e[(e["mois"] < DEBUT_COVID) | (e["mois"] > FIN_COVID)]
    rho, p = stats.spearmanr(e["validations"], e["ponctualite"])
    return {"nb_mois": len(e), "rho": float(rho), "p": float(p)}


def tous_les_liens(serie: pd.DataFrame) -> pd.DataFrame:
    """Quatre variantes (avec ou sans mois de crise sanitaire, avec ou sans décalage d'un mois)."""
    lignes = []
    for sans_covid in (False, True):
        for retard in (0, 1):
            lignes.append(
                {"sans_covid": sans_covid, "retard_mois": retard} | lien(serie, sans_covid, retard)
            )
    resultat = pd.DataFrame(lignes)
    resultat["p_holm"] = meteo.holm(resultat["p"].tolist())
    return resultat
