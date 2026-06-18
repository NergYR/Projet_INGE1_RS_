# Compte rendu de nettoyage de la base carburants

Date : 2026-06-18  
Base nettoyee : `carburants.db`  
Sauvegarde avant nettoyage : `backups/carburants_before_cleaning_20260618.db`

## Resume

- 18 stations ont eu leur `departement_id` complete ou corrige depuis leur code postal.
- Aucun prix, station, service, horaire ou evenement de rupture n'a ete supprime.
- Aucun doublon exact n'a ete detecte dans `PRIX`, `RUPTURE`, `HORAIRE`, `HORAIRE_JOUR` ou `STATION_SERVICE`.
- Aucune relation orpheline n'a ete detectee apres nettoyage.
- La base passe `PRAGMA integrity_check` avec le resultat `ok`.
- Le fichier est passe d'environ 6.5M a 6.4M apres `VACUUM`.

## Nettoyage applique

### Departements de stations

Les stations suivantes avaient un departement manquant ou incoherent avec leur code postal. Le champ `STATION.departement_id` a ete corrige avec le departement correspondant au prefixe postal.

| Station | Code postal | Ancien departement | Nouveau departement |
|---:|---:|---|---|
| 1590002 | 01590 | 39 - Jura | 01 - Ain |
| 14380002 | 14380 | 50 - Manche | 14 - Calvados |
| 19340003 | 19340 | 63 - Puy-de-Dome | 19 - Correze |
| 19600003 | 19600 | 46 - Lot | 19 - Correze |
| 33220001 | 33220 | 24 - Dordogne | 33 - Gironde |
| 33220004 | 33220 | 24 - Dordogne | 33 - Gironde |
| 40220006 | 40220 | 64 - Pyrenees-Atlantiques | 40 - Landes |
| 49230002 | 49230 | 44 - Loire-Atlantique | 49 - Maine-et-Loire |
| 56700003 | 56700 | NULL | 56 - Morbihan |
| 57350001 | 57350 | NULL | 57 - Moselle |
| 76600022 | 76600 | NULL | 76 - Seine-Maritime |
| 78800001 | 78800 | 95 - Val-d'Oise | 78 - Yvelines |
| 83150003 | 83150 | NULL | 83 - Var |
| 83380002 | 83380 | NULL | 83 - Var |
| 84500006 | 84500 | 30 - Gard | 84 - Vaucluse |
| 92120004 | 92120 | 94 - Val-de-Marne | 92 - Hauts-de-Seine |
| 94160001 | 94160 | 75 - Paris | 94 - Val-de-Marne |
| 94542003 | 94542 | 91 - Essonne | 94 - Val-de-Marne |

## Controle apres nettoyage

| Controle | Avant | Apres |
|---|---:|---:|
| Departements manquants dans `STATION.departement_id` | 5 | 0 |
| Departements incoherents avec le code postal | 13 | 0 |
| Relations orphelines detectees | 0 | 0 |
| Doublons exacts detectes dans les tables principales | 0 | 0 |
| Chaines vides non nulles detectees dans les colonnes texte verifiees | 0 | 0 |

## Donnees laissees intactes

- 5 stations n'ont toujours pas de ville (`STATION.ville IS NULL`) : la ville n'a pas ete inventee a partir du code postal ou de l'adresse.
- Les coordonnees ont ete conservees dans le format source, car elles etaient valides et deja gerees par l'application.
- Les tables de prix et de ruptures n'ont pas ete dedoublonnees, car aucun doublon exact n'a ete trouve.

## Verification applicative

Commande executee :

```bash
python3 -m pytest
```

Resultat :

```text
12 passed
```
