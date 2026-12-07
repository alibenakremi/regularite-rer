-- Table propre : RER A et E, une ligne par (mois, ligne), taux dans [0, 100].
CREATE TABLE IF NOT EXISTS regularite_mensuelle (
    mois               DATE,
    ligne              VARCHAR,
    taux_ponctualite   DOUBLE,
    voyageurs_a_l_heure_pour_un_en_retard DOUBLE,
    PRIMARY KEY (mois, ligne)
);
