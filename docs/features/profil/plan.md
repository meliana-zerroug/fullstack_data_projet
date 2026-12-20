# Plan d’implémentation — profil

**Fiche** : [fiche.md](fiche.md)  
**Statut** : validée

## 1. Rappel du périmètre

- **User stories couvertes** : US-01 et US-02.
- **Hors plan** : changement d’adresse email, récupération par email, suppression de compte, photo de profil, affichage des avis et de leur auteur, révocation des sessions existantes.

## 2. Décisions retenues

- Modifier le nom via `PATCH /auth/me`, en prenant l’identité exclusivement depuis `CurrentUser`. Le changement ne demande pas une nouvelle confirmation du mot de passe.
- Modifier le mot de passe via `PUT /auth/me/password`, avec ancien et nouveau mot de passe. Refuser un ancien mot de passe incorrect et un nouveau identique à l’ancien.
- Garder les sessions déjà ouvertes jusqu’à l’expiration de leur jeton ; aucun mécanisme de révocation n’existe actuellement.
- Créer un `ProfileService` pour les règles métier et ajouter une méthode de mise à jour à `UserRepository`. Le dépôt ne fait pas de commit ; la transaction reste gérée par la dépendance de base de données existante.
- Réutiliser les fonctions de hachage et de vérification actuelles. Ne jamais renvoyer le mot de passe ni son empreinte.
- Aucun changement de schéma de base ni migration n’est nécessaire.
- Pas de tests automatisés frontend ni de nouvelle dépendance : valider le parcours web par recette manuelle.

## 3. Étapes

### Étape 1 — Ajouter les règles métier et la validation du profil

- **Objectif** : permettre de modifier le nom et le mot de passe au niveau métier, avec les validations de la fiche.
- **Fichiers touchés** :
  - `backend/app/schemas/user.py`
  - `backend/app/repositories/user.py`
  - `backend/app/services/profile.py` — nouveau.
  - `backend/tests/test_profil.py` — nouveau.
- **Changements** :
  - Ajouter des schémas d’entrée stricts : nom de 2 à 80 caractères ; nouveau mot de passe de 12 à 128 caractères ; refus si le nouveau mot de passe est identique à l’ancien.
  - Ajouter une opération de mise à jour utilisateur au dépôt, sans commit.
  - Ajouter un service qui modifie le nom, vérifie l’ancien mot de passe, puis hache et enregistre le nouveau.
  - Lever l’exception métier existante d’accès refusé en cas d’ancien mot de passe incorrect.
- **Tests à écrire** :
  - `test_profil_ac_01_1_service_enregistre_nom_affiche` : le nom valide est enregistré.
  - `test_profil_ac_01_3_schema_refuse_nom_invalide` : nom vide, trop court ou trop long.
  - `test_profil_ac_02_1_service_remplace_mot_de_passe` : l’ancien mot de passe valide permet le remplacement.
  - `test_profil_ac_02_3_service_refuse_ancien_incorrect` : aucun changement si l’ancien mot de passe est incorrect.
  - `test_profil_ac_02_4_schema_refuse_nouveau_mot_de_passe_hors_limites`.
  - `test_profil_ac_02_5_schema_refuse_mot_de_passe_identique`.
- **Critères d’acceptation couverts** : règles métier et validation de AC-01.1, AC-01.3, AC-02.1, AC-02.3, AC-02.4 et AC-02.5.
- **Vérification** :
  ```bash
  docker compose run --rm backend pytest tests/test_profil.py
  ```

### Étape 2 — Exposer les modifications dans l’API authentifiée

- **Objectif** : rendre les opérations métier accessibles à l’utilisateur connecté sans permettre de modifier le compte d’une autre personne.
- **Fichiers touchés** :
  - `backend/app/api/deps.py`
  - `backend/app/routers/auth.py`
  - `backend/tests/test_profil.py`
- **Changements** :
  - Ajouter la dépendance du `ProfileService`.
  - Ajouter `PATCH /auth/me` et `PUT /auth/me/password`, utilisant `CurrentUser` et les schémas de l’étape 1.
  - Ne pas accepter d’identifiant utilisateur dans le corps des requêtes.
  - Retourner les données de compte sans mot de passe ni empreinte. Conserver les erreurs de validation Pydantic et traduire l’ancien mot de passe incorrect avec l’exception métier existante.
  - Vérifier que le nouveau nom est renvoyé par `/auth/me` et apparaît comme `owner.display_name` sur une annonce.
- **Tests à écrire** :
  - `test_profil_ac_01_1_api_affiche_nom_sur_profil_et_owner_annonce`
  - `test_profil_ac_01_2_api_refuse_anonyme_nom`
  - `test_profil_ac_01_3_api_refuse_nom_invalide`
  - `test_profil_ac_02_1_api_nouveau_valide_ancien_invalide`
  - `test_profil_ac_02_2_api_refuse_anonyme_mot_de_passe`
  - `test_profil_ac_02_3_api_ancien_incorrect_ne_modifie_pas`
  - `test_profil_ac_02_4_api_refuse_nouveau_hors_limites`
  - `test_profil_ac_02_5_api_refuse_nouveau_identique`
