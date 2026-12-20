# Plan d’implémentation — Illustration d’un item

**Fiche** : [fiche.md](fiche.md)  
**Statut** : livré

## 1. Rappel du périmètre

- **User stories couvertes par ce plan** : US-01 (téléverser à la création), US-02 (ajouter, remplacer ou retirer l’image après création) et US-03 (afficher l’image publiquement).
- **Hors plan** : galerie et images multiples, URLs d’images externes, recadrage ou retouche, modération et analyse automatique de l’impact.

## 2. Décisions retenues

- Une seule image facultative par item. Seul le créateur peut l’ajouter, la remplacer ou la retirer.
- Accepter JPEG, PNG et WebP, avec une limite de **5 Mio** par fichier. Vérifier le format réel et l’intégrité du fichier côté serveur avec Pillow; ne pas faire confiance au nom ou au type MIME du navigateur.
- Ajouter `image_key` nullable (`String(255)`) à `items`. La base conserve une clé générée par l’application, jamais les octets du fichier ni son nom original.
- Pour le MVP local, conserver les fichiers dans un volume Docker nommé et persistant, monté uniquement dans le backend. Le stockage objet est hors MVP; à réévaluer pour une mise en production multi-instance.
- Servir les images publiquement depuis le backend sous `/media/{image_key}`. L’API fournit à `ItemRead` une `image_url` publique configurée, car l’URL interne `http://backend:8000` du réseau Compose n’est pas accessible directement depuis le navigateur.
- Le `POST /items` accepte `multipart/form-data` pour les champs existants et l’image facultative. Le seul client applicatif identifié est le frontend GearShare; son client API et les tests existants seront adaptés. Le `PATCH /items/{item_id}` des autres champs reste JSON.
- Ajouter `PUT /items/{item_id}/image` pour ajouter/remplacer et `DELETE /items/{item_id}/image` pour retirer l’image. Le contrôle de propriété reste dans `ItemService`; les contrôles du frontend ne remplacent jamais l’autorisation serveur.
- Réutiliser `GET /auth/me` pour n’afficher les contrôles de gestion qu’au créateur de l’item.
- Si aucun fichier n’est associé ou si un fichier référencé est indisponible, afficher un visuel de remplacement; l’annonce reste consultable.
- En cas de remplacement, retrait ou suppression de l’item, ne supprimer un fichier existant qu’après validation de la transaction en base. En cas d’échec de validation du nouveau fichier, conserver l’image actuelle.
- Les fichiers rejetés produisent un message explicite : type/contenu invalide `422`, taille supérieure à la limite `413`; les erreurs d’accès suivent les conventions existantes (`401`, `403`, `404`). Une indisponibilité du stockage est renvoyée explicitement en `503`.
- Aucun framework de test frontend n’étant présent, les règles serveur sont couvertes par pytest et les parcours HTML par recette manuelle.

## 3. Étapes

### Étape 1 — Ajouter la référence d’image nullable et sa migration

- **Objectif** : préparer le modèle de données sans modifier le comportement des items existants.
- **Fichiers touchés** :
  - `backend/app/models/item.py`
  - `backend/alembic/versions/<revision>_ajout_image_item.py`
- **Changements** :
  - Ajouter `image_key: str | None` au modèle `Item`, nullable, avec une colonne `String(255)`.
  - Garder `image_key` interne au modèle; le schéma de lecture exposera l’URL publique, pas le chemin de stockage.
  - Créer une nouvelle migration réversible. Ne pas modifier les migrations déjà appliquées; aucune donnée existante n’est à convertir.
  - Relire la migration générée pour confirmer qu’elle ajoute seulement la colonne nullable et que `downgrade()` la supprime.
- **Tests à écrire** :
  - Aucun test fonctionnel à cette étape; vérifier l’application et le retour arrière de la migration sur une base de test.
