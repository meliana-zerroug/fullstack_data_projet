# Fiche feature — avis

**Statut** : validée 
**Auteurs** : Meliana Zerroug 
**Date** : 2026-12-15

## 1. Le problème

Lorsqu'un emprunteur consulte une annonce, il ne dispose d'aucune information sur les expériences précédentes avec le prêteur ou sur le déroulement des prêts. Il doit donc faire confiance à une personne qu'il ne connaît pas. Les prêteurs ayant déjà prêté sans problème ne peuvent pas non plus rendre cette expérience visible. Une enquête indique que six utilisateurs sur dix hésitent à emprunter dans ces conditions. À la fin d'un prêt, l'application ne recueille actuellement aucun retour.

## 2. L'hypothèse et la métrique

> Si les emprunteurs peuvent partager leur expérience après un prêt terminé et consulter sur l'annonce la note moyenne et le nombre d'avis reçus par le prêteur, alors ils hésiteront moins à emprunter auprès d'une personne inconnue.

- **Métrique** : évolution de la part d'utilisateurs qui déclarent hésiter à emprunter auprès d'un inconnu, mesurée avec la même question d'enquête avant et après le lancement. Le niveau de référence communiqué est de 6 sur 10 (60 %).

## 3. Les utilisateurs concernés

- **Emprunteur ayant terminé une réservation** : partager une note globale et, facultativement, un commentaire sur son expérience.
- **Personne qui consulte une annonce** : se faire une idée de l'expérience passée avec le prêteur avant d'emprunter. La note moyenne et le nombre d'avis sont calculés à l'échelle du prêteur, tous ses objets confondus.
- **Prêteur** : bénéficier de la réputation établie par les avis de ses emprunteurs.

## 4. User stories et critères d'acceptation

### US-01 — Clôturer un prêt

En tant que prêteur, je veux clôturer une réservation active afin de marquer le prêt comme terminé et permettre à l'emprunteur de laisser un avis.

```text
AC-01.1  Given je suis connecté, je suis le propriétaire de l'objet et la
         réservation est active
         When je clôture la réservation
         Then son statut devient « terminée »

AC-01.2  Given je ne suis pas connecté
         When je tente de clôturer une réservation
         Then la réservation n'est pas clôturée

AC-01.3  Given je suis connecté mais ne suis pas le propriétaire de l'objet
         When je tente de clôturer la réservation, y compris si j'en suis
         l'emprunteur
         Then la réservation n'est pas clôturée

AC-01.4  Given la réservation est annulée ou déjà terminée
         When son propriétaire tente de la clôturer
         Then son statut reste inchangé

AC-01.5  Given la réservation n'existe pas
         When un utilisateur tente de la clôturer
         Then aucune réservation n'est modifiée
```

### US-02 — Laisser un avis après un prêt

En tant qu'emprunteur, je veux évaluer un prêt terminé afin de partager mon expérience.

```text
AC-02.1  Given je suis connecté, je suis l'emprunteur d'une réservation terminée
         et aucun avis n'a encore été publié pour cette réservation
         When je soumets une note entière de 1 à 5 et un commentaire facultatif
         d'au plus 1000 caractères
         Then un avis est publié pour cette réservation et ma note ainsi que
         mon commentaire sont conservés

AC-02.2  Given je ne suis pas connecté
         When je tente de publier un avis
         Then aucun avis n'est publié

AC-02.3  Given je suis connecté mais ne suis pas l'emprunteur de la réservation
         When je tente de publier un avis, y compris si je suis le prêteur
         Then aucun avis n'est publié

AC-02.4  Given la réservation est active ou annulée
         When son emprunteur tente de publier un avis
         Then aucun avis n'est publié

AC-02.5  Given un avis existe déjà pour la réservation
         When son emprunteur tente d'en publier un autre
         Then le premier avis reste inchangé et aucun second avis n'est publié

AC-02.6  Given la note est absente, n'est pas un entier, ou est inférieure à 1
         ou supérieure à 5, ou le commentaire dépasse 1000 caractères
         When l'emprunteur tente de publier l'avis
         Then aucun avis n'est publié

AC-02.7  Given la réservation n'existe pas
         When un utilisateur tente de publier un avis pour celle-ci
         Then aucun avis n'est publié

AC-02.8  Given un avis a été publié
         When son auteur tente de le modifier ou de le supprimer
         Then l'avis publié reste inchangé
```

### US-03 — Consulter la réputation d'un prêteur

En tant que personne qui consulte une annonce, je veux voir la note moyenne et le nombre d'avis du prêteur afin d'évaluer mon expérience potentielle avant d'emprunter.

```text
AC-03.1  Given le prêteur a reçu des avis pour des prêts terminés sur un ou
         plusieurs de ses objets
         When une personne consulte une de ses annonces
         Then la note moyenne et le nombre total de ces avis sont visibles
         et reflètent les avis reçus sur tous ses objets

AC-03.2  Given le prêteur n'a reçu aucun avis
         When une personne consulte son annonce
         Then l'absence d'avis est indiquée et aucune note moyenne trompeuse
         n'est affichée
```

