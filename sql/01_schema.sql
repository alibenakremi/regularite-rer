-- Schéma de la base locale (DuckDB). Les tables « brutes » reprennent la source
-- telle quelle ; le nettoyage produit ensuite des tables propres.

CREATE TABLE IF NOT EXISTS regularite_mensuelle_brut (
    date_mois          VARCHAR,   -- « AAAA-MM »
    service            VARCHAR,   -- RER ou Transilien
    ligne              VARCHAR,   -- A, B, C, D, E, H, J, K, L, N, P, R, U
    nom_ligne          VARCHAR,
    taux_ponctualite   DOUBLE,    -- en %, voyageurs arrivant avec < 5 min de retard
    voyageurs_a_l_heure_pour_un_en_retard DOUBLE
);
