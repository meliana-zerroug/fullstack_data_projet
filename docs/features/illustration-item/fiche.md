# Fiche feature — Illustration d’un item

**Statut** : validée  
**Auteurs** : damien-ledey  
**Date** : 2026-12-18

## 1. Le problème

Un emprunteur qui parcourt les annonces ne peut pas toujours reconnaître ou évaluer visuellement un objet à partir de son titre et de sa description. Un propriétaire a également peu de moyens de rendre son annonce reconnaissable parmi les autres.

Le besoin est signalé par la difficulté à se représenter les objets depuis la liste d’annonces et par le souhait des propriétaires de mieux présenter leur item.

## 2. L'hypothèse et la métrique

> *Si les propriétaires peuvent téléverser une image pour leurs items et que celle-ci est visible publiquement, alors les emprunteurs se représentent mieux les objets et consultent plus souvent les annonces illustrées.*

- **Métrique** : comparer, sur une période de 30 jours, le taux de passage de la liste à la page de détail et le taux de début de réservation entre les annonces avec image et celles sans image; suivre également la proportion des annonces publiées qui ont une image.

## 3. Les utilisateurs concernés

- **Emprunteur / visiteur** : reconnaître l’objet et décider s’il correspond à son besoin avant de consulter l’annonce ou de réserver.
- **Propriétaire de l’item** : ajouter une image à son annonce, y compris après sa création, et la remplacer; seul le créateur de l’item peut la modifier.

## 4. User stories et critères d’acceptation

### US-01 — Illustrer son item

En tant que propriétaire, je veux ajouter une image à mon item lors de sa création afin de mieux le présenter aux emprunteurs.

```text
AC-01.1  Given un utilisateur connecté qui crée un item
         When  il téléverse une image valide
         Then  l’item est créé avec cette image associée.

AC-01.2  Given un utilisateur connecté qui crée un item
         When  il ne fournit pas d’image
         Then  l’item est créé sans image.

AC-01.3  Given un utilisateur non connecté
         When  il tente de créer un item avec une image
         Then  l’item et l’image ne sont pas créés et l’utilisateur est invité à se connecter.

AC-01.4  Given un utilisateur connecté qui téléverse un fichier corrompu, non pris en charge ou dépassant la limite autorisée
         When  il soumet la création de l’item
         Then  l’item n’est pas créé, le fichier est refusé et un message explicatif est affiché.
```

### US-02 — Modifier l’image de son item

En tant que propriétaire, je veux ajouter, remplacer ou retirer l’image de mon item après sa création afin de garder mon annonce à jour.

```text
AC-02.1  Given le créateur d’un item existant
         When  il téléverse une image valide pour l’item ou remplace son image existante
         Then  cette image devient l’unique image associée à l’item.

AC-02.2  Given un utilisateur connecté qui n’a pas créé l’item
         When  il tente d’ajouter, remplacer ou retirer l’image
         Then  l’image de l’item reste inchangée et l’accès lui est refusé.

AC-02.3  Given un utilisateur non connecté
         When  il tente de remplacer ou retirer l’image d’un item
         Then  l’image reste inchangée et l’utilisateur est invité à se connecter.

AC-02.4  Given un item qui n’existe pas
         When  un utilisateur tente de remplacer ou retirer son image
         Then  aucune image n’est enregistrée pour cet item et un message indique que l’item est introuvable.

AC-02.5  Given le créateur d’un item existant
         When  il téléverse un fichier invalide, non pris en charge ou dépassant la limite autorisée
         Then  l’image actuelle est conservée et un message explicatif est affiché.

AC-02.6  Given le créateur d’un item qui possède une image
         When  il choisit de retirer cette image
         Then  l’image n’est plus associée à l’item et n’est plus accessible publiquement.
```

### US-03 — Voir l’image d’un item

En tant que visiteur ou emprunteur, je veux voir l’image publique d’un item dans les annonces afin de mieux identifier l’objet.

```text
AC-03.1  Given un item qui possède une image disponible
         When  un visiteur consulte sa liste ou sa page de détail
         Then  l’image correspondante est affichée.

AC-03.2  Given un item sans image, ou dont l’image ne peut pas être affichée
         When  un visiteur consulte sa liste ou sa page de détail
         Then  un visuel de remplacement est affiché et le reste de l’annonce demeure consultable.
```

## 5. Hors périmètre

