# Régularité du RER A et E

[![CI](https://github.com/alibenakremi/regularite-rer/actions/workflows/ci.yml/badge.svg)](https://github.com/alibenakremi/regularite-rer/actions/workflows/ci.yml)
[![Reproductibilité](https://github.com/alibenakremi/regularite-rer/actions/workflows/reproductibilite.yml/badge.svg)](https://github.com/alibenakremi/regularite-rer/actions/workflows/reproductibilite.yml)

> Projet en cours : tendance, ruptures, comparaison et prévision sont faites ; l'explication des
> variations (météo, calendrier) reste à faire.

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
python -m src.main          # télécharge, nettoie, valide, dessine les figures
python -m src.resultats     # recalcule tous les chiffres
pytest
```

## Résultats

Ponctualité mensuelle de 2013-01 à 2026-11 : part des voyageurs arrivant avec moins de 5 minutes
de retard. Pour le RER A, seule la partie exploitée par la SNCF est mesurée.

| | RER A | RER E |
|---|---|---|
| Moyenne 2013-2026 | 82,9 % | 92,8 % |
| Tendance 2013-2026 (points/an, IC 95 %) | +1,16 [0,53 ; 1,78] | -0,22 [-0,34 ; -0,09] |
| Tendance depuis 2022 | -0,05 [-0,58 ; 0,48] | -1,01 [-1,29 ; -0,74] |
| Dernier palier détecté | 87,7 % depuis 2018-08 | 90,0 % depuis 2024-12 |
| Pire mois pour sa période | 2023-11 (75,6 %) | 2018-02 (81,5 %) |

**La régularité se dégrade-t-elle ?** Pour le RER E, oui, récemment. Pour le RER A, non : après
un creux entre 2014 et 2018, il s'est redressé puis stagne.

![Ponctualité mensuelle et moyenne sur 12 mois](figures/01_evolution.png)

![Changements de niveau détectés](figures/02_paliers.png)

- **L'écart entre les lignes s'est presque refermé** : E devant A de 17 points en médiane avant
  2019, de 1 point depuis 2025 (différence non significative au seuil de 5 %, 23 mois).
- **Saisonnalité** : le mois joue sur le RER A (p = 0,009), pas de façon établie sur le RER E
  (p = 0,095).

![Ponctualité médiane selon le mois](figures/04_saisonnalite.png)

### Prévision à un mois

Erreur absolue moyenne (points) sur les 48 derniers mois, en validation glissante :

| Modèle | RER A | RER E |
|---|---|---|
| ETS | **2,52** | 1,55 |
| SARIMA (0,1,1)(0,1,1)12 | 2,55 | **1,55** |
| Ridge sur retards | 2,64 | 1,69 |
| Référence : même mois l'an dernier | 3,02 | 2,04 |
| Référence : dernier mois connu | 3,57 | 2,21 |

Les modèles font mieux que les deux règles naïves (17 % d'erreur en moins que « même mois l'an
dernier » pour A, 24 % pour E). Le gain reste modeste et la significativité des écarts n'a pas
été testée.

Autres figures : [dispersion annuelle](figures/03_distribution_annuelle.png),
[écart E − A](figures/05_ecart_e_a.png), [mois critiques](figures/06_mois_critiques.png).

Ces analyses disent **quand** la ponctualité change, pas **pourquoi** : aucune variable
explicative (météo, travaux, fréquentation) n'est encore croisée avec les données.

## Limites et pistes d'amélioration

- Données mensuelles et à l'échelle de la ligne : rien sur les jours, les heures ou les branches.
- RER A : partie exploitée par la SNCF uniquement.
- Quatre mois absents de la source (2019-12, 2020-01, 2020-04, 2020-05), non imputés.
- Les tests statistiques supposent des mois indépendants, ce qui n'est pas le cas : les p-values
  sont des ordres de grandeur.
- La tendance linéaire résume mal une série à paliers : à lire avec les ruptures.
- À venir : météo, calendrier, modèle explicatif, tableau de bord et rapport.
