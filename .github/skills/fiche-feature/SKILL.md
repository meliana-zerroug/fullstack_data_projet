---
name: fiche-feature
description: Rédige la fiche d'une nouvelle fonctionnalité de GearShare dans
  docs/features/<nom>/fiche.md. À utiliser quand on demande de cadrer, spécifier,
  décrire, rédiger la spec ou la PRD d'une feature, ou quand on propose d'ajouter
  une nouvelle fonctionnalité, avant tout plan ou tout code.
---

# Rédiger une fiche feature

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois, sur :
   le problème, les utilisateurs, les cas de refus, ce qui est hors périmètre.
2. Lis le code concerné (modèles, services, routers) pour remplir l'évaluation technique.
   Signale explicitement tout prérequis absent de l'existant.
3. Remplis docs/templates/fiche-feature.md et écris le résultat dans
   docs/features/<nom>/fiche.md.
4. Dans la section « Options et compromis », propose des options mais laisse la colonne
   « Décision » vide : c'est à moi de trancher.
5. Le problème (section 1) est formulé sans solution, et l'hypothèse (section 2) a une
   métrique mesurable.
6. Chaque user story a au moins un critère de refus : non connecté, pas le droit,
   ressource absente, doublon ou donnée invalide.
7. Les critères d'acceptation décrivent ce qu'on observe de l'extérieur, au format
   Given / When / Then. Ils ne mentionnent ni route, ni code HTTP, ni nom de table.
8. Numérote les stories US-01, US-02… et les critères AC-01.1, AC-01.2… : ces numéros
   serviront à nommer les tests.
9. N'écris aucun code et ne modifie aucun fichier en dehors de docs/features/.
10. Laisse le statut de la fiche à « brouillon » : c'est moi qui la passe à « validée ».