# Régularité du RER A et E

> Projet en cours : la chaîne de données (collecte, base, nettoyage, validation) fonctionne ; les analyses arrivent.

## Question de départ

La régularité des RER A et E se dégrade-t-elle, et qu'est-ce qui l'explique ?

Sous-questions :

1. Comment évolue la régularité de chaque ligne dans le temps (tendance, saisonnalité, ruptures) ?
2. Quels jours et quelles périodes sont critiques (jour de la semaine, vacances scolaires, météo) ?
3. La fréquentation (validations) est-elle liée à la régularité ?
4. Peut-on prévoir la régularité du mois ou du jour suivant mieux qu'une règle naïve ?

## Données

Sources vérifiées le 2026-12-07, détail dans [`docs/sources.md`](docs/sources.md) :

- **Ponctualité mensuelle Transilien** (SNCF Voyageurs, ODbL) : RER A et E, mois par mois de 2013-01 à 2026-11. C'est la source principale. Pour le RER A, seule la partie exploitée par la SNCF est comptée.
- **Régularité quotidienne SNCF** : archive de 85 jours (2019-2020), trop lacunaire pour une série.
- **Validations IDFM** : par arrêt, sans colonne « ligne », seulement quatre trimestres trouvés (2025-T3 à 2026-T2).
- **Météo-France** quotidienne : station Paris-Montsouris disponible.
- **Calendrier** (vacances, fériés) : pas encore vérifié.

La régularité n'existant qu'au mois, le périmètre est réduit : pas d'analyse par jour de la semaine, et le lien avec la fréquentation reste incertain.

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
python -m src.main          # télécharge, charge, nettoie, valide
pytest
```

## Résultats

À venir.

## Limites et pistes d'amélioration

À venir.
