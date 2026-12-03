# Régularité du RER A et E

> Projet en cours : seule la structure du dépôt est en place pour l'instant.

## Question de départ

La régularité des RER A et E se dégrade-t-elle, et qu'est-ce qui l'explique ?

Sous-questions :

1. Comment évolue la régularité de chaque ligne dans le temps (tendance, saisonnalité, ruptures) ?
2. Quels jours et quelles périodes sont critiques (jour de la semaine, vacances scolaires, météo) ?
3. La fréquentation (validations) est-elle liée à la régularité ?
4. Peut-on prévoir la régularité du mois ou du jour suivant mieux qu'une règle naïve ?

## Données

Les sources envisagées (régularité SNCF / Transilien, validations Île-de-France Mobilités,
météo Météo-France, calendrier scolaire) restent à vérifier : couverture réelle des lignes A et E,
période, granularité, licence. Le résultat de cette vérification sera consigné dans
`docs/sources.md`, et le périmètre ajusté si une source ne couvre pas ce qui était prévu.

Les données brutes ne sont jamais versionnées : elles sont téléchargées dans `data/`.

## Stack

Python, pandas, DuckDB, statsmodels, scikit-learn, matplotlib, Streamlit, pytest, ruff.

## Structure du projet

```
src/
  collecte/    un script idempotent par source
  nettoyage/   fonctions de nettoyage testées
  analyse/     fonctions d'analyse réutilisables
sql/           schéma de la base et requêtes d'agrégation
tests/         tests pytest
notebooks/     exploration (appellent src/, ne contiennent pas de logique)
figures/       figures exportées
docs/          sources, nettoyage, dictionnaire des données, rapport
data/          données brutes et base locale (ignorées par Git)
```

## Lancer le projet

```bash
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Résultats

À venir.

## Limites et pistes d'amélioration

À venir.
