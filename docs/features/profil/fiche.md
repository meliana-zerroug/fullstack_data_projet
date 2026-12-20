# Fiche feature — modifier son profil et son mot de passe

**Statut** : validée

## 1. Le problème

Après la création de son compte, un utilisateur ne peut plus corriger ou changer son nom affiché, pourtant visible par les autres sur ses annonces. Il ne peut pas non plus remplacer un mot de passe qu'il pense compromis. Il risque alors de recréer un compte et de perdre le lien avec ses objets, ses réservations et ses avis.

## 2. L'hypothèse et la métrique

> Si les utilisateurs peuvent corriger leur nom affiché et remplacer un mot de passe compromis sans recréer leur compte, alors ils garderont le contrôle de leur compte et de leur historique.

- **Métrique** : lors d'un test avec 5 utilisateurs, la part de ceux qui réussissent à changer leur nom puis leur mot de passe sans aide, en moins de 2 minutes. Cible : 100 %.

## 3. Les utilisateurs concernés

- **Utilisateur connecté** : corriger ou changer son nom affiché et remplacer son mot de passe, uniquement sur son propre compte.

## 4. User stories et critères d'acceptation

### US-01 — Modifier son nom affiché

En tant qu'utilisateur connecté, je veux changer mon nom affiché afin de corriger une erreur ou de choisir un autre nom visible sur mes annonces et mes avis.

```text
AC-01.1  Given je suis connecté
         When je soumets un nom affiché valide
         Then mon nouveau nom est enregistré : il apparaît sur ma page profil
         et comme propriétaire de mes annonces dans l'API (champ owner)

AC-01.2  Given je ne suis pas connecté
         When je tente de changer un nom affiché
         Then aucun nom n'est modifié

AC-01.3  Given je suis connecté
         When je soumets un nom vide, de moins de 2 caractères ou de plus de
         80 caractères
         Then mon nom affiché reste inchangé
```

### US-02 — Changer son mot de passe

En tant qu'utilisateur connecté, je veux remplacer mon mot de passe en fournissant l'ancien afin de sécuriser mon compte sans en créer un nouveau.

```text
AC-02.1  Given je suis connecté et je fournis mon ancien mot de passe correct
         When je soumets un nouveau mot de passe valide, différent de l'ancien
         Then le nouveau mot de passe permet de me connecter et l'ancien ne le
         permet plus

AC-02.2  Given je ne suis pas connecté
         When je tente de changer mon mot de passe
         Then aucun mot de passe n'est modifié

AC-02.3  Given je suis connecté mais je fournis un ancien mot de passe incorrect
         When je soumets un nouveau mot de passe
         Then mon mot de passe reste inchangé

AC-02.4  Given je suis connecté et je fournis mon ancien mot de passe correct
         When je soumets un nouveau mot de passe de moins de 12 caractères ou
         de plus de 128 caractères
         Then mon mot de passe reste inchangé

AC-02.5  Given je suis connecté et je fournis mon ancien mot de passe correct
         When je soumets comme nouveau mot de passe la même valeur que l'ancien
         Then mon mot de passe reste inchangé
```

## 5. Hors périmètre

- Changer l'adresse email.
- Récupérer un mot de passe oublié par email.
- Supprimer son compte.
- Ajouter ou changer une photo de profil.
- Afficher les avis et le nom de leur auteur.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Modifier les champs du compte existant : nom affiché et empreinte du mot de passe. Aucun nouveau champ ni table n'est requis ; pas de migration attendue. |
| Modèle métier (règles, où elles sont vérifiées) | Vérifier l'ancien mot de passe avant de le remplacer, refuser un nouveau mot de passe identique à l'ancien et appliquer les limites de validation existantes. Réutiliser le hachage et la vérification déjà employés à l'inscription et à la connexion. |
| API (routes, codes de statut) | Ajouter des opérations authentifiées pour modifier les données du compte. Les schémas existants imposent 2 à 80 caractères au nom affiché et 12 à 128 caractères au mot de passe ; les erreurs métier sont traduites par l'application en réponses adaptées. |
| Autorisation (qui a le droit de quoi) | Seul l'utilisateur connecté peut modifier son propre compte. L'identité doit provenir du jeton et non des données soumises. Le changement de mot de passe doit exiger et vérifier l'ancien mot de passe. |
| Frontend (écrans, formulaires) | Ajouter une page ou une section de profil avec des formulaires distincts pour le nom affiché et le mot de passe ; relayer les appels à l'API backend via le client API unique existant. |
| Prérequis absents de l'existant | Le modèle et les schémas de compte existent, ainsi que l'authentification, les fonctions de hachage/vérification et la dépendance d'utilisateur connecté. En revanche, aucun service de profil ni méthode de dépôt pour mettre à jour un utilisateur n'existe ; l'API ne permet pas de modifier le compte et le frontend ne possède pas de page de profil. |

### 6.2. Risques

- **Sécurité** : ne jamais retourner ni journaliser l'empreinte du mot de passe ; vérifier l'ancien mot de passe côté serveur et ne pas accepter d'identifiant de compte fourni par le client. Le JWT existant est autonome et aucun mécanisme de révocation des jetons n'est présent.
- **Données existantes** : conserver le même compte et son identifiant afin que les objets, réservations et avis restent associés à l'utilisateur. Les changements de mot de passe doivent remplacer l'empreinte, jamais stocker le mot de passe en clair.
- **Performance** : impact négligeable ; la vérification et le hachage du mot de passe utilisent déjà PBKDF2 avec 600 000 itérations.

### 6.3. Taille estimée

**M** — deux parcours de modification sécurisés nécessitent des schémas, règles métier, opérations de persistance, intégration API et formulaires frontend, mais ne demandent pas de changement de structure de base de données.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Sessions déjà ouvertes après un changement de mot de passe | Les laisser actives jusqu'à expiration de leur jeton | Exiger une nouvelle connexion et invalider les sessions existantes, ce qui requiert un mécanisme de révocation absent |Option A Le projet n'a pas de mécanisme pour révoquer un jeton, et un jeton expire au bout de 60 minutes. Invalider les sessions est une amélioration pour plus tard  |
| Demander l'ancien mot de passe pour changer le nom affiché | Autoriser le changement avec la seule authentification active | Demander une nouvelle confirmation du mot de passe |Option A. Le nom n'est pas une donnée sensible, et l'utilisateur est déjà authentifié par son jeton. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 et US-02, avec les limites déjà appliquées à l'inscription (nom affiché de 2 à 80 caractères, mot de passe de 12 à 128 caractères), vérification de l'ancien mot de passe et refus d'un nouveau mot de passe identique.
- **V2** : aucune définie.
- **Plus tard / backlog** : changement d'email, récupération du mot de passe par email, suppression de compte et photo de profil, traités hors de cette feature.

## 9. Questions ouvertes

- Aucune : les deux questions ont été tranchées en section 7.