- **Critères d’acceptation couverts** : aucun; cette étape prépare la persistance.
- **Vérification** : effectuer l’aller-retour uniquement sur une base jetable, jamais sur une base contenant des données à conserver.

  ```bash
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm backend alembic upgrade head
  ```

### Étape 2 — Ajouter le stockage local persistant et la validation des images

- **Objectif** : stocker des fichiers d’image valides sans exposer de chemins arbitraires ni perdre les fichiers au redémarrage des conteneurs.
- **Fichiers touchés** :
  - `backend/app/services/image_storage.py` — nouveau service de stockage.
  - `backend/app/core/config.py`
  - `backend/requirements.txt`
  - `backend/tests/test_image_storage.py` — nouveaux tests.
  - `backend/app/static/item-placeholder.svg` — nouveau visuel de remplacement.
  - `docker-compose.yml`
  - `.env.example`
- **Changements** :
  - Ajouter une configuration pour le répertoire de stockage (`ITEM_IMAGES_DIR`) et l’origine publique des médias (`PUBLIC_MEDIA_BASE_URL`); ajouter les valeurs non secrètes appropriées à `.env.example`.
  - Ajouter Pillow aux dépendances backend pour vérifier que les octets correspondent à une image JPEG, PNG ou WebP décodable. Rejeter les fichiers corrompus, les autres formats et tout fichier dépassant 5 Mio.
  - Générer une clé imprévisible (UUID avec extension déterminée par le format validé); ignorer le nom fourni par le navigateur et empêcher la traversée de répertoires.
  - Écrire d’abord dans un fichier temporaire, puis publier le fichier sous sa clé finale. Le service fournit aussi les opérations de lecture et de suppression.
  - Ajouter le volume Docker nommé `item-images`, monté dans le service backend au chemin configuré.
  - Ajouter le visuel de remplacement. L’exposition HTTP des images et le contrôle de leur association à un item sont réalisés à l’étape 3.
- **Tests à écrire** :
  - `test_stockage_accepte_jpeg_png_webp_valides` : chaque format autorisé est enregistré sous une clé générée.
  - `test_stockage_refuse_format_invalide_ou_fichier_corrompu` : le contenu invalide ne crée aucun fichier.
  - `test_stockage_refuse_fichier_de_plus_de_5_mio` : le fichier dépasse la limite et le stockage reste inchangé.
  - `test_cle_stockage_ne_contient_pas_le_nom_fourni` : un nom de fichier fourni ne peut pas choisir le chemin de stockage.
  - `test_stockage_lit_et_supprime_un_fichier` : une clé générée permet de relire puis supprimer le fichier dans le répertoire temporaire.
  - Les tests injectent un répertoire temporaire; ils ne touchent pas au volume de développement.
