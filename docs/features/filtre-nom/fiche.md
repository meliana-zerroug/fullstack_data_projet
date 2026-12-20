# Fiche feature — filtre par nom

**Statut** : validée
**Auteurs** : Damien Ledey
**Date** : 2026-12-20

## 1. Le problème

Les visiteurs doivent lire la liste complète ou parcourir plusieurs pages pour retrouver un objet dont ils connaissent tout ou partie du nom. Cela ralentit la recherche d'un objet précis et peut les conduire à abandonner la consultation de la liste.

Le dépôt backend contient déjà une recherche textuelle sur le titre des objets, mais le parcours frontend ne fournit pas de champ permettant d'envoyer ce critère ni de conserver la recherche dans l'adresse de la page.

## 2. L'hypothèse et la métrique

> Si les visiteurs peuvent rechercher un objet par une partie de son nom, ils retrouveront plus rapidement un objet précis et consulteront plus souvent sa fiche.

- **Métrique** : temps médian nécessaire à des utilisateurs de test pour retrouver un objet dont ils connaissent le nom, comparé à la lecture de toute la liste.
- **Cible** : au moins 50 % de temps en moins.

## 3. Les utilisateurs concernés

- **Visiteur non connecté** : rechercher rapidement un objet sans créer de compte.
- **Utilisateur connecté** : rechercher un objet depuis la même liste publique que les visiteurs.

## 4. User stories et critères d'acceptation

### US-01 — Trouver un objet par son nom

En tant que visiteur de la liste des objets, je veux rechercher par une partie du nom afin de retrouver rapidement une annonce correspondante.

```text
AC-01.1  Given la liste contient les objets « Vélo de ville » et « Perceuse »
         When je recherche « vélo »
         Then seules les annonces dont le nom contient « vélo », sans tenir
               compte de la casse, sont affichées

AC-01.2  Given aucun nom n'est renseigné
         When je consulte la liste
         Then les résultats ne sont pas restreints par le nom

AC-01.3  Given la liste contient plusieurs objets
         When je soumets une recherche contenant des espaces au début ou à la fin
         Then les espaces sont ignorés lors de la recherche

AC-01.4  Given aucun objet ne correspond au nom recherché
         When les résultats sont affichés
         Then un message indique qu'aucun objet ne correspond à la recherche,
               sans laisser croire que le catalogue entier est vide

AC-01.5  Given je ne suis pas connecté
         When je consulte la liste et applique une recherche valide
         Then les objets correspondants sont affichés sans demande de connexion

AC-01.6  Given j'ai renseigné un nom
         When je recharge la page, utilise le retour du navigateur ou partage l'adresse
         Then le critère reste visible dans le champ et dans l'URL

AC-01.7  Given une recherche est combinée avec la pagination
         When les résultats sont découpés
         Then la recherche est appliquée avant la pagination
```

## 5. Hors périmètre

- Filtrer ou modifier les tarifs des objets.
- Trier les résultats par nom ou par prix.
- Ajouter d'autres filtres au formulaire.
- Rechercher dans la description, l'identifiant du propriétaire ou les autres champs.
- Recherche phonétique, tolérance aux fautes ou moteur de recherche externe.
- Mise en cache, indexation dédiée ou suivi analytique en production.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucun changement de schéma ni migration attendu : le titre est déjà enregistré sur chaque objet. |
| Modèle métier (règles, où elles sont vérifiées) | Transmettre à la liste un texte facultatif `q`, normaliser les espaces vides côté frontend et appliquer une recherche en sous-chaîne sur le titre. |
| API (routes, codes de statut) | Conserver le paramètre public `q` sur `GET /items` et l'ajouter au client frontend avec les autres paramètres déjà disponibles. Aucun nouveau code d'erreur métier n'est nécessaire. |
| Autorisation (qui a le droit de quoi) | La recherche reste publique pour les visiteurs comme pour les utilisateurs connectés. |
| Frontend (écrans, formulaires) | Ajouter un champ de recherche dans la liste, conserver sa valeur dans l'URL et dans le champ, puis distinguer une recherche sans résultat d'un catalogue vide. |
| Prérequis absents de l'existant | Le dépôt supporte déjà la comparaison insensible à la casse sur `Item.titre`, mais l'API frontend ne transmet pas `q` et la page ne fournit pas de formulaire ni d'état de recherche. |

### 6.2. Risques

- **Sécurité** : utiliser exclusivement les paramètres de requête SQLAlchemy pour éviter toute interpolation SQL du texte recherché.
- **Données existantes** : aucune donnée ni structure existante n'est modifiée ; tous les noms déjà enregistrés restent consultables.
- **Performance** : le filtre insensible à la casse peut devenir coûteux si le catalogue augmente. Mesurer avant d'ajouter un index ou une recherche plus complexe.

### 6.3. Taille estimée

**S** — la recherche backend existe déjà partiellement ; l'évolution porte principalement sur les tests ciblés et l'intégration du formulaire frontend.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Correspondance du texte | Sous-chaîne insensible à la casse | Correspondance exacte | Option A. Une partie du nom est suffisante pour aider les visiteurs sans syntaxe spéciale. |
| Paramètre de l'API | Un nouveau paramètre `nom` | Réutiliser le paramètre `q` déjà prévu dans les couches backend | Option B. Le dépôt, le service et la route utilisent déjà `q` ; cela évite une variante redondante. |
| Conservation de la recherche | Champ seulement dans l'état de la page | Champ et critère dans l'URL | Option B. Le rechargement, le retour du navigateur et le partage d'un lien doivent conserver la recherche. |
| Résultats vides | Réutiliser « Aucun objet pour le moment » | Distinguer recherche sans résultat et catalogue vide | Option B. Ces deux situations ont des causes différentes et doivent produire des messages différents. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, avec recherche publique insensible à la casse sur une partie du nom, champs conservés dans l'URL, catalogue et recherche sans résultat distincts, et combinaison avec la pagination.
- **V2** : aucune itération définie.
- **Plus tard / backlog** : filtres supplémentaires, recherche dans la description, tolérance aux fautes, tri ou indexation dédiée si le besoin est confirmé.

## 9. Questions ouvertes

- Aucune : les choix principaux sont décrits dans la section 7.
