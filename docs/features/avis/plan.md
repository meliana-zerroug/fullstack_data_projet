# Plan d’implémentation — avis

**Fiche** : [fiche.md](fiche.md)  
**Statut** : validé

## 1. Rappel du périmètre

- **User stories couvertes** : US-01, US-02 et US-03.
- **Hors plan** : évaluation de l’emprunteur par le prêteur, modération et signalement, réponses aux avis, notifications, clôture automatique, notes par critère, tri ou filtrage par note, affichage des commentaires individuels.

## 2. Décisions retenues

- Ajouter `POST /reservations/{reservation_id}/terminer` pour la clôture manuelle. L’opération est autorisée uniquement au propriétaire de l’objet et uniquement pour une réservation active ; la route existante d’annulation reste inchangée.
- Créer une table `avis` : un avis par réservation, avec `note` entière de 1 à 5 et `commentaire` facultatif de 1000 caractères maximum. L’emprunteur est déterminé par la réservation, jamais par le corps de la requête.
- Ajouter `POST /reservations/{reservation_id}/avis` pour publier un avis. Il n’existe pas de route de modification ni de suppression.
- Ajouter `GET /items/{item_id}/reputation`, accessible sans authentification. La réponse contient la moyenne arrondie à une décimale et le nombre d’avis du prêteur sur tous ses objets. Sans avis, la moyenne vaut `null` et le nombre vaut `0`. Les commentaires ne sont pas exposés.
- Placer les règles métier dans les services et les requêtes d’agrégation dans les repositories, conformément aux couches existantes.
- Garantir l’unicité en base, en plus de la vérification métier. En cas de doublon concurrent, traduire spécifiquement la violation de cette contrainte en conflit `409`, sans masquer les autres erreurs d’intégrité.
- Ne pas ajouter de dépendance frontend : aucun framework de tests frontend n’existe actuellement. Les parcours frontend sont validés par la recette manuelle, les règles serveur par les tests API.

## 3. Étapes

### Étape 1 — Permettre au propriétaire de terminer une réservation

- **Objectif** : ajouter la clôture manuelle (prérequis de la feature), avec contrôle de propriété et de statut côté serveur.
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_reservations.py`
- **Changements** :
  - Ajouter `ReservationService.terminer`, qui vérifie l’existence, puis que l’utilisateur est propriétaire de l’objet, puis que la réservation est active, et passe son statut à `terminee`.
  - Ajouter `POST /reservations/{reservation_id}/terminer`, protégé par authentification et sans champ de statut fourni par le client.
  - Retourner les erreurs métier habituelles : `401` si anonyme, `403` si l’utilisateur n’est pas le propriétaire de l’objet (y compris l’emprunteur), `404` si la réservation est absente, `409` si elle est annulée ou déjà terminée.
- **Tests à écrire** :
  - `test_ac_01_1_proprietaire_termine_reservation_active`
  - `test_ac_01_2_anonyme_ne_peut_pas_terminer`
  - `test_ac_01_3_emprunteur_et_autre_utilisateur_ne_peuvent_pas_terminer`
  - `test_ac_01_4_reservation_annulee_ou_terminee_reste_inchangee`
  - `test_ac_01_5_reservation_absente_ne_modifie_aucune_donnee`
- **Critères d’acceptation couverts** : AC-01.1 à AC-01.5.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_reservations.py
  ```

### Étape 2 — Ajouter le modèle Avis et sa migration

- **Objectif** : préparer la persistance des avis sans changer le comportement des parcours existants.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` — nouveau modèle `Avis`.
  - `backend/app/models/__init__.py` — enregistrer le modèle dans les métadonnées.
  - `backend/alembic/versions/<revision>_ajout_avis.py` — nouvelle migration.
- **Changements** :
  - Ajouter une clé étrangère nommée vers la réservation (`ON DELETE CASCADE`), une contrainte `UNIQUE` nommée sur `reservation_id` et une contrainte `CHECK` nommée sur la note (`note BETWEEN 1 AND 5`).
  - Si la migration de création d’`avis` a déjà été appliquée sans nommer sa clé étrangère, conserver cette migration intacte et créer une migration ultérieure pour nommer la contrainte existante.
  - Aucune donnée existante à migrer.
  - Relire la migration générée : elle ne contient que la création de la table `avis` (aucun `drop_column` ni `drop_table` sur une table existante), et son `downgrade()` supprime la table `avis`.
- **Tests à écrire** : aucun critère fonctionnel livré dans cette étape.
- **Critères d’acceptation couverts** : aucun.
- **Vérification** : appliquer la migration, tester l’aller-retour, puis lancer les tests backend existants.

  ```bash
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend pytest
  ```

### Étape 3 — Créer et sécuriser la publication d’un avis

- **Objectif** : permettre à l’emprunteur d’une réservation terminée de publier au plus un avis valide.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` — nouveau schéma d’entrée strict et schéma de lecture.
  - `backend/app/repositories/avis.py` — nouveau repository.
  - `backend/app/services/avis.py` — nouveau service métier.
  - `backend/app/api/deps.py` — dépendance du service.
  - `backend/app/routers/avis.py` — nouvelle route de publication.
  - `backend/app/main.py` — enregistrer le router.
  - `backend/tests/test_avis.py` — nouveaux tests.