- **Critères d’acceptation couverts** : prérequis pour AC-01.1, AC-01.4, AC-02.1, AC-02.5, AC-02.6 et AC-03.2.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_image_storage.py
  ```

### Étape 3 — Implémenter les opérations API et les règles de propriété

- **Objectif** : créer, remplacer et retirer une image de façon autorisée, validée et cohérente avec l’item.
- **Fichiers touchés** :
  - `backend/app/schemas/item.py`
  - `backend/app/services/item.py`
  - `backend/app/repositories/item.py`
  - `backend/app/routers/items.py`
  - `backend/app/routers/media.py` — nouveau routeur public pour servir les images.
  - `backend/app/api/deps.py`
  - `backend/app/core/exceptions.py`
  - `backend/app/main.py`
  - `backend/tests/test_items.py`
- **Changements** :
  - Faire accepter au `POST /items` les champs de l’item en formulaire multipart et un fichier facultatif. Valider les champs avec les schémas existants; en cas de fichier invalide, ne créer ni item ni fichier.
  - Ajouter `PUT /items/{item_id}/image` et `DELETE /items/{item_id}/image`. Les deux requièrent un utilisateur connecté et vérifient dans le service que celui-ci est le créateur de l’item.
  - Rendre le retrait idempotent : retirer une image déjà absente ne modifie rien et réussit.
  - Ajouter `GET /media/{image_key}` public; avant de servir un fichier, vérifier que sa clé est encore associée à un item. Une clé inconnue, retirée ou un fichier absent renvoie le visuel de remplacement.
  - Retourner une erreur `404` pour un item absent, `403` pour un autre propriétaire, `422` pour un contenu invalide et `413` pour un fichier trop volumineux. Sans jeton, l’authentification existante renvoie `401`.
  - Traduire explicitement les erreurs d’accès au stockage en erreur serveur; ne pas répondre comme si l’upload avait réussi.
  - Ajouter `image_url` au schéma `ItemRead`, calculée à partir de `image_key` et de `PUBLIC_MEDIA_BASE_URL`, ainsi qu’un indicateur `has_image` pour afficher les actions de gestion; ne pas exposer le chemin local ni le nom d’origine.
  - Lors d’un remplacement, rendre le nouveau fichier disponible et mettre à jour la référence avant de supprimer l’ancien fichier après commit. Lors d’un retrait ou de la suppression d’un item, retirer la référence puis supprimer le fichier après commit. En cas de rollback, conserver l’image précédente et nettoyer le nouveau fichier temporaire ou final selon l’étape atteinte.
  - Garder le endpoint `PATCH /items/{item_id}` pour les champs textuels et le contrôle de propriété existants.
- **Tests à écrire** :
  - `test_ac_01_1_cree_item_avec_image_valide`
  - `test_ac_01_2_cree_item_sans_image`
  - `test_ac_01_3_anonyme_ne_peut_pas_creer_item_avec_image`
  - `test_ac_01_4_fichier_invalide_ou_trop_lourd_refuse_creation`
  - `test_ac_02_1_proprietaire_ajoute_ou_remplace_image`
  - `test_ac_02_2_autre_utilisateur_ne_peut_pas_modifier_image` — paramétré sur ajout, remplacement et retrait.
  - `test_ac_02_3_anonyme_ne_peut_pas_modifier_image` — paramétré sur remplacement et retrait.
  - `test_ac_02_4_item_absent_ne_peut_pas_recevoir_image` — paramétré sur remplacement et retrait.
  - `test_ac_02_5_fichier_invalide_conserve_image_existante`
  - `test_ac_02_6_proprietaire_retire_image` — vérifier aussi le retrait idempotent.
  - `test_suppression_item_supprime_fichier_associe`
  - `test_ac_03_1_visiteur_consulte_image_publique` : paramétré sur liste, détail et accès public au fichier.
  - `test_ac_03_2_image_absente_ou_introuvable_affiche_placeholder`
- **Critères d’acceptation couverts** : AC-01.1 à AC-01.4, AC-02.1 à AC-02.6 et AC-03.1 à AC-03.2.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_items.py tests/test_image_storage.py
  ```

### Étape 4 — Intégrer le téléversement et l’affichage dans le frontend

