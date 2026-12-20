# Journal d'utilisation de l'agent 

## Feature historique 

### Fiche
- **Prompt** : « On va ajouter une feature : chaque utilisateur connecté peut voir son historique,
c'est-à-dire ce qu'il a emprunté et ce qu'il a prêté. Utilise le skill fiche-feature
pour rédiger la fiche dans docs/features/historique/fiche.md.»

- **Ce que l'agent a fait** : questions qu'il m'a posé : 
- Quel besoin concret ou quelle difficulté l'historique doit-il résoudre ?

- Qui peut consulter cet historique, et de quelles activités doit-il rendre compte (emprunts, prêts, statuts, périodes) ?

- Quels cas doivent être refusés ou ne rien exposer (par exemple utilisateur non connecté, données d'un autre utilisateur, historique vide) ?

- Quelles fonctionnalités ou données sont explicitement exclues de cette feature ?


- **Ce qu'il a bien fait** :

  - Il a repéré tout seul que la route actuelle GET /reservations est publique
    (n'importe qui peut lister toutes les réservations), et il l'a signalé comme
    risque de sécurité.
   - Il a pensé de lui-même au cas de l'historique vide : il l'a proposé dans
    ses questions, puis en a fait un critère (AC-01.2 et AC-02.2).

- **Ce que j'ai corrigé** : 

  - J'ai rempli la section 7 (une page avec deux sections, les plus récentes
    d'abord, pas de pagination).
  - J'ai ajouté les critères AC-01.5 et AC-02.5 sur l'ordre d'affichage, pour
    qu'il soit testé.
  - J'ai mis « modifier la liste publique des réservations » hors périmètre,
    la page d'un objet l'utilise, et la changer risquait de la casser.

### Plan : 

-  **Prompt**  : Rédige le plan d'implémentation de la fiche docs/features/historique/fiche.md,
    en suivant le template docs/templates/plan-implementation.md.

- **Ce que l'agent a bien fait** :
  - Il a déclaré la route GET /reservations/historique avant la route
    /{reservation_id}. Sinon, FastAPI aurait pris « historique » pour un numéro
    de réservation et répondu 422.
  - Il a prévu une jointure avec les objets pour charger les titres, ce qui évite
    le problème N+1.
  - aucun identifiant d'utilisateur n'est accepté dans la requête.
  - Il a respecté le hors périmètre, la route publique GET /reservations
    n'est pas modifiée.

- **Ce que j'ai corrigé** :
  - Les tests d'isolation (AC-01.4 et AC-02.4) testaient seulement la requête SQL
    du repository. Je les ai déplacés au niveau de l'API (étape 2), une erreur dans le service
    ou la route peut ne pas être détectée si une règle de sécurité est mal testée. 
  - J'ai passé le statut du plan à « validé ».
  - Comme le planificateur ne peut pas écrire de fichier, j'ai créé plan.md
    moi-même, en copiant le plan.

### Implémentation

#### Etape 1

- **Prompt** : « Implémente uniquement l'étape 1 du plan
  docs/features/historique/plan.md. Ne touche à aucun fichier qui n'est pas listé
  dans cette étape. Lance ensuite les tests avec :
  docker compose run --rm backend pytest »

- **Ce que l'agent a bien fait** :
  - Il n'a modifié que les 3 fichiers prévus par le plan.
  - Il a chargé les titres des objets avec une jointure,
    donc en une seule requête, sans problème de N+1.
  - Il a ajouté un second critère de tri (l'id) pour départager deux réservations
    qui commencent le même jour.
  - Les tests passaient ->  79 passed.


- **Ce que j'ai corrigé** :
  - Il avait nommé deux tests de repository test_ac_01_4 et test_ac_02_4, alors
    que le plan réserve ces noms aux tests API de l'étape 2. Deux fonctions avec
    le même nom dans un fichier Python, la deuxième remplace la première sans
    erreur, et un test aurait disparu. Je les ai fait renommer.
  - Dans les tests de tri, il créait deux réservations actives du même objet qui
    se chevauchent, ce que l'application interdit. Le test passait car il écrit
    directement en base. Je lui ai fait mettre l'une d'elles au statut « annulee ».
  - En relisant, j'ai remarqué que les numéros AC de l'historique
    sont les mêmes que ceux de la feature avis, dans le même fichier de tests.
    Les tests ne sont pas perdus, car les noms complets diffèrent, mais c'est ambigu -> 
    pytest -k ac_01_5 lance un test de chaque feature.Je les renomme donc à l'étape 2.

#### Etape 2

- **Prompt** : "Implémente uniquement l'étape 2 du plan docs/features/historique/plan.md.
Ne touche à aucun fichier qui n'est pas listé dans cette étape.
Nomme tous les tests de cette feature test_historique_ac_<story>_<critère>_<description>,
renomme aussi les deux tests de tri de l'étape 1 sur ce modèle, et mets à jour
le tableau de traçabilité du plan.
Lance ensuite les tests avec : docker compose run --rm backend pytest"

- **Ce que l'agent a bien fait** :

  - Route déclarée avant /{reservation_id}, identité tirée uniquement du jeton.
  - Tests d'isolation écrits au niveau de l'API, comme prévu dans le plan corrigé.
  - Tous les tests renommés en test_historique_ac_..., tableau de traçabilité
    mis à jour, pytest -k historique lance exactement les 10 tests de la feature.
  - Résultat : 85 passed ; la route répond 401 sans connexion.

#### Etape 3

- **Prompt** : " Implémente uniquement l'étape 3 du plan docs/features/historique/plan.md.
Ne touche à aucun fichier qui n'est pas listé dans cette étape.
Respecte les conventions de AGENTS.md, le jeton est passé en paramètre à
api_client, pas de |safe dans les templates. "

- **Ce que l'agent a bien fait** :

  - Seulement les 4 fichiers du plan ; lien « Historique » visible uniquement
    quand on est connecté.
  - Redirection vers la connexion sans jeton, et aussi avec un jeton invalide.

### Revue

- **Prompt** : « Relis la branche feature/historique par rapport à main, avec la
  fiche docs/features/historique/fiche.md et le plan
  docs/features/historique/plan.md. »

- **Résultat** : un seul défaut signalé. Tous les autres points de sa checklist
  (API, tests, base, couches, sécurité) sans défaut. 85 tests passés, 0 échoué.

- **Défaut écarté** :
  - Il a signalé que utilisation-agent.md n'était pas prévu dans le plan.
    Mais ce fichier est le journal de mon usage de l'agent.

- **Ce que le relecteur n'a pas vu** :
  - Sa checklist ne vérifie pas l'affichage. Il n'a pas relevé que les dates
    s'affichent au format 2027-05-01 et le statut sans accent (« annulee »).

  - Décision : corrigé. J'ai demandé à l'agent d'afficher les dates au format
    jj/mm/aaaa et le statut avec une majuscule et un accent dans historique.html.