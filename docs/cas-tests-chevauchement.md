# Cas de tests : réservations qui se chevauchent

Réservation qui existe déjà : du 10 au 15 janvier 2027.

Ma décision : si une réservation finit le jour où l'autre commence, ce n'est pas
un conflit (l'objet est rendu le matin et repris l'après-midi).

| Cas | Dates demandées | Attendu | Obtenu |
|---|---|---|---|
| Avant | 5 → 8 janvier | 201 | OK |
| Après | 17 → 20 janvier | 201 | OK |
| Déborde au début | 8 → 12 janvier | 409 | OK |
| Déborde à la fin | 13 → 18 janvier | 409 | OK |
| Englobe tout | 8 → 18 janvier | 409 | OK |
| À l'intérieur | 11 → 13 janvier | 409 | OK |
| Finit le jour du début | 5 → 10 janvier | 201 | OK |
| Commence le jour de la fin | 15 → 20 janvier | 201 | OK |

Autres règles :

| Cas | Attendu | Obtenu |
|---|---|---|
| Une réservation annulée ne bloque pas les dates | 201 | OK |
| Objet pas disponible | 409 | OK |
| Objet qui n'existe pas | 404 | OK |
| Annuler deux fois | 409 | OK |

Tous ces cas sont testés automatiquement dans `backend/tests/test_chevauchement.py`
avec `pytest.mark.parametrize` (12 tests, tous OK). Les tests utilisent une base
à part, `gearshare_test`, vidée après chaque test.

J'ai aussi testé le cas « Englobe tout » à la main dans `/docs` et l'API répond bien 409.