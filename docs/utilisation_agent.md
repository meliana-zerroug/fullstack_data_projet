# Journal d'utilisation de l'agent

## Feature historique (Meliana)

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

### **Plan** : 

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

### Etape 1

