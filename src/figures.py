"""Figures du projet, exportées dans figures/.

Usage : python -m src.figures
"""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src import config, stockage  # noqa: E402
from src.analyse import anomalies, descriptif, prevision, ruptures  # noqa: E402
from src.analyse.series import serie_reguliere  # noqa: E402

journal = logging.getLogger(__name__)

COULEURS = {"A": "#D55E00", "E": "#7B3F99"}
SOURCE = "Source : SNCF Voyageurs, ponctualité mensuelle Transilien (RER A : partie SNCF)."
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]  # fmt: skip


def _serie(df: pd.DataFrame, ligne: str) -> pd.DataFrame:
    return df[df["ligne"] == ligne].sort_values("mois")


def _observee(serie: pd.DataFrame) -> pd.Series:
    """Série mensuelle avec des vides (NaN) aux mois absents : la courbe s'interrompt."""
    return serie.set_index("mois")["taux_ponctualite"].asfreq("MS")


def _deux_panneaux(titre: str):
    figure, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True, sharey=True)
    figure.suptitle(titre, fontweight="bold")
    return figure, axes


def evolution(df: pd.DataFrame):
    figure, axes = _deux_panneaux("Ponctualité mensuelle et moyenne sur 12 mois")
    for axe, ligne in zip(axes, config.LIGNES, strict=True):
        serie = _observee(_serie(df, ligne))
        axe.plot(serie, color=COULEURS[ligne], alpha=0.4, linewidth=1, label="mensuel")
        glissante = serie.rolling(12, min_periods=8).mean()
        axe.plot(glissante, color=COULEURS[ligne], linewidth=2.2, label="moyenne 12 mois")
        axe.set_title(f"RER {ligne}", loc="left")
        axe.legend(loc="lower right", frameon=False)
    return figure


def paliers(df: pd.DataFrame):
    figure, axes = _deux_panneaux("Changements de niveau détectés")
    for axe, ligne in zip(axes, config.LIGNES, strict=True):
        serie = _serie(df, ligne)
        axe.plot(_observee(serie), color="0.7", linewidth=1)
        for p in ruptures.segments(serie).itertuples():
            axe.hlines(p.moyenne, p.debut, p.fin, color=COULEURS[ligne], linewidth=3)
            milieu = p.debut + (p.fin - p.debut) / 2
            axe.annotate(f"{p.moyenne:.1f} %", (milieu, p.moyenne), xytext=(0, 6),
                         textcoords="offset points", ha="center", fontsize=9)  # fmt: skip
        axe.set_title(f"RER {ligne}", loc="left")
    return figure


def distribution_annuelle(df: pd.DataFrame):
    figure, axes = _deux_panneaux("Dispersion des mois, année par année")
    for axe, ligne in zip(axes, config.LIGNES, strict=True):
        serie = _serie(df, ligne)
        groupes = serie.groupby(serie["mois"].dt.year)["taux_ponctualite"]
        annees, valeurs = zip(*[(a, g.to_numpy()) for a, g in groupes], strict=True)
        boites = axe.boxplot(valeurs, tick_labels=annees, patch_artist=True)
        for boite in boites["boxes"]:
            boite.set(facecolor=COULEURS[ligne], alpha=0.5)
        axe.set_title(f"RER {ligne}", loc="left")
    return figure


def saison(df: pd.DataFrame):
    figure, axe = plt.subplots(figsize=(10, 4.5))
    figure.suptitle("Ponctualité médiane selon le mois de l'année", fontweight="bold")
    for ligne in config.LIGNES:
        serie = _serie(df, ligne)
        mediane = serie.groupby(serie["mois"].dt.month)["taux_ponctualite"].median()
        axe.plot(mediane.index, mediane, "o-", color=COULEURS[ligne], label=f"RER {ligne}")
    axe.set_xticks(range(1, 13), MOIS)
    axe.legend(frameon=False)
    return figure


def ecart_entre_lignes(df: pd.DataFrame):
    figure, axe = plt.subplots(figsize=(10, 4.5))
    figure.suptitle("Écart RER E moins RER A (points)", fontweight="bold")
    table = df.pivot(index="mois", columns="ligne", values="taux_ponctualite").asfreq("MS")
    ecart = table["E"] - table["A"]
    axe.bar(ecart.index, ecart, width=25,
            color=[COULEURS["E"] if v >= 0 else COULEURS["A"] for v in ecart])  # fmt: skip
    axe.axhline(0, color="black", linewidth=0.8)
    axe.text(0.99, 0.95, "au-dessus de 0 : E plus ponctuel", transform=axe.transAxes,
             ha="right", va="top", fontsize=9)  # fmt: skip
    return figure


