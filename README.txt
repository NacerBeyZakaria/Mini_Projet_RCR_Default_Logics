LOGIQUE DES DÉFAUTS — Mini-projet 1 (RCR, USTHB, 4-ING-IA)
==========================================================

1. INSTALLATION
---------------
Prérequis : Python 3.9 ou plus récent.

    pip install -r requirements.txt        (installe PyQt6)

Linux : si la fenêtre ne s'ouvre pas, installer les bibliothèques Qt :
    sudo apt install libxcb-cursor0 libxkbcommon-x11-0

2. LANCEMENT
------------
    python main.py

Tests du moteur logique (sans interface) :
    python test_moteur.py

3. ORGANISATION DU CODE
-----------------------
    formules.py      texte -> formule (lire_formule), affichage ¬ ∧ ∨ → ↔
                     (afficher_formule), variables(formules)
    raisonnement.py  cohérence, conséquence logique, sous-ensemble minimal
                     incohérent (Tseitin + DPLL, sans dépendance externe)
    defauts.py       classes Defaut et Theorie, lire_defaut, avertissements,
                     sauvegarde / chargement JSON
    extensions.py    applicabilité, extensions (algorithme du cours + vérification
                     finale), conséquences sceptique / crédule, niveaux 1 à 4
    exemples.py      théories du cours chargées par le menu « Exemples »
    interface.py     fenêtre PyQt6 : aucun calcul logique, uniquement des appels
    main.py          point d'entrée
    test_moteur.py   jeu de tests (33 tests)

4. SYNTAXE (option B : saisie dans l'interface)
-----------------------------------------------
    Connecteur   ¬    ∧    ∨    →     ↔      Vrai   Faux
    Saisie       ~    &    |    ->    <->    true   false

Les symboles Unicode peuvent aussi être tapés directement ou insérés avec la
palette de boutons. Atomes : p, Q, Oiseau(tweety), R(x,y).
Priorités : ¬ > ∧ > ∨ > → > ↔.

Défaut :   prérequis : just1, just2 / conséquent
           (prérequis vide autorisé :  : A / ¬A)

Remarque : les prédicats (P(x)) sont traités comme des atomes propositionnels ;
il n'y a pas de quantificateurs. Un défaut ouvert Oiseau(x) : Vole(x) / Vole(x)
s'écrit en entrant une instance fermée par constante (Oiseau(tweety) : ...).

5. UTILISATION
--------------
 - Ajouter une formule à W (ou un ensemble entier : { a, p -> b, c } ; séparateurs , ; ou retour ligne) / un défaut à D (Entrée ou bouton). Erreur de syntaxe :
   message précis, rien n'est ajouté. Justification incohérente : avertissement.
 - Double-clic sur un élément (ou clic droit) pour le modifier ; Échap annule ;
   Suppr supprime.
 - « Vérifier la cohérence de W » : affiche un sous-ensemble minimal incohérent,
   surligné en rouge.
 - « Générer les extensions » (F5) : nombre d'extensions, puis pour chacune la
   base In, les littéraux, les défauts appliqués et non appliqués (avec la raison).
 - Saisir φ puis « Sceptique ? » ou « Crédule ? » : réponse, niveau (1 à 4 de la
   hiérarchie du cours) et extensions contenant φ.
 - Enregistrer : fichier JSON contenant W, D ET les extensions (calculées au besoin).
   Ouvrir : retrouve W, D et les extensions (onglet « Résultats »), sans recalcul.
   Menu « Exemples » : théories du cours.
 - Mode clair / sombre mémorisé.

Raccourcis : Ctrl+N, Ctrl+O, Ctrl+S, Ctrl+Maj+S, F5, F1 (aide), Suppr.

6. ÉTAPE 6 — CRÉATIVITÉ
-----------------------
 - Exploration visible de TOUS les ordres d'application des défauts : pour chaque
   ordre (d1 → d2, d2 → d1, ...) l'extension obtenue ou le rejet par la vérification
   finale avec sa raison ; chaque extension indique les ordres qui y mènent.
 - Déductions classiques affichées pour chaque extension : modus ponens et contraposée
   (p -> q, p |- q ; p -> q, ¬q |- ¬p).
 - Classification des défauts (normal / semi-normal / général) et niveau 1 à 4 de la
   hiérarchie du cours pour φ (certaine, sceptique, crédule, aucune extension).
 - Saisie d'un ensemble { a, b, c } dans W, aperçu et erreurs en direct, thème
   clair/sombre, copie des résultats.

7. REMARQUES
------------
 - Le menu Exemples contient les théories du cours et de l'énoncé. Pour ajouter
   celles de la partie 4 du sujet : ajouter une entrée dans le dictionnaire
   EXEMPLES de exemples.py (nom, description, liste W, liste D).
 - Convention : s'il n'y a aucune extension, toute formule est conséquence
   sceptique « à vide » et aucune n'est conséquence crédule.
 - L'exploration visite chaque ENSEMBLE de défauts appliqués une seule fois
   (au plus 2^n états) au lieu des n! ordres.