- Plusieurs images, galerie, ordre des images ou image principale.
- Saisie d’une URL externe à la place du téléversement d’un fichier.
- Retouche, recadrage ou compression avancée de l’image dans l’interface.
- Modération des images, signalement par les utilisateurs ou reconnaissance automatique du contenu.
- Images privées ou visibilité réservée aux utilisateurs connectés.
- Mesure d’impact automatique dans l’application; les métriques sont à analyser à partir des données de fréquentation disponibles.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Ajouter à `items` une référence facultative (`image_key`) vers un fichier stocké hors de la base. La migration doit permettre aux items existants de rester sans image; aucun contenu binaire n’est conservé dans PostgreSQL. |
| Modèle métier (règles, où elles sont vérifiées) | Une image au maximum par item; l’image est facultative. Seul le créateur peut ajouter, remplacer ou retirer l’image. Une image invalide ne doit pas écraser l’ancienne. La suppression d’un item doit aussi supprimer son fichier associé. |
| API (routes, codes de statut) | Ajouter la réception d’un fichier téléversé et le remplacement de l’image. Le backend utilise actuellement des échanges JSON; le téléversement nécessite une requête multipart/form-data ou un endpoint dédié. |
| Autorisation (qui a le droit de quoi) | La création d’un item nécessite déjà une authentification. Seul son propriétaire peut ajouter, remplacer ou retirer son image. La lecture de l’image et de l’annonce est publique. |
| Frontend (écrans, formulaires) | Ajouter un sélecteur d’image au formulaire de création, offrir l’ajout, le remplacement et le retrait au propriétaire, puis afficher l’image dans les vues liste et détail. L’interface actuelle n’a pas de formulaire d’édition d’item. |
| Prérequis absents de l'existant | Aucun service de stockage ou de téléversement d’images n’est présent. Le frontend ne comporte pas de parcours d’édition d’item ni de tests automatisés dédiés à l’interface. Il faut définir un stockage persistant et la manière de servir les images au navigateur. |

### 6.2. Risques

- **Sécurité** : limiter la taille et les formats, vérifier le contenu réel du fichier plutôt que de faire confiance au nom ou au type MIME, générer une clé de stockage non contrôlée par l’utilisateur et appliquer l’autorisation du propriétaire.
- **Données existantes** : la référence au fichier doit être nullable; les items actuels restent affichables sans image. Le stockage doit survivre au redémarrage ou au remplacement du conteneur.
- **Performance** : les images trop volumineuses peuvent ralentir l’affichage de la liste. Prévoir des limites adaptées et un visuel de remplacement; l’optimisation et les miniatures peuvent être différées.
- **Disponibilité** : le fichier dépend du service et du stockage configurés. L’annonce doit rester utilisable si le fichier est absent ou temporairement inaccessible.

### 6.3. Taille estimée

**L** : le téléversement nécessite un stockage persistant, la validation des fichiers, l’exposition des images au navigateur, la gestion des erreurs et le remplacement sécurisé.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Où conserver le fichier ? | Stockage objet persistant; adapté à une mise en production, nécessite un service et sa configuration. | Volume Docker persistant; plus simple pour le développement local, moins adapté à une exploitation multi-instance. | Volume Docker persistant pour le MVP; un stockage objet pourra être envisagé pour une mise en production. |
| Peut-on retirer une image sans la remplacer ? | Non, le MVP permet seulement d’ajouter ou de remplacer. | Oui, le propriétaire peut aussi retirer l’image. | Oui, inclus au MVP et réservé au créateur de l’item. |
| Quels fichiers accepter ? | JPEG et PNG uniquement. | JPEG, PNG et WebP, jusqu’à 5 Mio. | JPEG, PNG et WebP; maximum 5 Mio par image. |

## 8. MVP et itérations suivantes

- **MVP** :
  - US-01 : le propriétaire peut créer un item avec un fichier image téléversé de façon facultative.
  - US-02 : seul le créateur peut téléverser ou remplacer l’image après la création.
  - Le créateur peut aussi retirer l’image sans supprimer l’item.
  - US-03 : l’image est visible publiquement dans la liste et le détail; une absence ou une erreur d’image n’empêche pas de consulter l’annonce.
  - Une seule image est associée à chaque item.
- **V2** :
  - Prévisualisation et amélioration du traitement des images volumineuses.
- **Plus tard / backlog** :
  - Galerie de plusieurs images, réorganisation et sélection d’une image principale.
  - Modération, signalement et analyses de performance des images.

## 9. Questions ouvertes

- Aucun pour le périmètre du MVP confirmé.
