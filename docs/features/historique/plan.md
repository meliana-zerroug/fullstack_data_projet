# Plan d'implémentation — Historique

> Plan limité au MVP de la fiche validée.

**Fiche** : [fiche.md](./fiche.md)  
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes : US-01, US-02.
- Le MVP fournit une page unique permettant de consulter les emprunts et les prêts de l'utilisateur connecté.
- Hors plan :
  - filtres et recherche ;
  - export et statistiques ;
  - pagination ;
  - consultation de l'historique d'un autre utilisateur ;
  - modification de la liste publique des réservations d'un objet.

## 2. Décisions retenues

- Route API : `GET /reservations/historique`.
- La route utilise exclusivement `CurrentUser`, sans accepter d'identifiant emprunteur ou prêteur dans les paramètres.
- Réponse contenant deux ensembles distincts :
  - `emprunts` : réservations dont `borrower_id` correspond à l'utilisateur connecté ;
  - `prets` : réservations portant sur un objet dont `owner_id` correspond à l'utilisateur connecté.
- Chaque entrée expose l'identifiant de la réservation, l'identifiant et le titre de l'objet, les dates de début et de fin, ainsi que le statut.
- Les réservations sont triées par `date_debut` décroissante, puis par `id` décroissant.
- Une réservation portant sur un objet emprunté à soi-même peut apparaître dans les deux listes.
- Aucune migration n'est nécessaire.
- Route frontend : `GET /historique`.
- L'utilisateur anonyme est redirigé vers `/connexion?suivant=/historique`.
- La page affiche deux sections : « Mes emprunts » et « Mes prêts ».

## 3. Étapes

### Étape 1 — Ajouter les lectures filtrées des réservations

- **Objectif** : fournir au dépôt les requêtes permettant de récupérer séparément les emprunts et les prêts avec le titre des objets.
- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/app/schemas/reservation.py`
  - `backend/tests/test_reservations.py`
- **Changements** :
  - Ajouter au dépôt une méthode de lecture des réservations par emprunteur.
  - Ajouter une méthode de lecture des réservations par propriétaire des objets associés.
  - Utiliser une jointure avec `Item` pour éviter les chargements répétés des titres.
  - Trier les deux listes par date de début décroissante, puis par identifiant décroissant.
  - Ajouter les schémas Pydantic de réponse de l'historique :
    - entrée contenant `id`, `item_id`, `item.titre`, `date_debut`, `date_fin` et `statut` ;
    - objet global contenant `emprunts` et `prets`.
- **Tests à écrire** :
  - `test_ac_01_4_historique_emprunts_exclut_autres_emprunteurs` : vérifie le filtrage par emprunteur.
  - `test_ac_01_5_historique_emprunts_est_trie_du_plus_recent` : vérifie l'ordre décroissant.
  - `test_ac_02_4_historique_prets_exclut_autres_proprietaires` : vérifie le filtrage par propriétaire.
  - `test_ac_02_5_historique_prets_est_trie_du_plus_recent` : vérifie l'ordre décroissant.
- **Critères d'acceptation couverts** : AC-01.4, AC-01.5, AC-02.4, AC-02.5
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "ac_01_4 or ac_01_5 or ac_02_4 or ac_02_5"
  ```

### Étape 2 — Exposer l'historique authentifié par l'API

- **Objectif** : centraliser les règles métier et servir les emprunts et prêts de l'utilisateur courant sur une route sécurisée.
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
- **Changements** :
  - Ajouter une méthode métier retournant les emprunts et les prêts distincts.
  - Passer l'identifiant uniquement depuis `CurrentUser`.
  - Ajouter `GET /reservations/historique` avant la route dynamique `/{reservation_id}`.
  - Déclarer la réponse avec les schémas Pydantic d'historique.
  - Conserver la réponse anonyme en `401` grâce à l'authentification existante.
