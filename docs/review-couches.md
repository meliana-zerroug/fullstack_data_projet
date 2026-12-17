# Relecture 

| Point à vérifier | OK / KO | Explication |
|---|---|---|
| Pas de SQL dans le router | OK | Le router appelle seulement le service |
| Pas de `HTTPException` dans le service | OK | Le service lève `ConflitReservation` ou `RessourceIntrouvable`. J'ai enlevé les `HTTPException` de l'ancien router |
| Pas de `commit()` dans le repository | OK | Le seul `commit()` est dans `get_db` |
| `response_model` sur les 4 routes | OK | |
| Le schéma de lecture vient de l'objet SQLAlchemy, sans champ interne | OK | `from_attributes=True`, pas de mot de passe ni d'email |
| La requête de chevauchement marche pour les 5 cas, même « englobe tout » | OK | Vérifié par les tests automatiques |
| Pas de f-string dans une requête SQL | OK | Les valeurs passent par SQLAlchemy, qui les protège |
| Pas de N+1 sur `GET /reservations` | OK | La réponse contient `item_id`, pas l'objet `item` : on ne le charge jamais |
| Migration relue, `downgrade()` testé | OK | Le modèle n'a pas changé (`alembic check` : rien à faire). Le `downgrade()` a été testé à l'étape 3 |
| Pas de dépendance ajoutée sans raison | OK | sqlalchemy, psycopg, alembic et pydantic-settings sont demandés par le TP |

Ce que j'ai corrigé : j'ai enlevé `FAKE_DB` et `HTTPException` du router, et j'ai remplacé
`POST /reservations/{id}/annuler` par `PATCH /reservations/{id}`.