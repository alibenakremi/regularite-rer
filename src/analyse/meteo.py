"""Lien entre la ponctualité et la météo, les vacances et les jours fériés (mois par mois)."""

from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

from src.analyse import anomalies

METEO = (
    "pluie_totale_mm",
    "jours_pluie",
    "jours_forte_pluie",
    "temperature_moyenne",
    "jours_gel",
    "jours_chaleur",
    "vent_max_moyen",
    "jours_vent_fort",
)
CALENDRIER = ("jours_vacances", "jours_feries_semaine")


def charger_donnees(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Ponctualité et contexte du mois, une ligne par (mois, ligne)."""
    df = con.execute(
        """
        SELECT r.*, c.* EXCLUDE (mois)
        FROM regularite_mensuelle AS r
        JOIN contexte_mensuel AS c USING (mois)
        ORDER BY r.ligne, r.mois
        """
    ).df()
    df["mois"] = pd.to_datetime(df["mois"])
    return df


def holm(p_values: list[float]) -> list[float]:
    """Correction de Holm-Bonferroni des p-values (même ordre qu'en entrée)."""
    m = len(p_values)
    ordre = np.argsort(p_values)
    ajustees = np.empty(m)
    maximum = 0.0
    for rang, i in enumerate(ordre):
        maximum = max(maximum, min(1.0, (m - rang) * p_values[i]))
        ajustees[i] = maximum
    return ajustees.tolist()


def _sans_effet_du_mois(valeurs: pd.Series, mois: pd.Series) -> pd.Series:
    """Retire la moyenne du mois de l'année : la saison ne crée pas de fausse corrélation."""
    return valeurs - valeurs.groupby(mois).transform("mean")


def correlations(serie: pd.DataFrame, variables: tuple[str, ...]) -> pd.DataFrame:
    """Corrélations de Spearman entre l'écart de ponctualité et chaque variable.

    - L'écart est celui du mois à la médiane des mois voisins : il retire les changements de
      niveau de long terme (voir src/analyse/anomalies.py).
    - Écart et variable sont ensuite corrigés du mois de l'année (saisonnalité).
    - Les p-values sont corrigées par Holm, car plusieurs variables sont testées.
    """
    serie = serie.sort_values("mois").reset_index(drop=True)
    ecart = anomalies.scores_robustes(serie[["mois", "taux_ponctualite"]])["ecart"]
    mois_annee = serie["mois"].dt.month
    lignes = []
    for variable in variables:
        garde = serie[variable].notna()
        y = _sans_effet_du_mois(ecart[garde], mois_annee[garde])
        x = _sans_effet_du_mois(serie.loc[garde, variable].astype(float), mois_annee[garde])
        rho, p = stats.spearmanr(x, y)
        lignes.append({"variable": variable, "nb_mois": int(garde.sum()), "rho": rho, "p": p})
    resultat = pd.DataFrame(lignes)
    resultat["p_holm"] = holm(resultat["p"].tolist())
    return resultat


EXTREMES = ("pluie_totale_mm", "jours_forte_pluie", "jours_gel", "jours_chaleur", "jours_vent_fort")


def mois_a_meteo_extreme(serie: pd.DataFrame, centile: float = 0.8) -> pd.Series:
    """Vrai si au moins une variable dépasse le centile du même mois calendaire (et vaut > 0).

    La comparaison se fait entre mois de même numéro (tous les novembre entre eux, etc.) pour ne
    pas confondre extrême et saison.
    """
    serie = serie.reset_index(drop=True)
    mois = serie["mois"].dt.month
    extreme = pd.Series(False, index=serie.index)
    for variable in EXTREMES:
        seuil = serie.groupby(mois)[variable].transform(lambda s: s.quantile(centile))
        extreme |= (serie[variable] > seuil) & (serie[variable] > 0)
    return extreme


def critiques_et_extremes(donnees: pd.DataFrame, centile: float = 0.8) -> dict[str, float]:
    """Les mois critiques ont-ils plus souvent une météo extrême que les autres mois ?

    Test exact de Fisher (unilatéral) sur les deux lignes réunies. Un mois ordinaire a déjà une
    forte chance de dépasser un centile sur l'une des cinq variables : on compare donc aux autres
    mois, pas à zéro.
    """
    lignes = []
    for _, serie in donnees.groupby("ligne"):
        serie = serie.sort_values("mois").reset_index(drop=True)
        critiques = set(anomalies.mois_critiques(serie[["mois", "taux_ponctualite"]])["mois"])
        lignes.append(
            pd.DataFrame(
                {
                    "critique": serie["mois"].isin(critiques),
                    "extreme": mois_a_meteo_extreme(serie, centile),
                }
            )
        )
    t = pd.concat(lignes)
    a = int((t.critique & t.extreme).sum())
    b = int((t.critique & ~t.extreme).sum())
    c = int((~t.critique & t.extreme).sum())
    d = int((~t.critique & ~t.extreme).sum())
    _, p = stats.fisher_exact([[a, b], [c, d]], alternative="greater")
    return {
        "mois_critiques": a + b,
        "critiques_avec_extreme": a,
        "part_critiques": a / (a + b),
        "part_autres": c / (c + d),
        "p_fisher": float(p),
    }
