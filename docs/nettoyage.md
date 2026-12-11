# Nettoyage

Chaque décision est appliquée par une fonction testée de
[src/nettoyage/regularite.py](../src/nettoyage/regularite.py). Les nombres ci-dessous sont
ceux du dernier passage réel sur `regularite_mensuelle_brut` (2 113 lignes, données SNCF
téléchargées le 2026-12-07) : `python -m src.stockage` les affiche dans le journal.

| # | Décision | Pourquoi | Lignes touchées |
|---|---|---|---|
| 1 | Ne garder que le service RER, lignes A et E | Périmètre du projet | 1 787 supprimées |
| 2 | Convertir « AAAA-MM » en date (1er du mois) | Permet les opérations temporelles ; échoue bruyamment si le format est invalide | 326 converties |
| 3 | Supprimer les doublons (mois, ligne) | Une seule valeur par mois et par ligne | 0 |
| 4 | Supprimer les taux manquants | Pas d'imputation : inventer un taux fausserait les tendances | 0 |
| 5 | Supprimer les taux hors de [0, 100] % | Valeurs impossibles pour un pourcentage | 0 |

Résultat : table `regularite_mensuelle`, 326 lignes (163 mois × 2 lignes).

## Ce qui n'est volontairement pas corrigé

- **Mois absents** : 2019-12, 2020-01, 2020-04 et 2020-05 n'existent pas dans la source,
  pour les deux lignes. Ils ne sont ni imputés ni remplis ; les séries ont donc 4 trous.
  Les décembre 2019 et janvier 2020 sont exclus par la SNCF (grève). Pour avril et mai 2020
  la source ne donne pas de raison. Ces trous devront être gérés explicitement dans les
  analyses (par exemple en séries sans interpolation, ou en indiquant la période).
- **Valeurs extrêmes** : aucune n'est retirée au nettoyage. Les mois très bas (par exemple
  le RER A en 2015-10 ou le RER E en 2018-02) sont des observations réelles, à étudier comme
  jours ou mois critiques plus tard.
- **RER A** : seule la partie exploitée par la SNCF est mesurée (voir `docs/sources.md`).

## Validation automatique

Après le nettoyage, [src/nettoyage/validation.py](../src/nettoyage/validation.py) contrôle la
table avant de l'écrire dans la base. Le programme s'arrête avec la liste des anomalies si :

- une colonne manque, la table est vide ou un type est incorrect ;
- une valeur est manquante ou un taux sort de [0, 100] % ;
- un couple (mois, ligne) apparaît deux fois ;
- le RER A ou le RER E est absent, ou les deux ne s'arrêtent pas au même mois ;
- un mois manque **en dehors** des quatre trous connus (2019-12, 2020-01, 2020-04, 2020-05).

## Météo quotidienne (Paris-Montsouris)

Fonctions de [src/nettoyage/meteo.py](../src/nettoyage/meteo.py). Nombres mesurés sur les
fichiers Météo-France téléchargés le 2026-12-11 (journal de `python -m src.stockage`).

| # | Décision | Pourquoi | Lignes touchées |
|---|---|---|---|
| 1 | Ne garder que la station 75114001 (Paris-Montsouris) et les jours depuis 2013-01-01 | Une seule station pour ne pas mélanger des séries ; début de la ponctualité | 495 266 supprimées |
| 2 | Supprimer les jours en double | Un relevé par jour | 0 |
| 3 | Mettre à vide les mesures hors bornes (pluie [0, 400] mm, températures [-40, 50] °C, vent) | Valeurs impossibles ; le reste du jour est conservé | 0 |

Résultat : 5 091 jours (2013-01-01 à 2026-12-09), sans jour absent. Aucune valeur manquante
pour la pluie et les températures. Le vent maximal manque 19 jours (0,4 %), le vent moyen 15.

Choix et points d'attention :

- **Un seul poste** : Paris-Montsouris représente le centre de la région. Le RER A et le RER E
  desservent aussi la banlieue est et ouest, où la météo peut différer : l'effet de la météo
  sera plutôt sous-estimé.
