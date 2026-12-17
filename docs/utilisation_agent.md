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
  - Il a ajouté un critère pour l'historique vide, que je n'avais pas demandé.

- **Ce que j'ai corrigé** : 

  - J'ai rempli la section 7 (une page avec deux sections, les plus récentes
    d'abord, pas de pagination) : l'agent laisse ces décisions à l'humain.
  - J'ai ajouté les critères AC-01.5 et AC-02.5 sur l'ordre d'affichage, pour
    qu'il soit testé.
  - J'ai mis « modifier la liste publique des réservations » hors périmètre :
    la page d'un objet l'utilise, et la changer risquait de la casser.


