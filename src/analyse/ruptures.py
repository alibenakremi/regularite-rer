"""Changements de niveau d'une série mensuelle."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _somme_carres(valeurs: np.ndarray) -> float:
    return float(((valeurs - valeurs.mean()) ** 2).sum())


def detecter_ruptures(
    valeurs: np.ndarray, taille_min: int = 12, penalite: float | None = None
) -> list[int]:
    """Changements de niveau par segmentation binaire.

    Retourne les indices de début des nouveaux segments. Une coupure n'est gardée que si elle
    améliore le critère BIC (n log(RSS/n)) de plus que la pénalité, par défaut 3 log(n).
    """
    valeurs = np.asarray(valeurs, dtype=float)
    n_total = len(valeurs)
    penalite = 3 * np.log(n_total) if penalite is None else penalite
    ruptures: list[int] = []

    def couper(debut: int, fin: int) -> None:
        segment = valeurs[debut:fin]
        n = len(segment)
        if n < 2 * taille_min:
            return
        positions = range(taille_min, n - taille_min + 1)
        couts = [_somme_carres(segment[:k]) + _somme_carres(segment[k:]) for k in positions]
        meilleur = int(np.argmin(couts))
        avant, apres = _somme_carres(segment), couts[meilleur]
        gain = n * np.log(max(avant, 1e-12) / max(apres, 1e-12))
        if gain > penalite:
            k = debut + positions[meilleur]
            ruptures.append(k)
            couper(debut, k)
            couper(k, fin)

    couper(0, n_total)
    return sorted(ruptures)


def segments(serie: pd.DataFrame, **options) -> pd.DataFrame:
    """Décrit chaque palier détecté : période, durée et niveau moyen."""
    serie = serie.sort_values("mois").reset_index(drop=True)
    bornes = [0, *detecter_ruptures(serie["taux_ponctualite"].to_numpy(), **options), len(serie)]
    lignes = []
    for debut, fin in zip(bornes[:-1], bornes[1:], strict=True):
        bloc = serie.iloc[debut:fin]
        lignes.append(
            {
                "debut": bloc["mois"].iloc[0],
                "fin": bloc["mois"].iloc[-1],
                "nb_mois": len(bloc),
                "moyenne": float(bloc["taux_ponctualite"].mean()),
            }
        )
    return pd.DataFrame(lignes)
