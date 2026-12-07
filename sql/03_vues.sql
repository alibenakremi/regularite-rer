-- Moyenne glissante sur 12 mois calendaires et écart au même mois de l'année précédente.
-- La fenêtre est définie en durée (RANGE) et non en nombre de lignes, car la série a des trous :
-- mois_disponibles indique combien de mois réels entrent dans chaque moyenne.
CREATE OR REPLACE VIEW regularite_glissante AS
SELECT
    r.mois,
    r.ligne,
    r.taux_ponctualite,
    avg(r.taux_ponctualite) OVER fenetre AS moyenne_12m,
    count(*) OVER fenetre AS mois_disponibles,
    r.taux_ponctualite - p.taux_ponctualite AS ecart_un_an
FROM regularite_mensuelle AS r
LEFT JOIN regularite_mensuelle AS p
    ON p.ligne = r.ligne AND p.mois = r.mois - INTERVAL 1 YEAR
WINDOW fenetre AS (
    PARTITION BY r.ligne ORDER BY r.mois
    RANGE BETWEEN INTERVAL 11 MONTH PRECEDING AND CURRENT ROW
);

CREATE OR REPLACE VIEW regularite_annuelle AS
SELECT
    ligne,
    year(mois) AS annee,
    count(*) AS nb_mois,
    avg(taux_ponctualite) AS moyenne,
    median(taux_ponctualite) AS mediane,
    stddev_samp(taux_ponctualite) AS ecart_type,
    min(taux_ponctualite) AS minimum,
    max(taux_ponctualite) AS maximum
FROM regularite_mensuelle
GROUP BY ligne, year(mois);
