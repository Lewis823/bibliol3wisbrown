# Synthèse TP 1 : nettoyage de BiblioTech

Branche `tp1/nettoyage`, comparée à l'étiquette `v0-initial`. Un commit par correction, avec les 21 tests verts à chaque fois.

| Indicateur | Avant | Après |
| --- | --- | --- |
| Tests de caractérisation | 21 verts | 21 verts |
| Problèmes signalés par `ruff check .` | 55 | 0 |
| Complexité moyenne (radon) | 8,29 (B) | 2,38 (A) |
| Pire fonction (radon) | `do_stuff`, 23 (D) | `refusal_reason`, 6 (B) |
| Copies du calcul de pénalité | 4 | 1 |

## Corrections

| Défaut | Emplacement | Correction | Principe |
| --- | --- | --- | --- |
| Code jamais appelé : plugins, `old_calc_fee`, `cache`, `import json` | `Library`, module | Supprimé | Code mort, YAGNI |
| `eval()` sur une donnée lue dans un CSV | `load()` | `float()` | Sécurité |
| `from datetime import *`, `import os, sys` | en-tête | Imports explicites, un par ligne | Lisibilité |
| `== None`, `== True`, `== False` | plusieurs fonctions | `is None`, `if x`, `if not x` | Idiomes Python |
| `except:` nu qui cache toutes les erreurs | `load()` | `except (ValueError, IndexError)` | Gestion d'erreurs explicite |
| Nombres magiques (durées, limites, tarifs, réductions, top 3) | `do_stuff()`, `report()`, pénalités | Constantes `LOAN_DAYS`, `MAX_LOANS`, `DAILY_FEE`, `FEE_RATE`, `TOP_BOOKS_COUNT` | Lisibilité, source unique |
| Calcul de pénalité copié 4 fois | `ret()`, `overdue()`, `report()`, `export()` | Fonction `late_fee()` | DRY |
| Lecture de CSV copiée 3 fois, fichiers ouverts sans `with` | `load()`, `save()` | `read_csv_rows()`, `parse_book()`, `parse_member()`, `parse_loan()`, `with open(...)` | DRY, robustesse |
| Noms obscurs : `b`, `m`, `l`, `find(t, id)`, `nb`, `dispo`, `do_stuff`, `ret` | `Library` | `books`, `members`, `loans`, `find_book()`, `active_loan_count()`, `available_copies()`, `borrow()`, `return_loan()` | Noms révélateurs d'intention |
| Calculs de dates et de retards répétés | `ret()`, `overdue()`, `report()`, `export()` | `parse_date()`, `days_late()`, `is_overdue()`, `is_returned()`, `loan_fee()` | DRY |
| Envoi du rappel mélangé à l'affichage | `overdue()` | `send_reminder()` | Responsabilité unique |
| 7 niveaux de `if` imbriqués | `do_stuff()` | Clauses de garde, `refusal_reason()`, `create_loan()` | Retour anticipé, fonctions courtes |
| Fonction de 74 lignes, variables `k`, `kk`, `data2` | `report()` | Une fonction par section, `Counter` | Fonctions courtes |
| Longue chaîne de `elif`, codes de sortie 0/1/2 | `process()` | Table `COMMANDS`, constantes `EXIT_*` | Ouvert/fermé |
| Options lues dans le bloc `__main__`, en-tête obsolète | bas et haut du fichier | `main()`, docstring | Responsabilité unique |

## Défauts repérés mais non corrigés

Les corriger changerait le comportement, ce que le TP interdit.

- `--today` sans date ou avec une date invalide fait planter l'application.
- Un emprunt dont le livre ou le membre a été supprimé fait planter `report`, `export` et parfois `overdue`.
- `return` renvoie le code 0 même si l'emprunt est inconnu ou déjà rendu.
