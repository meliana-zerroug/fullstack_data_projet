# Plan d’implémentation — filtre par prix

**Fiche** : [fiche.md](fiche.md)  
**Statut** : validé

## 1. Rappel du périmètre

- **User stories couvertes** : US-01.
- **Hors plan** : tri par prix, autres filtres, budget total ou durée, suivi analytique en production et indexation éventuelle.

## 2. Décisions retenues

- Les critères facultatifs sont `tarif_min` et `tarif_max`, dans l’URL de la page et dans les paramètres de l’API. Ils sont conservés au rechargement et peuvent être partagés.
- Les bornes sont inclusives. Le dépôt filtre avant d’appliquer la pagination, sans modifier le comportement des filtres existants.
- Les montants sont des nombres non négatifs avec au plus deux décimales. L’API rejette les valeurs non numériques et les montants invalides. Le service vérifie que le minimum ne dépasse pas le maximum ; cette erreur est traduite en HTTP 422.
- La page transmet les critères à l’API sans exiger d’authentification. Elle conserve les valeurs saisies et distingue l’absence de résultats filtrés d’un catalogue vide.
- Aucun changement de schéma ni migration n’est nécessaire.

## 3. Étapes

### Étape 1 — Ajouter le filtrage au dépôt et au service

- **Objectif** : appliquer les bornes tarifaires au filtrage métier avant la pagination, tout en préservant les appels existants.
- **Fichiers touchés** :
  - [backend/app/repositories/item.py](../../../backend/app/repositories/item.py)
  - [backend/app/services/item.py](../../../backend/app/services/item.py)
  - [backend/app/core/exceptions.py](../../../backend/app/core/exceptions.py)
  - [backend/app/main.py](../../../backend/app/main.py)

- **Changements** :
  - Ajouter les bornes facultatives à la méthode du dépôt et au service de liste.
  - Construire les comparaisons SQLAlchemy `>=` et `<=`, puis appliquer tri et pagination comme aujourd’hui.
  - Lever une exception métier si le minimum dépasse le maximum et la traduire en HTTP 422.
  - Ne pas modifier le résultat d’une liste sans bornes.
- **Tests à écrire** :
  - `test_filtre_prix_ac_us01_01_bornes_inclusives` : les tarifs égaux aux bornes sont inclus.
  - `test_filtre_prix_ac_us01_01_filtre_avant_pagination` : le filtre est appliqué avant le découpage des résultats.
  - `test_filtre_prix_ac_us01_02_minimum_seul` : seuls les tarifs supérieurs ou égaux au minimum restent.
  - `test_filtre_prix_ac_us01_03_maximum_seul` : seuls les tarifs inférieurs ou égaux au maximum restent.
  - `test_filtre_prix_ac_us01_04_sans_borne` : sans bornes, la liste n’est pas restreinte par le prix.
- **Critères couverts** : AC-01.1 à AC-01.4.
- **Vérification** : `docker compose run --rm backend pytest tests/test_filtre_prix.py`

### Étape 2 — Exposer les bornes et valider l’API publique

- **Objectif** : accepter les critères dans la liste publique de l’API et refuser explicitement les valeurs invalides.
- **Fichiers touchés** :
  - [backend/app/routers/items.py](../../../backend/app/routers/items.py)
  - `backend/tests/test_filtre_prix.py`
- **Changements** :
  - Ajouter les paramètres `tarif_min` et `tarif_max` à `GET /items`, avec validation serveur du type, de la non-négativité et de la précision de deux décimales.
  - Transmettre les paramètres au service.
  - Vérifier que la route reste accessible sans authentification et conserve les filtres et la pagination déjà disponibles.
- **Tests à écrire** :
  - `test_filtre_prix_ac_us01_06_borne_negative_refusee` : une borne négative donne une erreur 422 explicite.
  - `test_filtre_prix_ac_us01_07_borne_non_numerique_refusee` : une valeur non numérique donne une erreur 422 explicite.
  - `test_filtre_prix_ac_us01_08_minimum_superieur_maximum_refuse` : un minimum supérieur au maximum donne une erreur 422 explicite.
  - `test_filtre_prix_ac_us01_09_api_filtre_public_sans_connexion` : un visiteur anonyme reçoit les objets correspondant aux critères.
