# Journal d'utilisation de l'agent

## Feature profil

### Fiche

- **Prompt** : " /fiche-feature Je veux une feature "Modifier son profil et son mot de passe".
Un utilisateur connecté peut :
- changer son nom affiché ;
- changer son mot de passe en donnant son ancien mot de passe.
Pose-moi tes questions une par une avant d'écrire la fiche dans docs/features/profil/fiche.md. "

- **Ce que l'agent a fait** :

Voici les questions qu'il m a posé
  -Quel problème concret cette fonctionnalité doit-elle résoudre pour les utilisateurs ? (Par exemple : nom affiché incorrect ou besoin de remplacer un mot de passe connu/oublié.)

  -Quels utilisateurs sont concernés et dans quelles conditions peuvent-ils modifier le profil ou le mot de passe ?

  -Dans quels cas faut-il refuser une modification ? Je pense notamment à un ancien mot de passe incorrect, des données invalides et un utilisateur non connecté. Y a-t-il d'autres refus ou règles à prévoir ?

  - Qu'est-ce qui doit rester explicitement hors périmètre de cette feature ? (Par exemple : email, récupération de mot de passe, autres informations du profil, session/déconnexion après changement.)

- **Ce qu'il a bien fait** :

 - Il a remarqué tout seul qu' après un
    changement de mot de passe, les sessions déjà ouvertes restent actives.
  - Il a précisé que l'identité doit venir du jeton et pas des données envoyées.
  - Il a réutilisé les règles de l'inscription (nom de 2 à 80 caractères, mot de
    passe de 12 à 128) et les fonctions de hachage qui existaient déjà.
  - AC-02.1 vérifie que le nouveau mot de passe fonctionne et que l'ancien ne
    fonctionne plus.


- **Ce que j'ai corrigé** :
  - La section 7 était vide et les mêmes questions étaient en section 9. J'ai rempli avec mes décisions
  - Sa métrique demandait de compter les modifications, ce que le projet ne fait
    pas. Je l'ai remplacée par un test avec 5 utilisateurs.

### Plan

- **Prompt** : " Rédige le plan d'implémentation de la fiche docs/features/profil/fiche.md,
en suivant le template docs/templates/plan-implementation.md.
Nomme les tests test_profil_ac_<story>_<critère>_<description>.
Il n'y a pas d'infrastructure de tests frontend : vérifie le frontend par une recette manuelle. "

- **Ce qu'il a bien fait** :
  - Avant d'écrire le plan, il a vu que la fiche promettait un nom visible sur les
  avis, alors que les avis n'affichent pas leur auteur. J'ai donc corrigé la fiche,
  le nom est vérifié sur la page profil et comme propriétaire des annonces, et
  l'affichage des avis est passé hors périmètre.
  - Il vérifie AC-02.1 par une vraie connexion, le nouveau mot de passe marche et
    l'ancien ne marche plus.
  - Il vérifie le nouveau nom à deux endroits : /auth/me et le champ owner d'une annonce.

- **Ce que j'ai corrigé** :

  - Le planificateur est en lecture seule donc il n'a pas pu corriger la fiche. Je l'ai
    corrigée moi-même (nom visible sur les annonces, affichage des avis hors périmètre).
  - Un ancien mot de passe faux renvoie 403, et le frontend transforme tout 403 en
    page d'erreur. J'ai ajouté à l'étape 3 que le formulaire doit intercepter ce 403
    et afficher un message.

### Implémentation

#### Étape 1

- **Prompt** : "Implémente uniquement l'étape 1 du plan docs/features/profil/plan.md.
  Ne touche à aucun fichier qui n'est pas listé dans cette étape.
  Respecte les conventions de AGENTS.md.
  Nomme les tests test_profil_ac_<story>_<critère>_<description>, comme dans le plan.
  Lance ensuite les tests avec : docker compose run --rm backend pytest"

- **Ce que l'agent a bien fait** :
  - Le refus d'un nouveau mot de passe identique est dans le schéma, qui compare bien
    les deux valeurs qui sont reçues.
  - Avec un ancien mot de passe incorrect, le test vérifie que ça n'a pas
    changé et que rien n'est enregistré.
  - AC-02.1 vérifie que le nouveau mot de passe fonctionne et que l'ancien ne
    fonctionne plus.
  - 131 tests passés (dont 9 nouveaux).

