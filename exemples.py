# -*- coding: utf-8 -*-
"""
exemples.py
===========
Théories d'exemple (cours + énoncé) chargées par le menu « Exemples ».
Pour en ajouter une : ajouter une entrée dans EXEMPLES
(nom -> (description, liste W, liste D)).
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Tuple

from defauts import Theorie, lire_defaut
from formules import lire_formule

# nom : (description, W, D)
EXEMPLES: Dict[str, Tuple[str, List[str], List[str]]] = OrderedDict([
    ("Exemple de l'énoncé (o, p, v)", (
        "Théorie du schéma de l'énoncé : une extension, littéraux o, v, ¬p.",
        ["o", "p -> o", "p -> ~v"],
        ["o : v / v", "a : c / b"])),

    ("Tweety est un oiseau", (
        "Cours, exemple 1 : le défaut s'applique, Tweety vole.",
        ["Oiseau(tweety)"],
        ["Oiseau(tweety) : Vole(tweety) / Vole(tweety)"])),

    ("Tweety est un pingouin", (
        "Cours, exemple 2 : l'exception est représentée dans W, le défaut est bloqué.",
        ["Oiseau(tweety)", "Pingouin(tweety)", "Pingouin(tweety) -> ~Vole(tweety)"],
        ["Oiseau(tweety) : Vole(tweety) / Vole(tweety)"])),

    ("Tweety et Polly (semi-normal)", (
        "Défaut semi-normal : la justification ajoute ¬Pingouin ; seul Polly vole.",
        ["Oiseau(tweety)", "Oiseau(polly)", "Pingouin(tweety)"],
        ["Oiseau(tweety) : Vole(tweety) & ~Pingouin(tweety) / Vole(tweety)",
         "Oiseau(polly) : Vole(polly) & ~Pingouin(polly) / Vole(polly)"])),

    ("Deux extensions", (
        "Cours, exemple 3 : E1 = Th({A, C}) et E2 = Th({A, ¬B}).",
        ["A"],
        ["A : B / C", "A : ~C / ~B"])),

    ("Diamant de Nixon", (
        "Cours, exemple 4 : deux extensions contradictoires ; aucune opinion sceptique.",
        ["Quaker(nixon)", "Republicain(nixon)"],
        ["Quaker(nixon) : Pacifiste(nixon) / Pacifiste(nixon)",
         "Republicain(nixon) : ~Pacifiste(nixon) / ~Pacifiste(nixon)"])),

    ("Aucune extension", (
        "Défaut qui scie la branche : « : A / ¬A » n'a pas d'extension.",
        [],
        [": A / ~A"])),

    ("Vérification finale (défauts généraux)", (
        "Sans la vérification finale on accepterait à tort B. Unique extension Th({¬A}).",
        [],
        [": A / B", ": C / ~A"])),
])


def construire(nom: str) -> Theorie:
    """Construit la théorie d'exemple `nom`."""
    _, w, d = EXEMPLES[nom]
    t = Theorie(nom)
    for texte in w:
        t.ajouter_formule(lire_formule(texte))
    for texte in d:
        t.ajouter_defaut(lire_defaut(texte))
    return t