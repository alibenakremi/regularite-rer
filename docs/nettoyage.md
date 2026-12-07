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