- **à faire attention** :
  - Pydantic ajoute « Value error, » devant le message du mot de passe identique ce sera
    à vérifier sur la page à l'étape 3.

#### Étape 2

- **Prompt** : "Implémente uniquement l'étape 2 du plan docs/features/profil/plan.md.
Ne touche à aucun fichier qui n'est pas listé dans cette étape.
Respecte les conventions de AGENTS.md.
Nomme les tests test_profil_ac_<story>_<critère>_<description>, comme dans le plan.
Lance ensuite les tests avec : docker compose run --rm backend pytest"

- **Ce que l'agent a bien fait** :
  - Les deux routes prennent l'utilisateur depuis le jeton. Un id
    envoyé dans la requête est refusé (422).
  - AC-01.1 vérifie le nouveau nom sur /auth/me.
  - AC-02.1 vérifie par une vraie connexion que le nouveau mot de passe marche et
    que l'ancien ne marche plus.
  - Les tests vérifient que la réponse ne contient pas de mot de passe.
  - 142 tests passés (dont 11 nouveaux).

- **À faire attention pour l'étape 3** :
  - Le message du mot de passe identique arrive avec le préfixe « Value error, »
    ajouté par Pydantic.
  - Le 403 doit être intercepté dans le formulaire, sinon le frontend affiche sa
    page d'erreur générale.

#### Étape 3

- **Prompt** : "Implémente uniquement l'étape 3 du plan docs/features/profil/plan.md.
Ne touche à aucun fichier qui n'est pas listé dans cette étape.
Respecte les conventions de AGENTS.md (pas de |safe dans les templates).
Attention :
- l'API renvoie 403 quand l'ancien mot de passe est faux : intercepte-le dans le formulaire et affiche "L'ancien mot de passe est incorrect." ;
- les messages 422 de Pydantic commencent par "Value error, " : n'affiche pas ce préfixe ;
- tous les messages affichés doivent être en français."

- **Ce que l'agent a bien fait** :
  - Le 403 de l'ancien mot de passe faux est intercepté on a bien un message dans le
    formulaire au lieu de la page d'erreur générale.
  - Le préfixe « Value error, » est retiré, et les messages de Pydantic sont
    traduits en français.
  - Les champs mot de passe ne sont jamais réaffichés après une erreur.
  - Le lien « Mon profil » n'apparaît que pour un utilisateur qui est connecté.

- **Ce que j'ai corrigé** :
  - Avec un nouveau mot de passe identique à l'ancien, la page affichait « Les
    informations fournies sont invalides. ». Cette erreur compare deux champs, donc
    Pydantic la rattache à « body » et pas à « new_password », et le code ne la
    reconnaissait pas. J'ai ajouté la reconnaissance du message.

### Revue

- **Prompt** : "Relis la branche feature/profil par rapport à main, avec la fiche
  docs/features/profil/fiche.md et le plan docs/features/profil/plan.md."

- **Résultat** : 8 défauts signalés, dont un seul sur le code. 142 tests passés.

- **Défauts corrigés** :
  - Aucun test ne vérifiait qu'un id envoyé dans la requête est refusé. Je l'avais
    vérifié à la main à l'étape 2 dans le navigateur. J'ai donc
    ajouté un test, Alice essaie de renommer Bob en envoyant son id, la requête est
    refusée (422) et aucun nom ne change. 143 tests passés.
  - Espaces en fin de ligne dans ce document.

- **Défauts ignorés** :
  - « utilisation-agent.md hors du plan » -> c'est voulu.
  - « Espace en fin de ligne dans plan.md, ligne 3 » : ce sont les deux espaces qui
    créent un retour à la ligne en Markdown.

- **Ce que le relecteur n'a pas pu voir** :
  - Le message du mot de passe identique s'affichait mal sur la page (« Les
    informations fournies sont invalides. »). Je l'avais trouvé et corrigé à
    l'étape 3, en testant directement sur la page.

