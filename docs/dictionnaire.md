# Dictionnaire des données

Base DuckDB locale `data/regularite.duckdb`, construite par `python -m src.main` à partir du schéma
[sql/](../sql/). Toutes les données brutes sont dans `data/raw/` (ignoré par Git). Les sources sont
décrites dans [sources.md](sources.md) et les traitements dans [nettoyage.md](nettoyage.md).

Les nombres de lignes sont ceux du dernier passage réel (2026-12-11).

## Ponctualité

### `regularite_mensuelle_brut` (2 113 lignes)
Copie du fichier SNCF, sans modification.

| Colonne | Type | Contenu |
|---|---|---|
| `date_mois` | texte | Mois, « AAAA-MM » |
| `service` | texte | « RER » ou « Transilien » |
| `ligne` | texte | Lettre de la ligne (A, B, C, D, E, H, J, K, L, N, P, R, U) |
| `nom_ligne` | texte | Nom complet |
| `taux_ponctualite` | décimal | Part des voyageurs arrivés avec moins de 5 minutes de retard, en % |
| `voyageurs_a_l_heure_pour_un_en_retard` | décimal | Nombre de voyageurs à l'heure pour un voyageur en retard |

### `regularite_mensuelle` (326 lignes)
RER A et E après nettoyage. Clé primaire (`mois`, `ligne`).

| Colonne | Type | Contenu |
|---|---|---|
| `mois` | date | Premier jour du mois |
| `ligne` | texte | « A » ou « E » |
| `taux_ponctualite` | décimal | En %, entre 0 et 100 |
| `voyageurs_a_l_heure_pour_un_en_retard` | décimal | Voir ci-dessus |

Quatre mois n'existent pas : 2019-12, 2020-01, 2020-04, 2020-05.

### Vue `regularite_glissante` (326 lignes)
| Colonne | Contenu |
|---|---|
| `mois`, `ligne`, `taux_ponctualite` | Comme ci-dessus |
| `moyenne_12m` | Moyenne sur les 12 mois calendaires qui finissent ce mois |
| `mois_disponibles` | Nombre de mois réellement présents dans cette moyenne (moins de 12 près des trous) |
| `ecart_un_an` | Écart au même mois de l'année précédente ; vide si ce mois manque |

### Vue `regularite_annuelle` (28 lignes)
Par ligne et par année : `nb_mois`, `moyenne`, `mediane`, `ecart_type`, `minimum`, `maximum`.

## Météo et calendrier

### `meteo_quotidienne` (5 091 lignes)
Station Paris-Montsouris, du 2013-01-01 au 2026-12-09. Source Météo-France.

| Colonne | Unité | Contenu |
|---|---|---|
| `jour` | date | Clé primaire |
| `pluie_mm` | mm | Hauteur de précipitations de la journée |
| `tmin`, `tmax`, `tmoy` | °C | Températures minimale, maximale, moyenne |
| `vent_moy_ms` | m/s | Vitesse moyenne du vent (vide 15 jours) |
| `vent_max_ms` | m/s | Vent maximal moyenné sur 10 minutes (vide 19 jours) |

### `vacances_scolaires` (54 lignes)
Académie de Paris (zone C), depuis l'année 2017-2018. `description`, `debut` (inclus), `fin` (exclu, jour de reprise).

### `jours_feries` (154 lignes)
Jours fériés de métropole, 2013 à 2026. `jour` (clé primaire), `nom`.

### Vue `contexte_mensuel` (163 lignes, une par mois de ponctualité)
| Colonne | Contenu |
|---|---|
| `mois` | Premier jour du mois |
| `jours_meteo` | Nombre de jours de météo disponibles |
| `pluie_totale_mm` | Cumul de pluie du mois |
| `jours_pluie` | Jours avec au moins 1 mm |
| `jours_forte_pluie` | Jours avec au moins 10 mm |
| `temperature_moyenne` | Moyenne des températures moyennes (°C) |
| `jours_gel` | Jours où `tmin` ≤ 0 °C |
| `jours_chaleur` | Jours où `tmax` ≥ 30 °C |
| `vent_max_moyen` | Moyenne du vent maximal (m/s) |
| `jours_vent_fort` | Jours avec un vent maximal ≥ 10 m/s |
| `jours_vacances` | Jours de vacances scolaires dans le mois ; **vide avant 2017-09** (inconnu, pas zéro) |
| `jours_feries_semaine` | Jours fériés tombant du lundi au vendredi |

## Fréquentation

### `validations_quotidiennes` (2 613 664 lignes)
Validations de titres de transport sur le réseau ferré, 2015 à 2024, tous titres additionnés.
`jour` (date), `nom_arret` (nom normalisé : majuscules sans accents ni ponctuation), `nb_vald` (nombre).

### `arrets_lignes` (1 272 lignes)
Référentiel IDFM : `nom_arret` (normalisé), `mode` (RapidTransit = RER, LocalTrain, Metro, Tramway, regionalRail), `ligne`.

### Vue `arrets_exclusifs` (40 lignes)
Gares où le RER A ou le RER E est la seule ligne ferrée : `nom_arret`, `ligne`. 28 pour A, 12 pour E ;
27 et 10 sont retrouvées dans les validations.

### Vue `frequentation_mensuelle` (171 lignes)
Par mois et par ligne, uniquement les mois où toutes les gares sont présentes et chaque jour observé
(2015-01 à 2022-06) : `mois`, `ligne`, `validations`, `nb_arrets`.