- **Tests à écrire** :
  - `test_ac_01_1_historique_emprunts_affiche_details` : titre, dates et statut présents.
  - `test_ac_01_2_historique_emprunts_vide_retourne_etat_vide` : liste `emprunts` vide.
  - `test_ac_01_3_historique_emprunts_anonyme_retourne_401` : aucune donnée anonyme.
  - `test_ac_02_1_historique_prets_affiche_details` : titre, dates et statut présents.
  - `test_ac_02_2_historique_prets_vide_retourne_etat_vide` : liste `prets` vide.
  - `test_ac_02_3_historique_prets_anonyme_retourne_401` : aucune donnée anonyme.
  - Réécrire les tests AC-01.4 et AC-02.4 au niveau API : un utilisateur connecté
    appelle GET /reservations/historique et ne reçoit aucune réservation d'un autre
    emprunteur ni d'un objet d'un autre propriétaire.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.5, AC-02.1 à AC-02.5
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "historique"
  ```

### Étape 3 — Ajouter la page frontend de l'historique

- **Objectif** : permettre à l'utilisateur connecté d'accéder à ses emprunts et prêts depuis le menu.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/base.html`
  - `frontend/app/templates/reservations/historique.html` à créer
- **Changements** :
  - Ajouter `get_history(token)` dans `ApiClient`, appelant `GET /reservations/historique`.
  - Ajouter `GET /historique` dans le routeur frontend.
  - Rediriger immédiatement l'anonyme vers la connexion avec `/historique` comme destination.
  - Ajouter un lien « Historique » dans le menu uniquement pour les utilisateurs connectés.
  - Créer la page avec deux sections distinctes.
  - Dans chaque section, afficher le titre de l'objet, les dates de début et de fin et le statut.
  - Afficher respectivement « Aucun emprunt » ou « Aucun prêt » lorsqu'une liste est vide.
- **Tests à écrire** :
  - Aucun ajout automatisé frontend n'est prévu dans l'état actuel du dépôt.
  - La vérification se fera par recette manuelle et appels API.
- **Critères d'acceptation couverts** : AC-01.1, AC-01.2, AC-01.3, AC-02.1, AC-02.2, AC-02.3
- **Vérification** :

  ```bash
  docker compose up --build -d
  ```

  Puis ouvrir `http://localhost:8080/historique` en étant connecté et déconnecté.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_historique_emprunts_affiche_details` | 2 |
| AC-01.2 | `test_ac_01_2_historique_emprunts_vide_retourne_etat_vide` | 2 |
| AC-01.3 | `test_ac_01_3_historique_emprunts_anonyme_retourne_401` | 2 |
| AC-01.4 | `test_ac_01_4_historique_emprunts_exclut_autres_emprunteurs` | 2 |
| AC-01.5 | `test_ac_01_5_historique_emprunts_est_trie_du_plus_recent` | 1 |
| AC-02.1 | `test_ac_02_1_historique_prets_affiche_details` | 2 |
| AC-02.2 | `test_ac_02_2_historique_prets_vide_retourne_etat_vide` | 2 |
| AC-02.3 | `test_ac_02_3_historique_prets_anonyme_retourne_401` | 2 |
| AC-02.4 | `test_ac_02_4_historique_prets_exclut_autres_proprietaires` | 2 |
| AC-02.5 | `test_ac_02_5_historique_prets_est_trie_du_plus_recent` | 1 |

## 5. Migration et retour arrière

- Aucun changement de schéma ni aucune migration.
- Aucun downgrade à prévoir.
- Pour annuler la fonctionnalité après livraison :
  - retirer le lien du menu ;
  - retirer la route `GET /historique` et son template ;
  - retirer les méthodes frontend API et backend d'historique ;
  - aucune donnée existante n'est supprimée ni modifiée.

## 6. Recette manuelle

1. Se connecter avec un utilisateur ayant au moins une réservation en tant qu'emprunteur.
2. Ouvrir l'historique depuis le menu.
3. Vérifier que les emprunts affichent le titre, les dates de début et de fin et le statut.
4. Vérifier que les emprunts sont ordonnés du plus récent au plus ancien.
5. Se connecter avec un utilisateur ayant au moins une réservation portant sur ses objets.
6. Vérifier séparément les prêts, avec le titre, les dates et le statut.
7. Vérifier qu'aucune réservation d'un autre emprunteur ou portant sur un objet d'un autre propriétaire n'est affichée.
8. Se déconnecter et ouvrir directement `/historique`.
9. Vérifier une redirection vers la page de connexion.
10. Avec un compte ne possédant ni emprunt ni prêt, vérifier les deux états vides.