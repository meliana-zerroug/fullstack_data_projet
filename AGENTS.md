# GearShare — instructions pour les agents

Application de prêt de matériel entre particuliers.

## Stack
- Backend : FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 17, PyJWT.
- Frontend : FastAPI + Jinja2, sans JavaScript. Il ne parle qu'à l'API, jamais à la base.
- Tout tourne dans Docker Compose : db, migrate, backend (port 8000), frontend (port 8080).

## Arborescence
- `backend/app/routers/` : routes HTTP. Elles traduisent seulement (JSON ⇄ Python).
- `backend/app/services/` : la logique métier et les règles (propriété, conflits).
- `backend/app/repositories/` : les requêtes SQLAlchemy, sans commit.
- `backend/app/models/` : les tables. `backend/app/schemas/` : les schémas Pydantic.
- `backend/app/core/` : configuration et sécurité. `backend/app/api/deps.py` : dépendances.
- `backend/alembic/versions/` : les migrations. `backend/tests/` : les tests pytest.
- `frontend/app/api_client.py` : le seul fichier qui appelle le backend.
- `docs/` : fiches, plans et revues.

## Commandes
- Démarrer : `docker compose up --build -d`
- Tests : `docker compose run --rm backend pytest`
- Créer une migration : `docker compose run --rm backend alembic revision --autogenerate -m "message"`
- Appliquer les migrations : `docker compose run --rm backend alembic upgrade head`
- Logs : `docker compose logs backend`

## Conventions
- La logique métier va dans les services, jamais dans les routers.
- Les services lèvent des exceptions métier (`app/core/exceptions.py`) ;
  `main.py` les traduit en codes HTTP : 404 introuvable, 409 conflit, 403 accès refusé.
- 401 : pas connecté. 403 : connecté mais pas le droit. 422 : données invalides.
- La validation des données se fait dans les schémas Pydantic.
- Les contraintes de base (CHECK, UNIQUE, clés étrangères) sont nommées.
- Nommage des tests liés à une feature : `test_ac_<story>_<critère>_<description>`.
- Une migration générée par `--autogenerate` est toujours relue avant d'être appliquée.

## Interdits
- Aucun secret dans le code : tout passe par `.env`, qui n'est jamais commité.
- Ne jamais modifier une migration déjà appliquée : en créer une nouvelle.
- Ne jamais lire l'identité (owner_id, borrower_id) dans le corps de la requête :
  elle vient toujours du jeton (`CurrentUser`).
- Pas de `|safe` dans les templates Jinja2.
- Ne pas ajouter de dépendance sans le justifier.