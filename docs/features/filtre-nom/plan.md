# Plan d'implémentation — filtre par nom

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- **User story couverte** : US-01.
- **Hors plan** : filtres sur le prix ou sur d'autres champs, tri des résultats, recherche dans la description, tolérance aux fautes, indexation dédiée et suivi analytique.

## 2. Décisions retenues

- Le critère facultatif est `q`, dans l'URL de la page et dans le paramètre de l'API. Il est conservé au rechargement et peut être partagé.
- La recherche porte sur `Item.titre`, est insensible à la casse et accepte une sous-chaîne. Les espaces en début et en fin sont supprimés.
- Un champ vide signifie l'absence de filtre : il ne doit pas ajouter `q` à l'appel API.
- La recherche est appliquée avant la pagination. Elle peut coexister avec les paramètres `skip`, `limit` et `disponible` déjà présents.
- Le dépôt reste responsable de construire la comparaison paramétrée par SQLAlchemy. Le service transmet simplement le critère.
- La page reste publique. Elle conserve le texte recherché et distingue une recherche sans résultat d'un catalogue réellement vide.
- Aucun changement de schéma, aucune migration et aucune modification du filtre prix ne sont nécessaires.

## 3. Étapes

### Étape 1 — Vérifier et compléter le filtrage de nom dans le dépôt

- **Objectif** : garantir que la recherche sur le titre est insensible à la casse, appliquée avant la pagination et préserve les appels sans critère.
- **Fichiers touchés** :
  - `backend/app/repositories/item.py`
  - `backend/app/services/item.py`
  - `backend/tests/test_filtre_nom.py`
- **Changements** :
  - Conserver `q` comme paramètre facultatif du dépôt et du service.
  - Construire le filtre avec `Item.titre.ilike(f"%{q}%")` lorsque `q` n'est pas vide.
  - Appliquer le filtre avant `offset/limit`, sans modifier le tri existant.
  - Conserver le comportement actuel lorsque `q` vaut `None` ou une chaîne vide normalisée.
- **Tests à écrire** :
  - `test_filtre_nom_ac_01_1_sous_chaine_insensible_a_la_casse`
  - `test_filtre_nom_ac_01_2_sans_critere`
  - `test_filtre_nom_ac_01_2_chaine_vide_ne_filtre_pas`
  - `test_filtre_nom_ac_01_4_aucune_correspondance_service`
  - `test_filtre_nom_ac_01_7_filtre_avant_pagination`
  - `test_filtre_nom_ac_01_7_premiere_page_appliquee_apres_filtre`
- **Critères couverts** : AC-01.1, AC-01.2, AC-01.7.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_filtre_nom.py
  ```

### Étape 2 — Exposer la recherche publique par nom

- **Objectif** : rendre `q` accessible sur `GET /items` et prouver que la recherche reste accessible aux visiteurs anonymes.
- **Fichiers touchés** :
  - `backend/app/routers/items.py`
  - `backend/tests/test_filtre_nom.py`
- **Changements** :
  - Conserver le paramètre `q: str | None` sur la route publique.
  - Transmettre `q` au service et préserver `skip`, `limit`, `disponible` et les autres paramètres existants.
  - Ne pas ajouter d'authentification ni de validation excessive : une chaîne vide ou absente représente l'absence de filtre.
- **Tests à écrire** :
  - `test_filtre_nom_ac_01_3_espaces_en_debut_fin_ignores`
  - `test_filtre_nom_ac_01_4_aucun_resultat_retourne_liste_vide`
  - `test_filtre_nom_ac_01_5_api_recherche_publique_sans_connexion`
  - `test_filtre_nom_ac_01_5_recherche_combinee_avec_disponibilite`
- **Critères couverts** : AC-01.3, AC-01.5.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_filtre_nom.py
  ```

### Étape 3 — Ajouter le champ de recherche à la page

- **Objectif** : permettre la recherche depuis la liste avec une URL partageable et des états de résultat compréhensibles.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
- **Changements** :
  - Étendre `list_items` pour ajouter `q` uniquement lorsqu'il est non vide.
  - Ajouter un formulaire GET contenant un champ `q`.
  - Normaliser les espaces du champ avant l'appel API et conserver la saisie dans l'adresse et dans le template.
  - Afficher « Aucun objet ne correspond à cette recherche » pour une recherche active sans résultat.
  - Conserver « Aucun objet pour le moment » lorsque le catalogue est vide sans recherche.
- **Tests à écrire** : aucun test automatisé frontend n'existe dans le projet ; vérifier les parcours avec la recette manuelle.
- **Critères couverts** : AC-01.4, AC-01.6.
- **Vérification** : recette manuelle sur `http://localhost:8080/items`.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---:|
| AC-01.1 | `test_filtre_nom_ac_01_1_sous_chaine_insensible_a_la_casse` | 1 |
| AC-01.2 | `test_filtre_nom_ac_01_2_sans_critere`, `test_filtre_nom_ac_01_2_chaine_vide_ne_filtre_pas` | 1 |
| AC-01.3 | `test_filtre_nom_ac_01_3_espaces_en_debut_fin_ignores` | 2 |
| AC-01.4 | `test_filtre_nom_ac_01_4_aucun_resultat_retourne_liste_vide`, `test_filtre_nom_ac_01_4_aucune_correspondance_service`, recette manuelle point 4 | 2, 3 |
| AC-01.5 | `test_filtre_nom_ac_01_5_api_recherche_publique_sans_connexion`, `test_filtre_nom_ac_01_5_recherche_combinee_avec_disponibilite` | 2 |
| AC-01.6 | Recette manuelle, point 5 | 3 |
| AC-01.7 | `test_filtre_nom_ac_01_7_filtre_avant_pagination`, `test_filtre_nom_ac_01_7_premiere_page_appliquee_apres_filtre` | 1 |

## 5. Migration et retour arrière

- Aucune migration : aucune donnée ni structure de base n'est modifiée.
- Pour annuler la feature, retirer le formulaire frontend, le paramètre `q` du client et les tests dédiés.
- La fonctionnalité backend peut rester disponible sans impact sur les listes appelées sans recherche.

## 6. Recette manuelle

1. Ouvrir `http://localhost:8080/items` dans une fenêtre non connectée et vérifier la présence du champ de recherche.
2. Avec des objets nommés « Vélo de ville » et « Perceuse », rechercher « vélo » et vérifier que seule l'annonce correspondante apparaît.
3. Vérifier qu'une recherche en majuscules/minuscules différentes trouve le même objet.
4. Rechercher une valeur sans résultat et vérifier « Aucun objet ne correspond à cette recherche », distinct de « Aucun objet pour le moment ».
5. Recharger la page, utiliser le retour du navigateur et ouvrir l'URL dans une autre fenêtre : le texte recherché doit être conservé dans le champ et dans l'adresse.
6. Soumettre un champ vide ou composé uniquement d'espaces : tous les objets doivent être affichés normalement.
