# Régularité du RER A et E

> Projet en cours : la chaîne de données fonctionne et les premières analyses sont faites.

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

Résultats intermédiaires, sur la ponctualité mensuelle de 2013-01 à 2026-11 (part des voyageurs
arrivant avec moins de 5 minutes de retard). Pour le RER A, seule la partie SNCF est mesurée.

| | RER A | RER E |
|---|---|---|
| Moyenne 2013-2026 | 82,9 % | 92,8 % |
| Médiane | 85,7 % | 93,3 % |
| Écart-type | 7,7 points | 2,5 points |
| Niveau du dernier palier détecté | 87,7 % depuis 2018-08 | 90,0 % depuis 2024-12 |
| Pire mois par rapport à sa période | 2023-11 (75,6 %) | 2018-02 (81,5 %) |

- **Le RER A s'est redressé** : un creux à 71,6 % en moyenne de 2014-06 à 2017-07, puis une
  remontée en deux temps.
- **Le RER E s'est dégradé récemment** : environ 93 % pendant onze ans, 90 % depuis fin 2024.
- **L'écart entre les deux lignes s'est presque refermé** : E devant A de 17 points en médiane
  avant 2019, de 1 point depuis 2025 (différence non significative au seuil de 5 %, 23 mois).
- **Saisonnalité** : le mois de l'année joue sur le RER A (p = 0,009), pas de façon établie sur
  le RER E (p = 0,095).

Ces analyses décrivent **quand** la ponctualité change, pas **pourquoi** : aucune variable
explicative (météo, travaux, fréquentation) n'est encore croisée avec les données.

## Limites et pistes d'amélioration

- Données mensuelles et à l'échelle de la ligne : rien sur les jours, les heures ou les branches.
- RER A : partie exploitée par la SNCF uniquement.
- Quatre mois absents de la source (2019-12, 2020-01, 2020-04, 2020-05), non imputés.
- Les tests statistiques supposent des mois indépendants, ce qui n'est pas le cas : les p-values
  sont des ordres de grandeur.
- À venir : tendance avec intervalle de confiance, décomposition saisonnière, météo, calendrier,
  modèle explicatif, prévision, figures et tableau de bord.
