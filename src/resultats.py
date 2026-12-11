"""Recalcule tous les chiffres du projet à partir de la base.

Usage : python -m src.main && python -m src.resultats
"""

from __future__ import annotations

import json
import os

import pandas as pd

from src import config, stockage
from src.analyse import (
    anomalies,
    comparaison,
    descriptif,
    explicatif,
    meteo,
    prevision,
    ruptures,
    saisonnalite,
    tendance,
)

PERIODES_TENDANCE = ("2013-01-01", "2019-01-01", "2022-01-01")


def calculer(df: pd.DataFrame) -> dict:
    """Tous les résultats sous forme de dictionnaire sérialisable."""
    resultats: dict = {
        "dernier_mois": df["mois"].max().strftime("%Y-%m"),
        "comparaison": comparaison.comparer(df),
        "meteo_mois_critiques": meteo.critiques_et_extremes(df),
        "lignes": {},
    }
    for ligne in config.LIGNES:
        serie = df[df["ligne"] == ligne]
        previsions = prevision.validation_glissante(serie, prevision.MODELES)
        resultats["lignes"][ligne] = {
            "resume": descriptif.resume(serie).drop(columns="ligne").iloc[0].to_dict(),
            "tendances": {
                debut[:4]: tendance.tendance_lineaire(serie[serie["mois"] >= debut])
                for debut in PERIODES_TENDANCE
            },
            "stl": saisonnalite.forces(saisonnalite.decomposer(serie)),
            "paliers": ruptures.segments(serie).to_dict("records"),
            "mois_critiques": anomalies.mois_critiques(serie)["mois"].tolist(),
            "effet_du_mois": comparaison.effet_du_mois(serie),
            "correlations_meteo": meteo.correlations(serie, meteo.METEO + meteo.CALENDRIER).to_dict(
                "records"
            ),
            "modele": {
                "tendance_mois_meteo": explicatif.ajuster(serie),
                "effets_annee_mois_meteo": explicatif.ajuster(serie, effets_annee=True),
                "depuis_2017_avec_calendrier": explicatif.ajuster(
                    serie[serie["mois"] >= "2017-09-01"],
                    explicatif.METEO_MODELE + explicatif.CALENDRIER_MODELE,
                ),
            },
            "prevision": prevision.erreurs(previsions).to_dict("records"),
        }
    return resultats


def _arrondir(valeur):
    if isinstance(valeur, dict):
        return {cle: _arrondir(v) for cle, v in valeur.items()}
    if isinstance(valeur, list):
        return [_arrondir(v) for v in valeur]
    if isinstance(valeur, pd.Timestamp):
        return valeur.strftime("%Y-%m")
    if isinstance(valeur, float):
        return float(f"{valeur:.4g}")
    return valeur


def main() -> None:
    con = stockage.connecter()
    try:
        df = meteo.charger_donnees(con)
    finally:
        con.close()
    texte = json.dumps(_arrondir(calculer(df)), ensure_ascii=False, separators=(",", ":"))
    print(texte)
    if os.environ.get("GITHUB_ACTIONS"):
        # Affiche aussi les résultats sur la page de l'exécution GitHub.
        print(f"::notice title=Résultats::{texte}")


if __name__ == "__main__":
    main()
