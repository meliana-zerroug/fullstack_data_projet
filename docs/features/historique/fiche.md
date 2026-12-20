# Fiche feature — historique

**Statut** : Validée
**Auteurs** : Meliana 


## 1. Le problème

Un utilisateur ne peut pas retrouver facilement les objets qu'il a empruntés ou prêtés. Pour consulter les informations d'une réservation, il doit ouvrir les objets un par un.

## 2. L'hypothèse et la métrique

> Si les utilisateurs connectés peuvent retrouver leurs réservations d'emprunt et de prêt au même endroit, ils retrouveront plus rapidement les informations de leurs transactions.

- **Métrique** : réduction du temps médian nécessaire à des utilisateurs de test pour retrouver le titre, les dates et le statut d'une réservation, comparé à la consultation des objets un par un. Cible : une réduction d'au moins 50 %.

## 3. Les utilisateurs concernés

- **Emprunteur connecté** : retrouver les objets qu'il a empruntés ainsi que les dates et le statut de chaque réservation.
- **Prêteur connecté** : retrouver les objets qu'il a prêtés ainsi que les dates et le statut de chaque réservation.

## 4. User stories et critères d'acceptation

### US-01 — Consulter ses emprunts

En tant qu'emprunteur connecté, je veux consulter l'historique des objets que j'ai empruntés afin de retrouver les informations de mes réservations sans ouvrir chaque objet.

```text
AC-01.1  Given je suis connecté et j'ai des réservations en tant qu'emprunteur
         When je consulte mon historique d'emprunts
         Then chaque réservation affiche le titre de l'objet, les dates de début
         et de fin, et son statut

AC-01.2  Given je suis connecté et n'ai aucune réservation en tant qu'emprunteur
         When je consulte mon historique d'emprunts
         Then un état indiquant que l'historique est vide est affiché

AC-01.3  Given je ne suis pas connecté
         When je tente de consulter un historique d'emprunts
         Then aucune donnée d'historique n'est affichée

AC-01.4  Given je suis connecté
         When je consulte mon historique d'emprunts
         Then aucune réservation appartenant à un autre emprunteur n'est affichée

AC-01.5  Given je suis connecté et j'ai plusieurs réservations en tant qu'emprunteur
         When je consulte mon historique d'emprunts
         Then les réservations sont affichées de la plus récente à la plus ancienne
```

### US-02 — Consulter ses prêts

En tant que prêteur connecté, je veux consulter l'historique des objets que j'ai prêtés afin de retrouver les informations de leurs réservations sans ouvrir chaque objet.

```text
AC-02.1  Given je suis connecté et des réservations concernent mes objets
         When je consulte mon historique de prêts
         Then chaque réservation affiche le titre de l'objet, les dates de début
         et de fin, et son statut

AC-02.2  Given je suis connecté et aucune réservation ne concerne mes objets
         When je consulte mon historique de prêts
         Then un état indiquant que l'historique est vide est affiché

AC-02.3  Given je ne suis pas connecté
         When je tente de consulter un historique de prêts
         Then aucune donnée d'historique n'est affichée

AC-02.4  Given je suis connecté
         When je consulte mon historique de prêts
         Then aucune réservation portant sur l'objet d'un autre prêteur n'est affichée

AC-02.5  Given je suis connecté et plusieurs réservations concernent mes objets
         When je consulte mon historique de prêts
         Then les réservations sont affichées de la plus récente à la plus ancienne
         
```

## 5. Hors périmètre

- Filtrer ou rechercher des réservations.
- Exporter l'historique ou afficher des statistiques.
- Consulter l'historique d'un autre utilisateur.
- Modifier la liste publique des réservations existante (utilisée par la page d'un objet).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Les réservations possèdent déjà les dates, le statut, l'emprunteur et l'objet associé. Aucune nouvelle table ni migration ne paraît nécessaire. |
| Modèle métier (règles, où elles sont vérifiées) | Ajouter la lecture des réservations pour lesquelles l'utilisateur connecté est l'emprunteur, ou le propriétaire de l'objet associé. Les deux ensembles doivent rester distincts afin de ne pas confondre emprunts et prêts. |
| API (routes, codes de statut) | Exposer la consultation authentifiée de l'historique en s'appuyant sur l'identité de l'utilisateur connecté et en retournant, pour chaque réservation, le titre de l'objet, les dates et le statut. |
| Autorisation (qui a le droit de quoi) | Un utilisateur ne consulte que les réservations où il est emprunteur ou propriétaire de l'objet. L'identité doit provenir du jeton, jamais d'un identifiant fourni par le client. |
| Frontend (écrans, formulaires) | Ajouter un accès à l'historique pour les utilisateurs connectés et présenter les réservations d'emprunt et de prêt avec le titre, les dates et le statut. Aucun formulaire n'est requis. |
| Prérequis absents de l'existant | Les données nécessaires existent dans les modèles `Reservation` et `Item`. En revanche, le dépôt ne fournit pas encore de requêtes filtrant les réservations par emprunteur ou par propriétaire de l'objet, ni de vue frontend d'historique. La liste API actuelle des réservations n'est pas limitée à l'utilisateur connecté ; la nouvelle consultation doit appliquer les contrôles d'accès par utilisateur et ne pas exposer les historiques d'autrui. |

### 6.2. Risques

- **Sécurité** : l'API actuelle permet de lister les réservations sans les restreindre à l'utilisateur courant ; ne pas réutiliser cette liste telle quelle pour afficher l'historique. Vérifier l'accès côté serveur et ne pas se fier à un identifiant d'utilisateur fourni par le client.
- **Données existantes** : les réservations annulées et terminées sont déjà représentées par leur statut. L'historique doit les restituer sans les confondre avec les réservations actives.
- **Performance** : le chargement des titres nécessite de joindre les objets aux réservations. Prévoir des requêtes adaptées et éviter les chargements répétés par réservation si l'historique contient beaucoup de résultats.

### 6.3. Taille estimée

**M** — ajouter les lectures filtrées et sécurisées dans les couches de données, service et API, puis créer l'accès et l'affichage frontend, avec des tests couvrant les deux rôles et l'isolation des historiques.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Présentation des deux rôles | Deux sections distinctes sur une même page | Deux vues distinctes, une pour les emprunts et une pour les prêts |Option A c'est mieux de tout voir en une seule fois et ça fait un seul lien dans le menu |
| Ordre des réservations | De la plus récente à la plus ancienne | De la plus ancienne à la plus récente | Option A on met d'abord les plus récentes parce que ce que l'on cherche le plus souvent c'est le prêt en cours ou le dernier |
| Affichage d'un historique volumineux | Afficher toutes les réservations sur une seule page | Répartir l'historique sur plusieurs pages | Option A tout sur une seule page en général un étudiant a peu de prêt |

## 8. MVP et itérations suivantes

- **MVP** : US-01 et US-02 ; consultation des emprunts et des prêts par l'utilisateur connecté, avec le titre, les dates et le statut, et sans accès à l'historique d'autrui.
- **V2** : aucune évolution définie.
- **Plus tard / backlog** : toute évolution éventuelle sera réévaluée sans inclure les filtres, la recherche, l'export ou les statistiques dans cette version.

## 9. Questions ouvertes

- Aucune : les questions ont été tranchées dans la section 7.