def mois_critiques(df: pd.DataFrame):
    figure, axes = _deux_panneaux("Mois anormalement mauvais pour leur période")
    for axe, ligne in zip(axes, config.LIGNES, strict=True):
        serie = _serie(df, ligne)
        axe.plot(_observee(serie), color="0.7", linewidth=1)
        reference = anomalies.scores_robustes(serie).set_index("mois")["reference"]
        axe.plot(serie_reguliere(serie).index, reference.reindex(serie_reguliere(serie).index),
                 color="0.35", linewidth=1, linestyle="--", label="niveau habituel")  # fmt: skip
        critiques = anomalies.mois_critiques(serie)
        axe.scatter(critiques["mois"], critiques["taux_ponctualite"], color=COULEURS[ligne],
                    zorder=3, label="mois critique")  # fmt: skip
        for c in critiques.itertuples():
            # Un mois critique qui suit de près un autre est étiqueté au-dessus.
            proche = ((c.mois - critiques["mois"]).dt.days.between(1, 62)).any()
            axe.annotate(f"{c.mois:%m/%Y}", (c.mois, c.taux_ponctualite),
                         xytext=(0, 8 if proche else -12),
                         textcoords="offset points", ha="center", fontsize=8)  # fmt: skip
        axe.set_title(f"RER {ligne}", loc="left")
        axe.legend(loc="lower right", frameon=False)
    return figure


def previsions(df: pd.DataFrame):
    figure, axes = _deux_panneaux("Prévision à un mois, testée sur les 48 derniers mois")
    modeles = {k: prevision.MODELES[k] for k in ("naif_saisonnier", "ets")}
    for axe, ligne in zip(axes, config.LIGNES, strict=True):
        serie = _serie(df, ligne)
        axe.plot(_observee(serie).tail(72), color="0.6", linewidth=1, label="observé")
        resultat = prevision.validation_glissante(serie, modeles)
        mae = prevision.erreurs(resultat).set_index("modele")["mae"]
        for nom, style, etiquette in (
            ("naif_saisonnier", {"color": "0.35", "linestyle": "--"}, "même mois de l'an passé"),
            ("ets", {"color": COULEURS[ligne]}, "lissage exponentiel (ETS)"),
        ):
            courbe = resultat[resultat["modele"] == nom].set_index("mois")["prevu"]
            axe.plot(courbe, linewidth=1.8, label=f"{etiquette} : erreur moyenne {mae[nom]:.1f} pt",
                     **style)  # fmt: skip
        axe.set_title(f"RER {ligne}", loc="left")
        axe.legend(loc="lower left", frameon=False, fontsize=9)
    return figure


FIGURES = {
    "01_evolution": evolution,
    "02_paliers": paliers,
    "03_distribution_annuelle": distribution_annuelle,
    "04_saisonnalite": saison,
    "05_ecart_e_a": ecart_entre_lignes,
    "06_mois_critiques": mois_critiques,
    "07_previsions": previsions,
}


def generer(df: pd.DataFrame, dossier: Path = config.FIGURES_DIR) -> list[Path]:
    """Dessine et enregistre toutes les figures."""
    dossier.mkdir(parents=True, exist_ok=True)
    chemins = []
    for nom, fonction in FIGURES.items():
        figure = fonction(df)
        for axe in figure.axes:
            axe.grid(axis="y", alpha=0.3)
            axe.spines[["top", "right"]].set_visible(False)
        figure.text(0.01, 0.005, SOURCE, fontsize=8, color="0.4")
        figure.tight_layout(rect=(0, 0.02, 1, 1))
        chemin = dossier / f"{nom}.png"
        figure.savefig(chemin, dpi=130)
        plt.close(figure)
        journal.info("Figure : %s", chemin)
        chemins.append(chemin)
    return chemins


def main() -> None:
    from src.collecte.utils import configurer_journal

    configurer_journal()
    con = stockage.connecter()
    try:
        df = descriptif.charger_mensuel(con)
    finally:
        con.close()
    generer(df)


if __name__ == "__main__":
    main()
