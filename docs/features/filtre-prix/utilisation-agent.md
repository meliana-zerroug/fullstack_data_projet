# Journal d'utilisation de l'agent 

## Feature filtre-prix 

### Fiche
- **Prompt** : "On va ajouter une feature : sur la liste des objets, un visiteur peut filtrer
par prix (tarif par jour minimum et/ou maximum). Utilise le skill fiche-feature
pour rédiger la fiche dans docs/features/filtre-prix/fiche.md."

- **Ce que l'agent a fait** : D'abord il m'a posé 4 questions auxquelles j'ai répondu. Ensuite il a rédigé la fiche 


- **Ce qu'il a bien fait** :

  - Il a précisé que les bornes sont incluses 
  - Il a distingué « aucun objet ne correspond aux critères » d'un catalogue vide
    (AC-01.5).
  - Il a pensé au visiteur non connecté, le filtre doit rester public.
  - Il a prévu d'appliquer le filtre avant la pagination, sinon on ne filtrerait
    que les 20 premiers objets.


- **Ce que j'ai corrigé** : 

  - AC-01.6 mélangeait trois refus. Je l'ai séparé en trois critères (AC-01.6 à
    AC-01.8) pour avoir un test par refus.
  - Sa métrique (proportion de recherches qui mènent à l'ouverture d'un détail)
    demandait un suivi analytique qui n'existe pas dans le projet. Il l'avait
    lui-même signalé dans la section 6.1, mais l'avait gardée. Je l'ai remplacée
    par une métrique mesurable -> le temps pour trouver un objet sous un budget,
    avec des utilisateurs de test.
  - J'ai rempli la section 7. 

### Plan : 

-  **Prompt**  : " Rédige le plan d'implémentation de la fiche docs/features/filtre-prix/fiche.md,
en suivant le template docs/templates/plan-implementation.md.
Nomme les tests test_filtre_prix_ac_<story>_<critère>_<description>. " 

- **Ce que j'ai corrigé** :

  - Le plan prévoyait des tests automatiques du frontend (frontend/tests, avec
    unittest).Cependant le projet n'a aucune infrastructure de tests frontend, et le
    conteneur ne reçoit que le dossier app donc la commande de vérification n'aurait
    rien trouvé. J'ai remplacé ces tests par la recette manuelle, comme pour
    l'historique.


### Implémentation

#### Etape 1

- **Prompt** : 

- **Ce que l'agent a bien fait** :



- **Ce que j'ai corrigé** :