## 5. Hors périmètre

- Modifier ou supprimer un avis après sa publication.
- Permettre au prêteur d'évaluer l'emprunteur.
- Modérer, signaler ou masquer des avis, ou fournir des outils d'administration.
- Permettre au prêteur de répondre aux avis.
- Clôturer automatiquement un prêt à sa date de fin.
- Recueillir des notes par critère (état de l'objet, ponctualité, etc.) : seule une note globale de 1 à 5 est prévue.
- Envoyer des notifications pour prévenir le prêteur ou rappeler à l'emprunteur de laisser un avis.
- Trier ou filtrer les annonces selon leur note.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Ajouter une table d'avis liée à une réservation, avec note obligatoire, commentaire facultatif, contrainte de note entière entre 1 et 5 et unicité d'un avis par réservation. Prévoir une migration et les index utiles aux lectures de réputation. |
| Modèle métier (règles, où elles sont vérifiées) | Ajouter la clôture manuelle par le propriétaire de l'objet d'une réservation active. Ajouter les règles de publication : réservation existante et terminée, auteur égal à l'emprunteur authentifié, unicité et validation des champs. Empêcher toute modification ou suppression après publication. Calculer moyenne et nombre à partir des avis du prêteur, tous objets confondus. |
| API (routes, codes de statut) | Ajouter la clôture authentifiée d'une réservation, la publication authentifiée d'un avis et une lecture publique de la réputation pour les annonces. Traduire les refus en erreurs cohérentes avec les conventions du projet. |
| Autorisation (qui a le droit de quoi) | Seul le propriétaire de l'objet peut clôturer une réservation active ; l'identité vient du jeton. L'identité de l'auteur d'un avis vient également du jeton, jamais du corps de la requête. Seul l'emprunteur de la réservation peut publier ; la lecture du résumé de réputation est accessible aux visiteurs d'une annonce. |
| Frontend (écrans, formulaires) | Ajouter au parcours du prêteur la clôture manuelle d'une réservation active, un formulaire d'avis accessible à l'emprunteur après clôture et l'affichage de la note moyenne et du nombre d'avis sur l'annonce. |
| Prérequis absents de l'existant | Aucun prérequis fonctionnel distinct pour la clôture : le statut `terminee` est prévu dans le modèle de réservation, mais le service et le formulaire existants ne gèrent que l'annulation. La clôture manuelle par le propriétaire est à implémenter dans cette feature. L'annonce actuelle n'affiche pas encore de réputation. |

### 6.2. Risques

- **Sécurité** : vérifier côté serveur l'identité de l'emprunteur à partir du jeton et le statut de la réservation ; ne jamais faire confiance à un identifiant d'auteur fourni par le client. L'unicité doit également être garantie par la base pour éviter les doublons en cas de requêtes simultanées.
- **Données existantes** : les réservations déjà terminées n'auront pas d'avis historiques ; leur absence doit être présentée comme telle, sans note par défaut.
- **Performance** : l'agrégation porte sur tous les avis du prêteur ; prévoir des index et éviter une requête distincte répétée pour chaque annonce affichée.

### 6.3. Taille estimée

**M** — nouvelle persistance et migration, clôture manuelle, règles métier et API, agrégation de la réputation, intégration dans le parcours frontend et tests des refus.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Périmètre de la moyenne et du nombre affichés sur une annonce | Agréger les avis portant sur cet objet uniquement | Agréger les avis reçus par le prêteur sur tous ses objets | Option B, le prêteur. L'enquête parle de confiance envers une personne ; avec des avis par objet, un prêteur expérimenté repartirait à zéro à chaque nouvel objet. |
| Affichage des commentaires facultatifs | Montrer les notes et commentaires individuels sur l'annonce | Montrer uniquement la moyenne et le nombre d'avis |Option B, seulement la moyenne et le nombre. C'est le minimum pour tester l'hypothèse ; sans modération, afficher les commentaires publiquement est risqué. Les commentaires sont quand même enregistrés pour plus tard. |
| Longueur maximale du commentaire | 1000 caractères | Une autre limite à définir | Option A, 1000 caractères. C'est assez pour raconter un prêt, et ça évite les textes énormes.|
| Présentation de la moyenne | Afficher une précision décimale à définir | Afficher une autre précision ou un arrondi entier |Une décimale (par ex. 4,3 / 5). Un arrondi entier cacherait la différence entre 4,0 et 4,4.|

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02 et US-03, avec la clôture manuelle d'une réservation active par le propriétaire de l'objet, une seule note globale de 1 à 5, un commentaire facultatif plafonné à 1000 caractères et une réputation calculée à partir des avis du prêteur sur tous ses objets.
- **V2** : permettre au prêteur d'évaluer l'emprunteur.
- **Plus tard / backlog** : modération et signalement, réponse du prêteur, notifications, critères détaillés, clôture automatique et tri ou filtrage par note, si le besoin est confirmé.

## 9. Questions ouvertes

- Aucune : les questions ont été tranchées dans la section 7.