- **Critères d’acceptation couverts** : AC-01.1 à AC-01.3 et AC-02.1 à AC-02.5.
- **Vérification** :
  ```bash
  docker compose run --rm backend pytest tests/test_profil.py tests/test_auth.py
  ```

### Étape 3 — Ajouter les formulaires frontend et effectuer la recette

- **Objectif** : permettre à l’utilisateur de modifier ses informations depuis une page de profil, sans accès direct du frontend à la base.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/main.py`
  - `frontend/app/routers/profile.py` — nouveau.
  - `frontend/app/templates/base.html`
  - `frontend/app/templates/profil.html` — nouveau.
- **Changements** :
  - Ajouter au client API les appels de lecture du profil et de modification du nom et du mot de passe.
  - Créer la page `/profil`, protégée par le jeton du cookie existant, avec deux formulaires distincts.
  - Ajouter un lien vers le profil pour les utilisateurs connectés.
  - Afficher les confirmations et erreurs de validation utiles ; ne pas réafficher les champs de mot de passe après une soumission.
  - Ne pas ajouter de tests frontend automatisés ni d’outillage de test.
    - Dans le formulaire du mot de passe, intercepter le 403 de l'API (ancien mot de
    passe incorrect) et le 422, et réafficher la page profil avec un message en
    français (« L'ancien mot de passe est incorrect. »), au lieu de laisser le
    gestionnaire global afficher la page d'erreur.
- **Tests à écrire** : aucun test automatisé frontend ; recette manuelle ci-dessous.
- **Critères d’acceptation couverts** : parcours navigateur de AC-01.1 à AC-01.3 et AC-02.1 à AC-02.5.
- **Vérification** : démarrer l’application et jouer la recette manuelle complète.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---:|
| AC-01.1 | `test_profil_ac_01_1_api_affiche_nom_sur_profil_et_owner_annonce` ; vérification de la page profil en recette | 2–3 |
| AC-01.2 | `test_profil_ac_01_2_api_refuse_anonyme_nom` | 2 |
| AC-01.3 | `test_profil_ac_01_3_api_refuse_nom_invalide` | 2 |
| AC-02.1 | `test_profil_ac_02_1_api_nouveau_valide_ancien_invalide` | 2 |
| AC-02.2 | `test_profil_ac_02_2_api_refuse_anonyme_mot_de_passe` | 2 |
| AC-02.3 | `test_profil_ac_02_3_api_ancien_incorrect_ne_modifie_pas` | 2 |
| AC-02.4 | `test_profil_ac_02_4_api_refuse_nouveau_hors_limites` | 2 |
| AC-02.5 | `test_profil_ac_02_5_api_refuse_nouveau_identique` | 2 |

## 5. Migration et retour arrière

- Aucune migration : les champs de nom affiché et d’empreinte du mot de passe existent déjà.
- Pour annuler la fonctionnalité, retirer les formulaires et les routes de modification sans rétablir les anciennes valeurs. Les noms modifiés et les nouvelles empreintes restent compatibles avec les parcours existants.
- Ne pas supprimer ni réinitialiser les empreintes de mot de passe lors d’un retour arrière.

## 6. Recette manuelle

1. Démarrer l’application avec `docker compose up --build -d` et vérifier qu’elle répond.
2. Se connecter avec un compte qui possède une annonce, puis ouvrir `/profil`. Vérifier que le nom actuel est affiché.
3. Changer le nom. Vérifier qu’il apparaît sur la page profil et, dans l’API, dans le champ `owner` de l’annonce. Vérifier que l’annonce et le compte restent associés.
4. Essayer un nom invalide. Vérifier qu’un message d’erreur est présenté et que le nom précédent demeure.
5. Avec l’ancien mot de passe incorrect, tenter de changer le mot de passe ; vérifier le refus et que l’ancien mot de passe fonctionne toujours.
6. Essayer un nouveau mot de passe hors limites, puis identique à l’ancien ; vérifier le refus des deux modifications.
7. Changer le mot de passe avec l’ancien correct et un nouveau valide. Vérifier que la session actuelle reste active, puis se déconnecter : la connexion avec l’ancien mot de passe échoue et celle avec le nouveau réussit.
8. En navigation privée ou après déconnexion, tenter d’ouvrir `/profil` et vérifier le retour au parcours de connexion.
9. Faire passer le parcours de changement du nom puis du mot de passe à 5 utilisateurs, sans aide et avec chronomètre : la cible est atteinte si les 5 réussissent chacun en moins de 2 minutes (100 %).