# Fiche feature — filtre par prix

**Statut** : validée

## 1. Le problème

Les visiteurs ont du mal à repérer les objets dont le tarif journalier correspond à leur budget. Le besoin a été signalé pour la consultation de la liste des objets ; aucun volume de demandes ni mesure de référence n'est actuellement disponible.

## 2. L'hypothèse et la métrique

> Si les visiteurs peuvent limiter les objets affichés en fonction de leur budget journalier, alors ils trouveront plus facilement un objet qui leur convient et consulteront plus souvent son annonce.

- **Métrique** : temps médian nécessaire à des utilisateurs de test pour trouver un
  objet sous un budget donné, comparé à la lecture de toute la liste.
  Cible : au moins 50 % de temps en moins.

## 3. Les utilisateurs concernés

- **Visiteur non connecté** : parcourir les objets correspondant à son budget sans devoir créer un compte.
- **Utilisateur connecté** : parcourir les objets correspondant à son budget, comme tout visiteur de la liste.

## 4. User stories et critères d'acceptation

### US-01 — Trouver des objets dans son budget

En tant que visiteur de la liste des objets, je veux limiter les résultats par tarif journalier minimum et/ou maximum afin de repérer les annonces qui correspondent à mon budget.

```text
AC-01.1  Given la liste contient des objets à 5 €, 10 € et 20 € par jour
         When  je renseigne un minimum de 10 € et un maximum de 20 €
         Then  seuls les objets dont le tarif est supérieur ou égal à 10 €
               et inférieur ou égal à 20 € sont affichés

AC-01.2  Given la liste contient plusieurs objets de tarifs différents
         When  je renseigne uniquement un tarif minimum
         Then  seuls les objets dont le tarif est supérieur ou égal à ce
               minimum sont affichés

AC-01.3  Given la liste contient plusieurs objets de tarifs différents
         When  je renseigne uniquement un tarif maximum
         Then  seuls les objets dont le tarif est inférieur ou égal à ce
               maximum sont affichés

AC-01.4  Given aucun filtre de prix n'est renseigné
         When  je consulte la liste des objets
         Then  les résultats ne sont pas restreints par le prix

AC-01.5  Given aucun objet ne correspond aux critères renseignés
         When  les résultats sont affichés
         Then  un message indique qu'aucun objet ne correspond aux critères
               sans laisser croire que le catalogue entier est vide

AC-01.6  Given je renseigne une borne négative
         When  je soumets les critères
         Then  un message explicite signale la saisie invalide

AC-01.7  Given je renseigne une borne qui n'est pas un nombre
         When  je soumets les critères
         Then  un message explicite signale la saisie invalide

AC-01.8  Given je renseigne un minimum supérieur au maximum
         When  je soumets les critères
         Then  un message explicite signale la saisie invalide

AC-01.9  Given je ne suis pas connecté
         When  je consulte la liste et applique un filtre de prix valide
         Then  les objets correspondants sont affichés sans demande de connexion
```

## 5. Hors périmètre

- Trier les objets par prix.
- Ajouter des filtres autres que le prix.
- Modifier le tarif d'un objet ou effectuer une réservation.
- Exiger une connexion ou modifier le parcours d'authentification.
- Filtrer selon un budget total de réservation ou une durée.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucun changement de schéma ni migration attendu : le tarif journalier est déjà enregistré sur chaque objet. |
| Modèle métier (règles, où elles sont vérifiées) | Ajouter les bornes facultatives au filtrage de la liste et valider qu'elles sont non négatives et que le minimum ne dépasse pas le maximum. Comparer les tarifs avant pagination afin que les résultats affichés respectent les critères. |
| API (routes, codes de statut) | Étendre la lecture publique de la liste pour recevoir les deux bornes facultatives et valider les valeurs invalides de façon explicite. |
| Autorisation (qui a le droit de quoi) | Le filtrage reste public et disponible aux visiteurs non connectés comme aux utilisateurs connectés. |
| Frontend (écrans, formulaires) | Ajouter à la liste un formulaire de filtre avec minimum et maximum facultatifs, conserver les valeurs saisies à l'affichage et différencier une liste vide d'une recherche sans résultat. |
| Prérequis absents de l'existant | Le dépôt et le service filtrent actuellement par titre et disponibilité, mais pas par tarif. La page de liste ne lit pas les critères de recherche et le client API ne les transmet pas. Aucun suivi analytique des consultations ou ouvertures de détail n'est présent ; il serait nécessaire pour mesurer la métrique proposée en production. |

### 6.2. Risques

- **Sécurité** : traiter les bornes comme des données non fiables et les valider côté serveur ; les comparaisons doivent rester paramétrées par l'ORM.
- **Données existantes** : aucun impact sur les objets déjà enregistrés ; les tarifs sont strictement positifs et stockés avec deux décimales.
- **Performance** : appliquer le filtre avant la pagination. Si le catalogue grandit, les recherches par tarif pourraient nécessiter un index, à confirmer par mesure.

### 6.3. Taille estimée

**S** — évolution du filtrage de liste dans les couches API, métier, dépôt et frontend, sans changement de persistance ; ajouter des tests ciblés sur les bornes et les refus.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Conservation des critères après rechargement ou partage de la page | Inscrire les bornes dans l'adresse de la page | Garder les critères uniquement dans l'état de la page |Option A. On peut recharger la page, utiliser le bouton "Retour" ou bien partager le lien |
| Précision des bornes saisies | Limiter la saisie à deux décimales, comme les tarifs enregistrés | Accepter davantage de décimales et comparer la valeur exacte aux tarifs enregistrés | option A, deux décimales. c'est la précision des tarifs de base et plus de décimales n'aurait pas de sens pour un prix en euros. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, avec filtre facultatif par minimum et/ou maximum, critères inclusifs, message de validation des valeurs négatives ou non numériques et refus d'un minimum supérieur au maximum.
- **V2** : aucune itération définie.
- **Plus tard / backlog** : évaluer l'ajout d'un index sur le tarif à partir des mesures de performance lorsque le catalogue aura grandi.

## 9. Questions ouvertes

- Aucune : les questions ont été tranchées dans la section 7, et la métrique ne
  demande pas de suivi analytique.
