# GearShare

Application de prêt de matériel entre particuliers ->  un utilisateur propose ses
objets, un autre les réserve, puis laisse un avis une fois le prêt terminé.


**Membres du groupe** :
- Damien Ledey
- Meliana Zerroug

## Lancer le projet

Il faut seulement Git et Docker Desktop.

```bash
git clone https://github.com/meliana-zerroug/fullstack_data_projet.git
cd fullstack_data_projet
cp .env.example .env
docker compose up --build
```

- Application : http://localhost:8080
- API (documentation Swagger) : http://localhost:8000/docs

Les migrations sont appliquées automatiquement au démarrage (service `migrate`), et
la base de test `gearshare_test` est créée au premier lancement
(script `db/init/01-create-test-db.sql`).

Pour lancer les tests :

```bash
docker compose run --rm backend pytest
```

-> 153 tests passent.

Le fichier `.env.example` contient des valeurs de développement. `JWT_SECRET` est
à remplacer par un vrai secret hors développement, et le fichier `.env` n'est
jamais commité.

## Fonctionnalités de base

- Inscription et connexion avec un jeton JWT.
- Proposer un objet, le modifier, le supprimer (seulement par son propriétaire).
- Réserver un objet, avec une contrainte en base qui empêche deux réservations
  actives qui se chevauchent.
- Clôturer un prêt, laisser un avis, et voir la réputation du prêteur.

### Les features du projet

Chaque feature a sa fiche et son plan dans `docs/features/<feature>/`, et elle est
passée par une pull request relue par l'autre membre du groupe.

| Feature | Ce qu'elle fait | Dossier |
|---|---|---|
| Historique | une page « mes emprunts » et « mes prêts » | [historique](docs/features/historique/) |
| Filtre par prix | filtrer les objets par tarif minimum et maximum | [filtre-prix](docs/features/filtre-prix/) |
| Profil | changer son nom affiché et son mot de passe | [profil](docs/features/profil/) |
| Image des objets | le propriétaire ajoute, remplace ou retire une image | [illustration-item](docs/features/illustration-item/) |
| Filtre par nom | chercher un objet par son nom | Damien | [filtre-nom](docs/features/filtre-nom/) |
| Changement visuel | formulaires encadrés, menu et boutons plus lisibles | - |

Les traces de nos prompts et de leurs itérations sont dans les journaux
`utilisation-agent.md` de chaque feature.

## Retour d'expérience sur l'agent

### Ce que l'agent a bien fait

- **Il trouvait des problèmes auxquels on n'avait pas pensé.**
  - Historique : il a repéré que la route `GET /reservations` est publique
    (n'importe qui peut lister toutes les réservations).
  - Profil : il a remarqué tout seul qu'un jeton JWT ne peut pas être révoqué, donc
    qu'après un changement de mot de passe les sessions déjà ouvertes restent
    actives.
  - Profil : avant d'écrire le plan, il a vu que la fiche promettait un nom visible
    sur les avis, alors que les avis n'affichent pas leur auteur.
- **Il respectait le périmètre du plan** quand le prompt le demandait il
  touchait bien que les fichiers prévus.
- **Il connaissait les pièges techniques** : déclarer `/reservations/historique`
  avant `/{reservation_id}` (sinon FastAPI prend « historique » pour un numéro),
  charger les objets avec une jointure pour éviter le problème N+1, appliquer les
  filtres avant la pagination.

### Où il s'est trompé, et comment on s'en est rendu compte

| Erreur de l'agent | Comment on l'a vue | Ce qu'on a corrigé |
|---|---|---|
| Des métriques impossibles à mesurer, qui demandaient un suivi qui n'existe pas (filtre prix, profil) | en relisant la fiche | remplacées par un test avec des utilisateurs |
| Des tests frontend prévus dans le plan, alors que le projet n'a aucune infrastructure pour ça (filtre prix) | en relisant le plan et le Dockerfile du frontend | remplacés par une recette manuelle |
| Les tests d'isolation de l'historique ne testaient que la requête SQL, pas l'API | en relisant le plan | déplacés au niveau de l'API |
| Deux tests avec le même nom dans un fichier, le deuxième remplace le premier sans erreur, et un test disparaît (historique) | en relisant le diff | tests renommés, et un préfixe par feature (`test_historique_ac_...`) |
| Un test de tri créait deux réservations actives qui se chevauchent, ce que l'application interdit (historique) | en relisant le diff | une des deux passée au statut « annulee » |
| Des messages d'erreur en anglais sur la page (« Input should be a valid decimal ») (filtre prix) | en testant la page | messages en français |
| Un mot de passe identique affichait « Les informations fournies sont invalides. » au lieu du vrai message (profil) | en testant la page | le message est reconnu même quand Pydantic le rattache à `body` |
| Dates au format 2027-05-01 et statut sans accent (« annulee ») sur la page (historique) | en testant la page | dates en jj/mm/aaaa, statut « Annulée » |

### Ce qu'on a appris

- **Relire chaque diff avant de commiter.** La plupart des erreurs de l'agent ne
  font pas échouer les tests. Un test écrasé par un autre du même nom, ou un test
  qui passe avec des données impossibles, restent « verts ».
- **Tester la page soi-même.** Le relecteur vérifie le code, pas l'affichage. Il n'a
  vu aucun des problèmes d'affichage du tableau ci-dessus.
- **Les prompts précis marchent mieux.** « Implémente uniquement l'étape 1, ne
  touche à aucun autre fichier » évitait qu'il fasse tout d'un coup. Quand on
  connaissait déjà un piège (le 403 à intercepter, le préfixe « Value error, » de
  Pydantic), l'écrire dans le prompt évitait donc l'erreur.
- **Le relecteur signale aussi des faux défauts.** Il a signalé à chaque fois le
  journal `utilisation-agent.md` comme « hors plan », et les deux espaces de la
  ligne 3 des plans, qui servent à faire un retour à la ligne. Il faut
  trier ses remarques, pas toutes les appliquer.
- **Le planificateur est en lecture seule** : quand il trouvait une erreur dans la
  fiche, il ne pouvait pas la corriger lui-même, il fallait le faire nous même.