- **Qualité Météo-France** : un jour (2014-01-24, pluie 2,0 mm) porte un indicateur de qualité
  différent des 5 090 autres. Il est conservé : la valeur est plausible et l'effet sur des
  totaux mensuels est négligeable.
- **Seuils des indicateurs mensuels**, fixés avant tout croisement avec la ponctualité :
  jour de pluie ≥ 1 mm, forte pluie ≥ 10 mm, gel tmin ≤ 0 °C, chaleur tmax ≥ 30 °C, vent fort
  = vent maximal sur 10 minutes ≥ 10 m/s. Sur 2013-2026 : 1 528 jours de pluie, 243 de forte
  pluie, 203 de gel, 291 de chaleur, 66 de vent fort.

## Calendrier

Fonctions de [src/nettoyage/calendrier.py](../src/nettoyage/calendrier.py).

| # | Décision | Pourquoi | Lignes touchées |
|---|---|---|---|
| 1 | Ne garder que les « Vacances d... » | Les ponts et les lignes « Début des vacances » ne sont pas des périodes de vacances | 11 supprimées |
| 2 | Convertir les horodatages UTC en dates de Paris, période = [début, reprise[ | Les fichiers donnent minuit heure de Paris exprimé en UTC (22 h ou 23 h la veille) | toutes |
| 3 | Fusionner les périodes de même début ayant deux fins, en gardant la plus tardive | Les vacances d'été existent avec deux dates de reprise (enseignants, élèves) | 10 fusionnées |

Résultat : 54 périodes de vacances de l'académie de Paris (zone C) et 154 jours fériés
(2013-2026).

- **Le calendrier scolaire de la source commence à l'année 2017-2018.** Pour les mois avant
  septembre 2017, `jours_vacances` est vide (NULL) et non zéro : on ne sait pas. Les analyses sur
  les vacances ne portent donc que sur septembre 2017 à novembre 2026.
- **Précision** : les dates de reprise peuvent différer de un à trois jours selon la convention
  de la source, ce qui est négligeable pour un total mensuel.
- **Jours fériés** : seuls ceux qui tombent du lundi au vendredi sont comptés dans
  `jours_feries_semaine`.

## Validations (fréquentation)

Fonctions de [src/nettoyage/validations.py](../src/nettoyage/validations.py). Nombres mesurés sur
les fichiers 2015 à 2024 téléchargés le 2026-12-11.

| # | Décision | Pourquoi | Lignes touchées |
|---|---|---|---|
| 1 | Ne lire que les fichiers « nombre de validations » de l'année du zip (ni profils horaires, ni xlsx, ni zips imbriqués) | Le zip 2020 contient aussi les zips 2015-2019 ; les profils ne sont pas utilisés | 18 381 014 lignes lues |
| 2 | Détecter par fichier l'encodage (UTF-8 ou UTF-16), le séparateur, le nom des colonnes et le format de date | Les années n'ont pas la même mise en forme | tous les fichiers |
| 3 | Ignorer les valeurs non numériques (« Moins de 5 »...) | Seuil de confidentialité : l'effectif exact n'est pas publié | 389 601 (2,1 %) |
| 4 | Additionner tous les titres de transport par jour et par arrêt, noms d'arrêts normalisés | Une seule série par arrêt | 2 613 664 lignes jour × arrêt |
| 5 | Supprimer les jours d'arrêt en double entre fichiers qui se chevauchent | Éviter de compter deux fois | 0 |

Choix et points d'attention :

- **Les valeurs « Moins de 5 » sont ignorées, pas comptées zéro ni cinq** : l'erreur est au plus de
  quatre validations par arrêt et par ligne de détail, négligeable devant des milliers par jour.
- **Rapprochement par nom** : voir `docs/sources.md`. Un premier calcul sur tous les mois montrait
  des validations divisées par deux entre 2019 et 2024 ; la cause était la perte de la moitié des
  gares à cause des changements de libellés, pas une baisse réelle. D'où la règle d'exclusion de la
  vue `frequentation_mensuelle` (toutes les gares présentes et tous les jours observés).
- Période retenue pour l'analyse : 2015-01 à 2022-06.
