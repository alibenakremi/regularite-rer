# Régularité des RER A et E : rapport

## Question
La régularité des RER A et E s'est-elle améliorée depuis 2013, les deux lignes se comportent-elles
de la même façon, et peut-on expliquer ou prévoir les mois dégradés ?

## Données
Régularité mensuelle (SNCF / Île-de-France Mobilités, 163 mois par ligne), météo quotidienne de
Paris-Montsouris (Météo-France), calendrier (vacances scolaires zone C, jours fériés) et
validations par station (2015 à 2022-06 exploitables). Détail et licences : `sources.md`.
Nettoyage et décisions chiffrées : `nettoyage.md`. Colonnes : `dictionnaire.md`.

## Méthode
- Stockage DuckDB, nettoyage tracé étape par étape, validations automatiques (pytest + CI).
- Descriptif, décomposition STL, ruptures de niveau (segmentation binaire), tendances par OLS
  avec erreurs robustes HAC, comparaison A/E (Mann-Whitney, Wilcoxon, delta de Cliff).
- Mois critiques repérés par un score robuste (médiane des 12 mois voisins, MAD, seuil -2,5).
- Météo : corrélations de Spearman sur écarts à la tendance et au mois, correction de Holm ;
  modèle explicatif OLS (HAC) ; fréquentation avec retard de 0 ou 1 mois.
- Prévision : évaluation à origine glissante (48 mois), jamais de découpage aléatoire.

## Résultats
- **Niveau** : RER A moyenne 82,9 % (min 65,8 ; max 94,8), RER E 92,8 % (min 81,5 ; max 96,8).
  L'écart médian E moins A est de 8,0 points ; E devance A dans 94 % des mois
  (Mann-Whitney p < 1e-40, delta de Cliff 0,86).
- **Tendance** : RER A +1,16 pt/an depuis 2013 (IC 95 % 0,53 à 1,78), mais plus de tendance
  détectable depuis 2019 (+0,13 ; IC -0,09 à 0,35). RER E -0,22 pt/an depuis 2013, et
  -1,01 pt/an depuis 2022 (IC -1,28 à -0,74) : une dégradation nette et récente.
- **Saisonnalité** : modérée pour A (force 0,62, effet du mois p = 0,009), faible pour E
  (force 0,32, p = 0,095).
- **Météo** : aucune corrélation mensuelle simple ne résiste à la correction (|rho| max 0,11
  pour A, 0,13 pour E ; p ajustés ≥ 0,87). En revanche, 9 des 11 mois critiques (82 %) ont un
  événement météo extrême contre 42 % des autres mois (Fisher p = 0,010). Dans le modèle
  expliquant l'écart au niveau habituel du mois, le gel pèse sur A (-1,21 pt par écart-type,
  p < 0,001) et la pluie sur E (-0,37, p < 0,001).
- **Fréquentation** : pas de lien détectable (|rho| ≤ 0,18, p ajustés ≥ 0,43), sur 54 à 86 mois.
- **Prévision** (MAE à 1 mois, origine glissante) : RER A 2,52 pts (ETS) contre 3,02 pour le
  naïf saisonnier ; RER E 1,54 pt (SARIMA) contre 2,04. Les modèles battent la référence naïve,
  d'un quart environ.

## Limites
- Association, pas causalité : la météo d'une seule station sert de proxy pour tout le réseau.
- Les effets météo du modèle sont fragiles : 24 coefficients sont testés, la tendance et la
  saisonnalité sont partiellement colinéaires (VIF jusqu'à 19 avec le calendrier), et l'autocorrélation
  résiduelle reste forte pour A (Durbin-Watson 0,42 dans le modèle à tendance).
- La régularité est mensuelle : pas d'analyse par jour de semaine ni de prévision journalière.
- Vacances connues seulement depuis 2017-09 ; RER A limité à la partie SNCF.
- Fréquentation : indicateur partiel (stations exclusives de la ligne), 2015 à 2022-06 ; la
  puissance statistique est faible, l'absence de lien ne prouve pas l'absence d'effet.

## Reproduire
`make donnees resultats test` (ou `python -m src.main`, `python -m src.resultats`,
`pytest`), puis `streamlit run src/dashboard.py`.
