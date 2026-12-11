-- Validations quotidiennes par arrêt (tous titres confondus) et lignes desservant chaque arrêt.
CREATE TABLE IF NOT EXISTS validations_quotidiennes (
    jour        DATE,
    nom_arret   VARCHAR,
    nb_vald     BIGINT
);

CREATE TABLE IF NOT EXISTS arrets_lignes (
    nom_arret   VARCHAR,
    mode        VARCHAR,
    ligne       VARCHAR
);

-- Gares où le RER A (ou le RER E) est la seule ligne ferrée : leurs validations sont un
-- indicateur de fréquentation de cette ligne, sans le métro ni les autres RER des gares
-- de correspondance.
CREATE OR REPLACE VIEW arrets_exclusifs AS
SELECT nom_arret, any_value(ligne) AS ligne
FROM arrets_lignes
GROUP BY nom_arret
HAVING count(*) = 1 AND any_value(mode) = 'RapidTransit' AND any_value(ligne) IN ('A', 'E');

-- Un mois n'est retenu que si toutes les gares de la ligne apparaissent dans les fichiers ce
-- mois-là et si chaque jour du mois est observé. Un jour sans ligne pour une gare compte pour zéro
-- validation (0,6 % des jours-gares du RER A et 1,3 % du RER E avant 2023, surtout de petites gares). Les libellés d'arrêts changent à partir de 2023 (12 des 27 gares
-- du RER A sont retrouvées, 3 des 10 du RER E) : le rapprochement par nom n'est fiable que
-- jusqu'à fin 2022, et les mois ultérieurs seraient trompeusement bas.
CREATE OR REPLACE VIEW frequentation_mensuelle AS
WITH par_mois AS (
    SELECT
        CAST(date_trunc('month', v.jour) AS DATE) AS mois,
        e.ligne,
        sum(v.nb_vald) AS validations,
        count(DISTINCT v.nom_arret) AS nb_arrets,
        count(DISTINCT v.jour) AS jours_observes
    FROM validations_quotidiennes AS v
    JOIN arrets_exclusifs AS e USING (nom_arret)
    GROUP BY 1, 2
),
avec_maximum AS (
    SELECT *, max(nb_arrets) OVER (PARTITION BY ligne) AS arrets_attendus
    FROM par_mois
)
SELECT mois, ligne, validations, nb_arrets
FROM avec_maximum
WHERE nb_arrets = arrets_attendus
  AND jours_observes = day(last_day(mois))
ORDER BY ligne, mois;