- **Changements** :
  - Valider une note entière stricte entre 1 et 5 et un commentaire facultatif de 1000 caractères maximum, dans le schéma Pydantic.
  - Sur `POST /reservations/{reservation_id}/avis`, prendre l’identité exclusivement depuis `CurrentUser` et vérifier que l’utilisateur est l’emprunteur et que la réservation est terminée.
  - Refuser les doublons en service et en base. Aucune route de modification ou de suppression n’est créée.
  - Retourner les erreurs métier habituelles : `401` si anonyme, `403` si l’utilisateur n’est pas l’emprunteur (y compris le prêteur), `404` si la réservation est absente, `409` si la réservation n’est pas terminée ou si un avis existe déjà, `422` si la note ou le commentaire est invalide.
- **Tests à écrire** :
  - `test_ac_02_1_emprunteur_publie_note_et_commentaire_facultatif`
  - `test_ac_02_2_anonyme_ne_peut_pas_publier_avis`
  - `test_ac_02_3_preteur_et_tiers_ne_peuvent_pas_publier_avis`
  - `test_ac_02_4_reservation_active_ou_annulee_refuse_avis`
  - `test_ac_02_5_second_avis_ne_remplace_pas_le_premier`
  - `test_ac_02_6_champs_avis_invalides_sont_refuses` — paramétré : note absente, non entière, inférieure à 1, supérieure à 5, commentaire de plus de 1000 caractères.
  - `test_ac_02_7_reservation_absente_refuse_avis`
  - `test_ac_02_8_avis_publie_ne_peut_pas_etre_modifie_ou_supprime` — une tentative de modification ou de suppression échoue et l’avis reste inchangé.
- **Critères d’acceptation couverts** : AC-02.1 à AC-02.8.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_avis.py
  ```

### Étape 4 — Exposer la réputation publique du prêteur

- **Objectif** : calculer une réputation agrégée sur tous les objets du prêteur, sans exposer les commentaires.
- **Fichiers touchés** :
  - `backend/app/repositories/avis.py`
  - `backend/app/services/avis.py`
  - `backend/app/schemas/avis.py`
  - `backend/app/routers/avis.py`
  - `backend/tests/test_avis.py`
- **Changements** :
  - Ajouter `GET /items/{item_id}/reputation`, public, calculé en une seule requête d’agrégation (`AVG` et `COUNT`) sur les avis, réservations et objets du prêteur : pas de N+1.
  - Vérifier que l’objet existe (`404` sinon) ; retourner la moyenne arrondie à une décimale et le nombre total d’avis.
  - Sans avis, retourner `note_moyenne: null` et `nombre_avis: 0`. Ne retourner aucun commentaire.
- **Tests à écrire** :
  - `test_ac_03_1_reputation_agrege_les_avis_de_tous_les_objets_du_preteur`
  - `test_ac_03_2_sans_avis_aucune_moyenne_n_est_affichee`
- **Critères d’acceptation couverts** : AC-03.1 et AC-03.2.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_avis.py
  ```

### Étape 5 — Ajouter les actions de clôture et d’avis dans le parcours réservation

- **Objectif** : rendre la clôture et la publication d’un avis accessibles depuis la page de l’objet.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - Ajouter au client API les appels de clôture et de publication, avec le jeton passé en paramètre.
  - Ajouter un formulaire `POST` « Clôturer » à côté des réservations actives, et un formulaire d’avis (note de 1 à 5, commentaire facultatif) à côté des réservations terminées.
  - Afficher une confirmation de succès et un message clair pour les erreurs `403`, `409` et `422`.
  - L’API reste l’autorité pour les permissions : le formulaire n’envoie ni identité ni propriétaire.
