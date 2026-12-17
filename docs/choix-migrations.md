# Choix : comment appliquer les migrations ?

## 1. Au deuxième `docker compose up`, quand la base est déjà à jour ?

`migrate` relance `alembic upgrade head`. Alembic regarde la table `alembic_version`,
voit que la base est déjà à la dernière migration, et ne fait rien. `migrate` s'arrête
sans erreur, et le backend démarre normalement.

## 2. Si une migration échoue ?

`migrate` s'arrête avec une erreur : dans `docker compose ps -a`, il apparaît en
`Exited (1)`, et `docker compose logs migrate` montre l'erreur Python d'Alembic.
Le backend ne démarre pas, car il attend que `migrate` réussisse
(`service_completed_successfully`). une API sur une base mal migrée
ferait des erreurs à chaque requête.

## 3. En production, si trois backends démarrent en même temps ?

Avec un service `migrate`, les migrations sont lancées une seule fois, avant les
backends. Les trois backends démarrent ensuite sur une base déjà prête.
Si on lançait les migrations dans chaque backend, les trois essaieraient
de créer les mêmes tables en même temps, et certaines planteraient.

## 4. Avec `--reload` ?

Oui, ça fonctionne : `--reload` ne relance que l'API, pas `migrate`. Les migrations
sont faites une fois, au `docker compose up`. Si je crée une nouvelle migration
pendant que tout tourne, je la lance avec `docker compose run --rm migrate`.

## Notre choix : l'option 2 (service `migrate`)

- Les migrations sont lancées une seule fois, avant l'API, même avec plusieurs backends.
- Si une migration échoue, l'API ne démarre pas ça permet de voir tout de suite le problème.
- Pas de script shell à écrire