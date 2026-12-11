# Sources de données

Vérification faite le 2026-12-07 en interrogeant l'API de data.gouv.fr, puis en téléchargeant
les fichiers pour lire leurs en-têtes et compter les lignes. Ce qui n'a pas été vérifié est
indiqué comme tel. Les données brutes ne sont pas versionnées (`data/` est ignoré par Git).

## Résumé

| Source | Couvre A et E ? | Granularité | Période réelle | Utilisable |
|---|---|---|---|---|
| Ponctualité mensuelle Transilien | Oui (RER A et RER E) | Mois × ligne | 2013-01 à 2026-11 | Oui, c'est le cœur |
| Régularité quotidienne lignes SNCF | Oui (Transilien A et E) | Jour × ligne | 2019-01-23 à 2020-03-13, 85 jours seulement | Non pour une série, archive |
| Validations réseau ferré (IDFM) | Pas de colonne « ligne » | Jour × arrêt × titre | Quatre trimestres trouvés : 2025-T3 à 2026-T2 | Partiel, voir limites |
| Météo-France quotidienne | Sans objet | Jour × station | Paris-Montsouris : 1950 à 2026-12-09, sans jour absent | Oui |
| Vacances scolaires (Paris, zone C) | Sans objet | Période | À partir de l'année scolaire 2017-2018 | Oui, depuis 2017-09 seulement |
| Jours fériés de métropole | Sans objet | Jour | 2013 à 2026 | Oui |

## 1. Ponctualité mensuelle Transilien (source principale)

- Page : https://www.data.gouv.fr/datasets/regularite-mensuelle-transilien
- Producteur : SNCF Voyageurs. Licence : ODbL (`odc-odbl`).
- Fichier : `https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/ponctualite-mensuelle-transilien/exports/csv?use_labels=true`
- Un second jeu, `regularite-mensuelle-transilien-1`, pointe vers data.iledefrance.fr. Son CSV
  est identique (lignes de données comparées avec cmp) au précédent. Une seule des deux
  sources sera utilisée.
- Format : CSV, séparateur `;`, BOM UTF-8. Colonnes : `Date` (AAAA-MM), `Service` (RER ou
  Transilien), `Ligne` (A, B, ..., U), `Nom de la ligne`, `Taux de ponctualité` (en %),
  `Nombre de voyageurs à l'heure pour un voyageur en retard`.
- Mesure : part des voyageurs arrivant avec moins de cinq minutes de retard à leur gare de
  destination, calculée sur les voyageurs impactés et non sur les trains.
- Contenu constaté : 2 113 lignes de données, 13 lignes de service, 163 mois par ligne pour les
  RER A et E, de 2013-01 à 2026-11. Aucun doublon (date, ligne).
- RER A : le résultat ne concerne que la partie exploitée par la SNCF. La partie RATP n'est pas
  dans ce jeu.
- Mois absents pour A et E : 2019-12, 2020-01 (grève, exclus par la SNCF), mais aussi
  2020-04 et 2020-05. Ces deux derniers mois ne sont pas expliqués dans la description du jeu.
- Valeurs observées (brutes, sans nettoyage) : RER A de 65,83 % (2015-10) à 94,75 % (2025-08),
  moyenne 82,85 % ; RER E de 81,50 % (2018-02) à 96,80 % (2013-09), moyenne 92,76 %.
- Une valeur manquante sur toute la table, pour le RER B (hors périmètre).

## 2. Régularité quotidienne des lignes SNCF (archive)

- Page : https://www.data.gouv.fr/datasets/regularite-quotidienne-lignes-sncf
- Licence : Licence Ouverte 2.0. Jeu archivé le 2023-12-18, plus alimenté.
- Fichier : `regularite.csv` (colonnes `date, famille_transport, ligne, regularite, explication`).
- Les lignes `transilien` A et E y figurent, mais avec 85 dates par ligne entre 2019-01-23 et
  2020-03-13, soit une série très discontinue (RER A : 2 valeurs vides). 49 clés
  (date, famille, ligne) apparaissent en double.
- Conclusion : trop court et trop lacunaire pour une analyse par jour de la semaine ou une
  prévision quotidienne. Il pourra servir de contrôle ponctuel (cohérence avec le mensuel) sur
  2019-2020, rien de plus.

