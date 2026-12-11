"""Tableau de bord Streamlit : ponctualité des RER A et E.

Lancer : streamlit run src/dashboard.py
(les données doivent exister : python -m src.main)
"""

from __future__ import annotations

import os
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

from src import config
from src.analyse import anomalies, comparaison, meteo, ruptures

COLONNES_CRITIQUES = {
    "mois": "Mois",
    "taux_ponctualite": "Ponctualité (%)",
    "reference": "Niveau habituel (%)",
    "ecart": "Écart",
    "score": "Score",
    "pluie_totale_mm": "Pluie (mm)",
    "jours_gel": "Jours de gel",
    "jours_chaleur": "Jours ≥ 30 °C",
    "jours_vent_fort": "Jours de vent fort",
}
COULEURS = {"A": "#D55E00", "E": "#7B3F99"}
ECHELLE = alt.Scale(domain=list(COULEURS), range=list(COULEURS.values()))
MOIS = [
    "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc.",
]  # fmt: skip


def chemin_base() -> Path:
    return Path(os.environ.get("REGULARITE_DB", config.DB_PATH))


@st.cache_data(show_spinner=False)
def charger(chemin: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Table ponctualité et contexte, et moyennes glissantes. Mise en cache par fichier."""
    con = duckdb.connect(chemin, read_only=True)
    try:
        donnees = meteo.charger_donnees(con)
        glissante = con.execute("SELECT * FROM regularite_glissante ORDER BY ligne, mois").df()
    finally:
        con.close()
    glissante["mois"] = pd.to_datetime(glissante["mois"])
    return donnees, glissante


def graphique_evolution(glissante: pd.DataFrame) -> alt.Chart:
    base = alt.Chart(glissante).encode(
        x=alt.X("mois:T", title=None),
        color=alt.Color("ligne:N", scale=ECHELLE, title="Ligne"),
    )
    mensuel = base.mark_line(opacity=0.35).encode(
        y=alt.Y("taux_ponctualite:Q", title="Ponctualité (%)", scale=alt.Scale(zero=False)),
        tooltip=["mois:T", "ligne:N", alt.Tooltip("taux_ponctualite:Q", format=".1f")],
    )
    lisse = base.mark_line(strokeWidth=3).encode(
        y="moyenne_12m:Q",
        tooltip=[
            "mois:T",
            "ligne:N",
            alt.Tooltip("moyenne_12m:Q", format=".1f", title="moy. 12 mois"),
        ],
    )
    return (mensuel + lisse).properties(height=340)


def graphique_saison(donnees: pd.DataFrame) -> alt.Chart:
    t = donnees.assign(mois_annee=donnees["mois"].dt.month)
    mediane = t.groupby(["ligne", "mois_annee"], as_index=False)["taux_ponctualite"].median()
    mediane["nom"] = mediane["mois_annee"].map(lambda m: MOIS[m - 1])
    return (
        alt.Chart(mediane)
        .mark_line(point=True)
        .encode(
            x=alt.X("nom:N", sort=MOIS, title=None),
            y=alt.Y("taux_ponctualite:Q", title="Médiane (%)", scale=alt.Scale(zero=False)),
            color=alt.Color("ligne:N", scale=ECHELLE),
            tooltip=["ligne:N", "nom:N", alt.Tooltip("taux_ponctualite:Q", format=".1f")],
        )
        .properties(height=300)
    )


def graphique_carte(donnees: pd.DataFrame) -> alt.Chart:
    t = donnees.assign(annee=donnees["mois"].dt.year, mois_annee=donnees["mois"].dt.month)
    t["nom"] = t["mois_annee"].map(lambda m: MOIS[m - 1])
    return (
        alt.Chart(t)
        .mark_rect()
        .encode(
            x=alt.X("nom:N", sort=MOIS, title=None),
            y=alt.Y("annee:O", title=None),
            color=alt.Color("taux_ponctualite:Q", scale=alt.Scale(scheme="viridis"), title="%"),
            tooltip=["annee:O", "nom:N", alt.Tooltip("taux_ponctualite:Q", format=".1f")],
        )
        .properties(height=320)
    )


def mois_critiques_avec_meteo(serie: pd.DataFrame) -> pd.DataFrame:
    """Mois critiques d'une ligne, avec le contexte météo du mois."""
    critiques = anomalies.mois_critiques(serie[["mois", "taux_ponctualite"]])
    colonnes = ["mois", "pluie_totale_mm", "jours_gel", "jours_chaleur", "jours_vent_fort"]
    return critiques.merge(serie[colonnes], on="mois", how="left")


def main() -> None:
    st.set_page_config(page_title="Régularité RER A et E", layout="wide")
    st.title("Régularité des RER A et E")
    st.caption(
        "Part des voyageurs arrivant avec moins de 5 minutes de retard, par mois. "
        "Source : SNCF Voyageurs. RER A : partie exploitée par la SNCF uniquement."
    )

    chemin = chemin_base()
    if not chemin.exists():
        st.error(f"Base introuvable : {chemin}. Lancez d'abord `python -m src.main`.")
        st.stop()
    donnees, glissante = charger(str(chemin))

    with st.sidebar:
        st.header("Filtres")
        lignes = st.multiselect("Ligne", list(config.LIGNES), default=list(config.LIGNES))
        premier, dernier = (
            donnees["mois"].min().to_pydatetime(),
            donnees["mois"].max().to_pydatetime(),
        )
        debut, fin = st.slider(
            "Période", premier, dernier, (premier, dernier), format="MM/YYYY", key="periode"
        )
    if not lignes:
        st.info("Choisissez au moins une ligne.")
        st.stop()

    def filtrer(df: pd.DataFrame) -> pd.DataFrame:
        return df[df["ligne"].isin(lignes) & df["mois"].between(debut, fin)]

    d, g = filtrer(donnees), filtrer(glissante)
    if d.empty:
        st.warning("Aucune donnée sur cette période.")
        st.stop()

    colonnes = st.columns(len(lignes))
    for colonne, ligne in zip(colonnes, lignes, strict=True):
        s = d[d["ligne"] == ligne]
        pire = s.loc[s["taux_ponctualite"].idxmin()]
        colonne.metric(f"RER {ligne} : moyenne", f"{s['taux_ponctualite'].mean():.1f} %")
        colonne.caption(
            f"médiane {s['taux_ponctualite'].median():.1f} % · pire mois "
            f"{pire['mois']:%m/%Y} ({pire['taux_ponctualite']:.1f} %)"
        )

    onglets = st.tabs(["Évolution", "Saisonnalité", "Paliers", "Mois critiques", "A contre E"])
    with onglets[0]:
        st.altair_chart(graphique_evolution(g), width="stretch")
        st.caption(
            "Trait fin : valeur mensuelle. Trait épais : moyenne sur 12 mois. Les mois absents de "
            "la source (2019-12, 2020-01, 2020-04, 2020-05) ne sont pas remplis."
        )
    with onglets[1]:
        gauche, droite = st.columns(2)
        gauche.subheader("Médiane selon le mois")
        gauche.altair_chart(graphique_saison(d), width="stretch")
        droite.subheader("Carte année × mois")
        ligne_carte = droite.selectbox("Ligne de la carte", lignes)
        droite.altair_chart(graphique_carte(d[d["ligne"] == ligne_carte]), width="stretch")
    with onglets[2]:
        for ligne in lignes:
            serie = donnees[donnees["ligne"] == ligne]
            paliers = ruptures.segments(serie)
            st.subheader(f"RER {ligne}")
            tableau = paliers.assign(
                debut=paliers["debut"].dt.strftime("%Y-%m"), fin=paliers["fin"].dt.strftime("%Y-%m")
            ).rename(
                columns={"debut": "Début", "fin": "Fin", "nb_mois": "Mois", "moyenne": "Niveau (%)"}
            )
            st.dataframe(tableau.round({"Niveau (%)": 1}), hide_index=True)
        st.caption("Paliers calculés sur toute la série, quel que soit le filtre de période.")
    with onglets[3]:
        for ligne in lignes:
            serie = donnees[donnees["ligne"] == ligne].reset_index(drop=True)
            critiques = mois_critiques_avec_meteo(serie)
            critiques = critiques[critiques["mois"].between(debut, fin)]
            st.subheader(f"RER {ligne}")
            if critiques.empty:
                st.write("Aucun mois critique sur la période.")
                continue
            st.dataframe(
                critiques.assign(mois=critiques["mois"].dt.strftime("%Y-%m"))
                .rename(
                    columns={
                        "mois": "Mois",
                        "taux_ponctualite": "Ponctualité (%)",
                        "reference": "Niveau habituel (%)",
                        "ecart": "Écart",
                        "score": "Score",
                        "pluie_totale_mm": "Pluie (mm)",
                        "jours_gel": "Jours de gel",
                        "jours_chaleur": "Jours ≥ 30 °C",
                        "jours_vent_fort": "Jours de vent fort",
                    }
                )
                .round(1),
                hide_index=True,
            )
        st.caption(
            "Mois nettement sous le niveau des 12 mois voisins (score robuste < -2,5). "
            "La météo est celle de Paris-Montsouris : contexte, pas cause démontrée."
        )
    with onglets[4]:
        r = comparaison.comparer(donnees[donnees["mois"].between(debut, fin)])
        st.write(
            f"Sur **{r['nb_mois']} mois** communs, le RER E est devant le RER A dans "
            f"**{r['part_mois_premiere_devant']:.0%}** des mois, avec un écart médian de "
            f"**{r['ecart_median']:.1f} points** (delta de Cliff {r['delta_cliff']:.2f})."
        )
        st.caption(
            f"Test de Wilcoxon apparié : p = {r['p_wilcoxon_apparie']:.2g}. "
            "Mois successifs corrélés : p-value indicative."
        )


main()