- **Objectif** : permettre au propriétaire de gérer son image et à tout visiteur de la voir dans les annonces.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/main.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/form.html`
  - `frontend/app/templates/items/list.html`
  - `frontend/app/templates/items/detail.html`
  - `frontend/app/static/style.css`
- **Changements** :
  - Ajouter au client API la création multipart, le remplacement et le retrait d’image; transmettre le jeton pour les opérations protégées.
  - Ajouter un sélecteur de fichier facultatif au formulaire de création (`enctype="multipart/form-data"`), avec les formats autorisés indiqués à l’utilisateur.
  - Sur la page de détail, appeler `/auth/me` pour comparer l’identifiant du compte connecté à `item.owner_id`; seuls les propriétaires voient les formulaires de remplacement et de retrait. Le backend reste l’autorité pour les permissions.
  - Afficher l’image et un texte alternatif basé sur le titre dans la liste et le détail. Afficher le visuel de remplacement si aucune image n’est associée ou si le fichier est indisponible.
  - Afficher une erreur claire pour un fichier invalide/trop volumineux, une indisponibilité du stockage et les refus d’accès; ne pas présenter une opération échouée comme réussie.
  - Ajouter des styles de taille cohérente et le chargement différé des images de la liste.
- **Tests à écrire** : aucun framework de tests frontend n’existe; valider les parcours ci-dessous manuellement.
- **Critères d’acceptation couverts** : parcours navigateur de AC-01.1 à AC-03.2; les règles de données et de sécurité sont couvertes par l’étape 3.
- **Vérification** :

  ```bash
  docker compose up --build -d
  docker compose run --rm backend pytest
  ```

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---:|
| AC-01.1 | `test_ac_01_1_cree_item_avec_image_valide`; recette navigateur | 3–4 |
| AC-01.2 | `test_ac_01_2_cree_item_sans_image`; recette navigateur | 3–4 |
| AC-01.3 | `test_ac_01_3_anonyme_ne_peut_pas_creer_item_avec_image`; recette navigateur | 3–4 |
| AC-01.4 | `test_ac_01_4_fichier_invalide_ou_trop_lourd_refuse_creation`; recette navigateur | 2–4 |
| AC-02.1 | `test_ac_02_1_proprietaire_ajoute_ou_remplace_image`; recette navigateur | 3–4 |
| AC-02.2 | `test_ac_02_2_autre_utilisateur_ne_peut_pas_modifier_image`; recette navigateur | 3–4 |
| AC-02.3 | `test_ac_02_3_anonyme_ne_peut_pas_modifier_image`; recette navigateur | 3–4 |
| AC-02.4 | `test_ac_02_4_item_absent_ne_peut_pas_recevoir_image` | 3 |
| AC-02.5 | `test_ac_02_5_fichier_invalide_conserve_image_existante` | 2–3 |
| AC-02.6 | `test_ac_02_6_proprietaire_retire_image`; recette navigateur | 3–4 |
| AC-03.1 | `test_ac_03_1_visiteur_consulte_image_publique`; recette navigateur | 3–4 |
| AC-03.2 | `test_ac_03_2_image_absente_ou_introuvable_affiche_placeholder`; recette navigateur | 2–4 |

## 5. Migration et retour arrière

- La migration ajoute une colonne nullable `image_key`; `downgrade()` la supprime. Les items déjà présents restent valides et sans image.
- Un downgrade après utilisation supprime les références en base, mais ne doit pas effacer automatiquement le volume Docker. Sauvegarder le volume avant le retour arrière; les fichiers qui ne sont plus référencés peuvent ensuite être nettoyés explicitement.
- Pour annuler la fonctionnalité, retirer d’abord les contrôles et l’affichage du frontend, puis les routes et le service de médias, et enfin appliquer le downgrade. Ne supprimer le volume qu’après avoir décidé de supprimer définitivement toutes les images.

## 6. Recette manuelle

1. Démarrer l’application avec `docker compose up --build -d` et se connecter avec un compte propriétaire.
2. Créer un item avec un JPEG, puis vérifier que l’annonce apparaît dans la liste et que l’image est visible sur la page de détail.
3. Créer un second item sans fichier; vérifier que l’item est créé et que le visuel de remplacement apparaît.
4. Essayer un fichier corrompu, un format non pris en charge puis un fichier de plus de 5 Mio; vérifier que chaque envoi est refusé avec un message et que l’item ou l’image précédente reste inchangé.
5. Depuis la page de détail, remplacer l’image, puis retirer l’image; vérifier le visuel de remplacement après le retrait.
6. Se connecter avec un autre compte et tenter les actions de remplacement et de retrait; vérifier le refus et que l’image du propriétaire ne change pas. Répéter sans connexion.
7. Consulter les annonces sans connexion et vérifier que les images restent publiques.
8. Redémarrer le backend avec `docker compose restart backend`; vérifier que les images téléversées restent accessibles.