## 3. Validations sur le réseau ferré (Île-de-France Mobilités)

- Pages : jeux « Validations sur le réseau ferré : nombre de validations par jour » (un par
  trimestre) et « profils horaires par jour type » sur data.gouv.fr / data.iledefrance-mobilites.fr.
- Licence : Licence Ouverte 2.0 pour certains trimestres, « non spécifiée » pour d'autres.
  À clarifier avant de publier quoi que ce soit en dérivé.
- Colonnes du fichier lu (2026-T2) : `JOUR, CODE_STIF_TRNS, CODE_STIF_RES, CODE_STIF_ARRET,
  ID_ZDC, LIBELLE_ARRET, CATEGORIE_TITRE, NB_VALD`. 464 229 lignes pour 2026-04-01 à 2026-06-30.
- Il n'y a pas de colonne « ligne » : la validation se rattache à un arrêt. Passer d'un arrêt
  aux RER A et E demande un référentiel de correspondance arrêts / lignes (par exemple
  « Arrêts et lignes associées » d'IDFM), non vérifié ici, et les gares de correspondance
  (Châtelet, La Défense, ...) sont partagées entre plusieurs lignes.
- Période : seuls quatre trimestres ont été trouvés (2025-T3 à 2026-T2). Des trimestres
  plus anciens existent peut-être sur data.iledefrance-mobilites.fr, non vérifié.
- Les profils horaires existent aussi (2025-T3 à 2026-T2 trouvés), ce qui seul donnerait une
  dimension horaire, mais pas sur la régularité, qui reste mensuelle.

## 4. Météo-France, données climatologiques de base quotidiennes

- Page : https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes
- Licence : Licence Ouverte 2.0.
- Fichiers par département utilisés (Paris, 75) : `Q_75_previous-1950-2024_RR-T-Vent.csv.gz`
  (historique) et `Q_75_latest-2025-2026_RR-T-Vent.csv.gz` (période en cours, mise à jour
  chaque jour). Le nom du second fichier changera avec les années : à adapter dans
  `src/collecte/meteo.py`.
- Colonnes utilisées : `NUM_POSTE, AAAAMMJJ, RR` (pluie, mm), `TN, TX, TM` (températures, °C),
  `FFM` (vent moyen, m/s), `FXY` (vent maximal sur 10 minutes, m/s).
- Vérifié le 2026-12-11 : le poste PARIS-MONTSOURIS (75114001) a une ligne par jour du
  1950-01-01 au 2026-12-09, sans trou ; sur 2013-2026, aucune valeur manquante pour la pluie et
  les températures, 19 pour le vent maximal.

## 5. Calendrier

- **Vacances scolaires** : jeu « Calendrier scolaire » de data.education.gouv.fr
  (Licence Ouverte 2.0), filtré sur le lieu « Paris » (zone C). Colonnes utilisées :
  `description, start_date, end_date, annee_scolaire`. Couvre les années scolaires 2017-2018 à
  2027-2028 : **rien avant septembre 2017**.
- **Jours fériés** : API calendrier.api.gouv.fr, un fichier JSON par année, métropole
  (14 fichiers, 2013 à 2026, 11 jours par an).

## Conséquences sur le périmètre

La régularité n'est disponible qu'au **mois** sur une période longue (2013-2026), à
l'**échelle de la ligne**. En conséquence :

- Les sous-questions 1 (tendance, saisonnalité, ruptures) et 4 (prévision du mois suivant)
  sont faisables sur 160 mois environ par ligne.
- La sous-question 2 est réduite : on ne peut pas étudier le jour de la semaine ni la
  prévision « du jour suivant ». Les vacances et la météo sont agrégées au mois
  (nombre de jours de pluie, de vacances, de jours fériés). Les vacances ne sont connues que
  depuis septembre 2017.
- La sous-question 3 (fréquentation) est la plus fragile : la période des validations trouvées
  (un an) donne au plus 12 mois, sans rattachement direct à une ligne. Elle ne pourra être
  traitée que si des trimestres plus anciens sont trouvés, sinon elle sera abandonnée et le dire
  dans les limites.
- Tout cela est à écrire dans le README (section Limites) quand les analyses seront faites.