- **Tests à écrire** : aucun test automatisé frontend n’existe dans le projet ; recette manuelle des formulaires et des messages d’erreur.
- **Critères d’acceptation couverts** : parcours frontend de US-01 et US-02 ; les critères serveur restent couverts aux étapes 1 et 3.
- **Vérification** : `docker compose up -d`, puis jouer les points 1 à 4 de la recette manuelle ci-dessous.

### Étape 6 — Afficher la réputation sur la page de l’objet

- **Objectif** : présenter la réputation du prêteur sur l’annonce, sans afficher les avis individuels.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - Appeler la route publique de réputation depuis la page de détail.
  - Afficher la moyenne sur 5 à une décimale et le nombre d’avis si le nombre est positif ; sinon indiquer « Aucun avis pour ce prêteur ».
  - Ne pas afficher les commentaires.
- **Tests à écrire** : recette manuelle du cas avec avis et du cas sans avis.
- **Critères d’acceptation couverts** : parcours d’affichage de US-03 ; les critères serveur restent couverts à l’étape 4.
- **Vérification** : `docker compose up -d`, puis jouer les points 5 et 6 de la recette manuelle ci-dessous.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---:|
| AC-01.1 | `test_ac_01_1_proprietaire_termine_reservation_active` | 1 |
| AC-01.2 | `test_ac_01_2_anonyme_ne_peut_pas_terminer` | 1 |
| AC-01.3 | `test_ac_01_3_emprunteur_et_autre_utilisateur_ne_peuvent_pas_terminer` | 1 |
| AC-01.4 | `test_ac_01_4_reservation_annulee_ou_terminee_reste_inchangee` | 1 |
| AC-01.5 | `test_ac_01_5_reservation_absente_ne_modifie_aucune_donnee` | 1 |
| AC-02.1 | `test_ac_02_1_emprunteur_publie_note_et_commentaire_facultatif` | 3 |
| AC-02.2 | `test_ac_02_2_anonyme_ne_peut_pas_publier_avis` | 3 |
| AC-02.3 | `test_ac_02_3_preteur_et_tiers_ne_peuvent_pas_publier_avis` | 3 |
| AC-02.4 | `test_ac_02_4_reservation_active_ou_annulee_refuse_avis` | 3 |
| AC-02.5 | `test_ac_02_5_second_avis_ne_remplace_pas_le_premier` | 3 |
| AC-02.6 | `test_ac_02_6_champs_avis_invalides_sont_refuses` | 3 |
| AC-02.7 | `test_ac_02_7_reservation_absente_refuse_avis` | 3 |
| AC-02.8 | `test_ac_02_8_avis_publie_ne_peut_pas_etre_modifie_ou_supprime` | 3 |
| AC-03.1 | `test_ac_03_1_reputation_agrege_les_avis_de_tous_les_objets_du_preteur` | 4 |
| AC-03.2 | `test_ac_03_2_sans_avis_aucune_moyenne_n_est_affichee` | 4 |

## 5. Migration et retour arrière

- La migration est réversible : le `downgrade()` supprime la table `avis`, avec ses contraintes et index.
- Aucune donnée existante n’est transformée. En revanche, les avis déjà publiés sont perdus si le `downgrade` est exécuté : tester ce retour arrière avant d’avoir des avis réels.
- Pour annuler la feature après livraison : retirer d’abord les formulaires et l’affichage du frontend, puis revenir à la révision précédente avec `alembic downgrade -1`, après avoir décidé explicitement si les avis doivent être conservés.

## 6. Recette manuelle

1. Avec un compte prêteur, créer deux objets. Avec un autre compte, réserver chacun d’eux.
2. En tant que prêteur, clôturer une réservation active : son statut devient « terminée ». Vérifier que l’emprunteur ne peut pas la clôturer, et qu’une réservation annulée ou déjà terminée ne peut pas l’être.
3. En tant qu’emprunteur de la réservation terminée, publier une note avec commentaire. Vérifier qu’un second avis est refusé avec un message clair, ainsi qu’un avis sur une réservation active, et une note hors de 1 à 5.
4. Vérifier qu’aucun bouton ne permet de modifier ou de supprimer l’avis publié.
5. Ouvrir l’annonce : la moyenne et le nombre d’avis du prêteur apparaissent, sans commentaire. Ajouter un avis sur le second objet et vérifier que la réputation agrège les deux.
6. Ouvrir l’annonce d’un prêteur sans avis : « Aucun avis pour ce prêteur » s’affiche, sans moyenne.
