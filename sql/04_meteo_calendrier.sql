-- Météo quotidienne (Paris-Montsouris) et calendrier, puis agrégation mensuelle.

CREATE TABLE IF NOT EXISTS meteo_quotidienne (
    jour         DATE PRIMARY KEY,
    pluie_mm     DOUBLE,
    tmin         DOUBLE,
    tmax         DOUBLE,
    tmoy         DOUBLE,
    vent_moy_ms  DOUBLE,
    vent_max_ms  DOUBLE
);

-- Vacances scolaires de Paris : de `debut` inclus à `fin` exclu (jour de reprise).
CREATE TABLE IF NOT EXISTS vacances_scolaires (
    description  VARCHAR,
    debut        DATE,
    fin          DATE
);

CREATE TABLE IF NOT EXISTS jours_feries (
    jour  DATE PRIMARY KEY,
    nom   VARCHAR
);

CREATE OR REPLACE VIEW vacances_jours AS
SELECT DISTINCT CAST(j AS DATE) AS jour
FROM vacances_scolaires,
     UNNEST(generate_series(CAST(debut AS TIMESTAMP),
                            CAST(fin AS TIMESTAMP) - INTERVAL 1 DAY,
                            INTERVAL 1 DAY)) AS t(j);

-- Une ligne par mois de ponctualité. Les seuils sont fixés a priori (voir docs/nettoyage.md) :
-- pluie ≥ 1 mm, forte pluie ≥ 10 mm, gel tmin ≤ 0 °C, chaleur tmax ≥ 30 °C,
-- vent fort : vent maximal sur 10 min ≥ 10 m/s.
-- Le calendrier scolaire n'est connu qu'à partir de septembre 2017 : avant, NULL.
CREATE OR REPLACE VIEW contexte_mensuel AS
WITH mois AS (
    SELECT DISTINCT mois FROM regularite_mensuelle
),
meteo AS (
    SELECT
        CAST(date_trunc('month', jour) AS DATE) AS mois,
        count(*) AS jours_meteo,
        sum(pluie_mm) AS pluie_totale_mm,
        count(*) FILTER (WHERE pluie_mm >= 1) AS jours_pluie,
        count(*) FILTER (WHERE pluie_mm >= 10) AS jours_forte_pluie,
        avg(tmoy) AS temperature_moyenne,
        count(*) FILTER (WHERE tmin <= 0) AS jours_gel,
        count(*) FILTER (WHERE tmax >= 30) AS jours_chaleur,
        avg(vent_max_ms) AS vent_max_moyen,
        count(*) FILTER (WHERE vent_max_ms >= 10) AS jours_vent_fort
    FROM meteo_quotidienne
    GROUP BY 1
),
vacances AS (
    SELECT CAST(date_trunc('month', jour) AS DATE) AS mois, count(*) AS jours_vacances
    FROM vacances_jours
    GROUP BY 1
),
feries AS (
    SELECT CAST(date_trunc('month', jour) AS DATE) AS mois, count(*) AS jours_feries_semaine
    FROM jours_feries
    WHERE isodow(jour) <= 5
    GROUP BY 1
)
SELECT
    mois.mois,
    meteo.* EXCLUDE (mois),
    CASE WHEN mois.mois >= DATE '2017-09-01'
         THEN coalesce(vacances.jours_vacances, 0) END AS jours_vacances,
    coalesce(feries.jours_feries_semaine, 0) AS jours_feries_semaine
FROM mois
LEFT JOIN meteo USING (mois)
LEFT JOIN vacances USING (mois)
LEFT JOIN feries USING (mois)
ORDER BY mois.mois;
