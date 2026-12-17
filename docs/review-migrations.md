# Review des migrations 


## Migration générée par autogenerate

    def upgrade() -> None:
        op.add_column('items', sa.Column('prix_jour', sa.Numeric(precision=10, scale=2), nullable=False))
        op.drop_column('items', 'tarif_jour')

    def downgrade() -> None:
        op.add_column('items', sa.Column('tarif_jour', sa.NUMERIC(precision=10, scale=2), autoincrement=False, nullable=False))
        op.drop_column('items', 'prix_jour')

On remarque qu'Alembic n'a pas compris qu'il s'agissait d'un renommage, il voit une colonne qui
disparaît (`tarif_jour`) et une nouvelle colonne qui apparaît (`prix_jour`).

## Ma prédiction

Avant de lire la migration en détail, je pensais que tout allait fonctionner correctement. Je m'attendais à ce qu'Alembic comprenne qu'il s'agissait d'un renommage et que les tarifs des deux items soient conservés. 

## Ce qui se serait réellement passé

- `drop_column('items', 'tarif_jour')` supprime la colonne et les tarifs des deux items sont perdus définitivement.
- `add_column(..., nullable=False)` ajoute une colonne obligatoire à une table qui a déjà
  des lignes, PostgreSQL ne sait pas quoi y mettre pour les lignes existantes, donc la
  migration échoue (`column "prix_jour" contains null values`).

## Correction

La migration a été corrigée à la main pour faire un vrai renommage :

    def upgrade() -> None:
        op.alter_column("items", "tarif_jour", new_column_name="prix_jour")

    def downgrade() -> None:
        op.alter_column("items", "prix_jour", new_column_name="tarif_jour")


## Vérification

Après `alembic upgrade head` :

    SELECT id, titre, prix_jour FROM items;

     id |  titre   | prix_jour
    ----+----------+-----------
      1 | Perceuse |     15.00
      2 | Tente    |     20.00

Les tarifs sont conservés.

## Conclusion

- `--autogenerate` produit un brouillon, pas une migration : il faut toujours la relire
  avant de l'appliquer.
- Alembic ne détecte pas les renommages
- Pour renommer une colonne, il faut écrire soi-même `op.alter_column(..., new_column_name=...)`,sans oublier le `downgrade()`.


J'ai choisi un gestionnaire d'exceptions global plutôt qu'un try/except dans chaque route afin que la correspondance entre erreur métier et code HTTP est écrite à un seul endroit, donc on ne pourra pas l'oublier dans une nouvelle route.

# Modifications imposées au frontend

En passant à PostgreSQL, la liste et le détail des items ont continué à fonctionner sans
aucune modification du frontend, car le contrat de lecture n'a pas changé. En revanche, la
création d'un item a échoué avec le message « owner_id : Field required ». La raison est
qu'en base, un item doit obligatoirement appartenir à un utilisateur (la colonne `owner_id`
est `NOT NULL`, avec une clé étrangère vers `users`). Le schéma `ItemCreate` exige donc
maintenant le champ `owner_id`, que le formulaire du TP 1 n'envoyait pas. Le frontend a bien
affiché l'erreur 422, ce qui nous montre que la gestion d'erreurs du TP 1 fonctionnait.
Pour corriger, j'ai du ajouter `"owner_id": 1` dans les données envoyées par la route de création
(`frontend/app/routers/items.py`).J'ai aussi créé un utilisateur « Démo » en base, pour que l'utilisateur 1 existe. C'est
provisoire, la ligne est marquée `# TODO séance 5`, car en séance 5 le propriétaire
sera l'utilisateur connecté.

J'ai aussi remarqué que le tarif est maintenant renvoyé sous forme de texte (`"8.50"`) au
lieu d'un nombre, car la colonne est de type `Numeric` et Pydantic sérialise les `Decimal` en
chaîne pour ne pas perdre de précision. 


Pour les réservations, le contrat a aussi changé :
- l'annulation se fait maintenant avec `PATCH /reservations/{id}` et `{"statut": "annulee"}`,
  au lieu de `POST /reservations/{id}/annuler`. Je l'ai changé dans `api_client.py` ;
- il faut envoyer `borrower_id` (celui qui emprunte). Je l'ai mis à 1 (`# TODO séance 5`) ;
- le backend renvoie 409 si les dates sont déjà prises ou si l'objet n'est pas disponible.
  J'ai ajouté le 409 dans le formulaire de réservation, pour afficher un message
  au lieu d'une page d'erreur.



# Débusquer un N+1

J'ai ajouté le propriétaire (`owner`) dans les items renvoyés par l'API. Il contient
seulement `id` et `display_name`, pas l'email ni le mot de passe.

Pour tester, j'ai créé 20 items répartis entre 10 utilisateurs, puis j'ai appelé
`GET /items?limit=50` en comptant les requêtes SQL dans les logs.

**Avant : 11 requêtes.** Une requête pour la liste des items, puis une requête par
propriétaire. Je n'ai du écrire aucune boucle en effet c'est FastAPI qui, en transformant chaque
item en JSON (`response_model=list[ItemRead]`), lit `item.owner`. À chaque fois,
SQLAlchemy va chercher le propriétaire avec une nouvelle requête.

**Correction :** dans `ItemRepository.list_all`, j'ai ajouté
`.options(selectinload(Item.owner))`. SQLAlchemy charge alors tous les propriétaires
d'un coup.

**Après : 2 requêtes.** Une pour les items, une pour tous les propriétaires. Ce nombre
reste à 2, même s'il y a beaucoup plus d'items.