- **Critères couverts** : AC-01.6 à AC-01.9.
- **Vérification** : `docker compose run --rm backend pytest tests/test_filtre_prix.py`

### Étape 3 — Ajouter le formulaire et les états de résultat à la page

- **Objectif** : permettre de filtrer depuis la liste, avec une URL partageable et des retours compréhensibles.
- **Fichiers touchés** :
  - [frontend/app/api_client.py](../../../frontend/app/api_client.py)
  - [frontend/app/routers/items.py](../../../frontend/app/routers/items.py)
  - [frontend/app/templates/items/list.html](../../../frontend/app/templates/items/list.html)
  - `frontend/tests/test_filtre_prix.py` (nouveau, tests avec `unittest`)
- **Changements** :
  - Étendre l’appel du client API pour transmettre les bornes facultatives.
  - Ajouter à la liste un formulaire GET avec les champs minimum et maximum ; normaliser les champs vides en critères absents pour l’appel API.
  - Garder les valeurs saisies lors de l’affichage des résultats et lors d’une erreur de validation.
  - Afficher un message propre aux résultats filtrés vides, distinct du message d’un catalogue vide.
  - Pour les erreurs 422 de l’API, réafficher le formulaire avec les saisies et un message explicite ; laisser remonter les autres erreurs conformément aux conventions existantes.
- **Tests à écrire** :
  - Aucun test automatisé frontend : le projet n'a pas d'infrastructure de tests
    pour le frontend. La vérification se fait par la recette manuelle (points 1 à 6).
- **Critères couverts** : AC-01.5 à AC-01.9.
- **Vérification** : recette manuelle dans le navigateur, sur http://localhost:8080/items

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---:|
| AC-01.1 | `test_filtre_prix_ac_us01_01_bornes_inclusives`, `test_filtre_prix_ac_us01_01_filtre_avant_pagination` | 1 |
| AC-01.2 | `test_filtre_prix_ac_us01_02_minimum_seul` | 1 |
| AC-01.3 | `test_filtre_prix_ac_us01_03_maximum_seul` | 1 |
| AC-01.4 | `test_filtre_prix_ac_us01_04_sans_borne` | 1 |
| AC-01.5 | Recette manuelle, point 6 | 3 |
| AC-01.6 | `test_filtre_prix_ac_us01_06_borne_negative_refusee` | 2 |
| AC-01.7 | `test_filtre_prix_ac_us01_07_borne_non_numerique_refusee` | 2,  |
| AC-01.8 | `test_filtre_prix_ac_us01_08_minimum_superieur_maximum_refuse`| 2 |
| AC-01.9 | `test_filtre_prix_ac_us01_09_api_filtre_public_sans_connexion`, `test_filtre_prix_ac_us01_09_page_filtre_sans_connexion` | 2, 3 |

## 5. Migration et retour arrière

- Aucune migration : aucune donnée ni structure de base n’est modifiée.
- Le retour arrière consiste à retirer les changements des étapes. Les annonces et leurs tarifs restent inchangés.

## 6. Recette manuelle

1. Ouvrir la liste dans une fenêtre non connectée et vérifier la présence du formulaire.
2. Avec des annonces à 5 €, 10 € et 20 €, filtrer de 10 € à 20 € et vérifier que seules celles à 10 € et 20 € apparaissent.
3. Vérifier séparément le minimum seul, le maximum seul et l’absence de critères.
4. Recharger la page, revenir en arrière puis ouvrir l’URL dans une autre fenêtre : vérifier que les critères sont conservés.
5. Soumettre une borne négative, une valeur non numérique et un minimum supérieur au maximum ; vérifier le message et la conservation des saisies.
6. Rechercher une combinaison sans résultat, puis comparer avec un catalogue vide : les messages doivent être distincts.
7. Pour évaluer l’hypothèse de la fiche, chronométrer avec des utilisateurs de test la recherche d’un objet sous un budget, avec filtre et par lecture de la liste, puis comparer les temps médians à la cible de réduction de 50 %.