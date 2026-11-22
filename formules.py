# -*- coding: utf-8 -*-
"""
formules.py
===========
Lecture (texte -> formule) et affichage (formule -> texte) des formules.

Syntaxe acceptée (ASCII ou symboles Unicode, les deux se mélangent) :

    Connecteur   ¬      ∧      ∨      →       ↔        Vrai    Faux
    Saisie       ~      &      |      ->      <->       true    false

Les variables / propositions / prédicats sont des identifiants : p, o, karim,
P, Q, Oiseau(tweety), R(x,y) ...
Un prédicat appliqué (P(x)) est traité comme un atome propositionnel dont le
nom est le texte normalisé « P(x) ».

Priorités (du plus fort au plus faible) :  ¬   ∧   ∨   →   ↔
(→ est associatif à droite : a -> b -> c  se lit  a -> (b -> c)).

Représentation interne (arbre immuable, hachable) :
    ('var', nom) | ('const', bool) | ('not', a)
    ('and', a, b) | ('or', a, b) | ('imp', a, b) | ('iff', a, b)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List

#  Type Formule

@dataclass(frozen=True)
class Formule:
    """Formule logique : `arbre` (immuable) + `texte` (saisie d'origine).

    Deux formules sont égales si leurs arbres sont égaux (le texte est ignoré).
    """
    arbre: tuple
    texte: str = field(default="", compare=False)

    def __str__(self) -> str:  # affichage avec ¬ ∧ ∨ → ↔
        return afficher_formule(self)


#  Affichage

SYMBOLES_UNICODE = {"not": "¬", "and": "∧", "or": "∨", "imp": "→",
                    "iff": "↔", "true": "⊤", "false": "⊥"}
SYMBOLES_ASCII = {"not": "~", "and": "&", "or": "|", "imp": "->",
                  "iff": "<->", "true": "true", "false": "false"}

_PRIORITE = {"iff": 1, "imp": 2, "or": 3, "and": 4, "not": 5,
             "var": 6, "const": 6}


def _formater(a: tuple, s: dict) -> str:
    """Écrit l'arbre `a` avec le jeu de symboles `s` (parenthèses minimales)."""
    k = a[0]
    if k == "var":
        return a[1]
    if k == "const":
        return s["true"] if a[1] else s["false"]
    if k == "not":
        interne = _formater(a[1], s)
        if _PRIORITE[a[1][0]] < _PRIORITE["not"]:
            interne = f"({interne})"
        return s["not"] + interne
    p = _PRIORITE[k]
    g, d = a[1], a[2]
    gt, dt = _formater(g, s), _formater(d, s)
    pg, pd = _PRIORITE[g[0]], _PRIORITE[d[0]]
    if k in ("and", "or"):
        if pg < p:
            gt = f"({gt})"
        if pd <= p:
            dt = f"({dt})"
    elif k == "imp":             # associatif à droite
        if pg <= p:
            gt = f"({gt})"
        if pd < p:
            dt = f"({dt})"
    else:                        # iff : parenthésage explicite
        if pg <= p:
            gt = f"({gt})"
        if pd <= p:
            dt = f"({dt})"
    return f"{gt} {s[k]} {dt}"


def afficher_formule(f: Formule) -> str:
    """Chaîne avec les symboles ¬ ∧ ∨ → ↔ (⊤ / ⊥ pour Vrai / Faux)."""
    return _formater(f.arbre, SYMBOLES_UNICODE)


def formule_ascii(f: Formule) -> str:
    """Chaîne en syntaxe clavier (~ & | -> <->), relisible par lire_formule."""
    return _formater(f.arbre, SYMBOLES_ASCII)


def _creer(arbre: tuple) -> Formule:
    return Formule(arbre, _formater(arbre, SYMBOLES_ASCII))


def depuis_arbre(arbre: tuple) -> Formule:
    """Formule construite à partir d'un arbre (texte = syntaxe clavier)."""
    return _creer(arbre)


def negation(f: Formule) -> Formule:
    """¬f (la double négation est simplifiée)."""
    if f.arbre[0] == "not":
        return _creer(f.arbre[1])
    return _creer(("not", f.arbre))

#  Variables

def variables(formules: Iterable[Formule]) -> List[str]:
    """Liste triée des variables / propositions / prédicats utilisés."""
    trouvees = set()

    def parcours(a: tuple) -> None:
        if a[0] == "var":
            trouvees.add(a[1])
        elif a[0] == "not":
            parcours(a[1])
        elif a[0] != "const":
            parcours(a[1])
            parcours(a[2])

    for f in formules:
        parcours(f.arbre)
    return sorted(trouvees)

#  Lecture : analyse lexicale

_VRAI = {"true", "vrai", "⊤"}
_FAUX = {"false", "faux", "⊥"}
_UN = {"~": "NOT", "!": "NOT", "¬": "NOT", "&": "AND", "∧": "AND",
       "|": "OR", "∨": "OR", "→": "IMP", "⊃": "IMP", "⇒": "IMP",
       "↔": "IFF", "⇔": "IFF", "(": "LP", ")": "RP", ",": "COMMA",
       "⊤": "CONST", "⊥": "CONST"}
_DEUX = {"->": "IMP", "=>": "IMP", "&&": "AND", "||": "OR"}
_TROIS = {"<->": "IFF", "<=>": "IFF"}


def _lexer(texte: str) -> list:
    """Découpe le texte en jetons (type, lexème, position)."""
    jetons, i, n = [], 0, len(texte)
    while i < n:
        c = texte[i]
        if c.isspace():
            i += 1
        elif texte[i:i + 3] in _TROIS:
            jetons.append((_TROIS[texte[i:i + 3]], texte[i:i + 3], i))
            i += 3
        elif texte[i:i + 2] in _DEUX:
            jetons.append((_DEUX[texte[i:i + 2]], texte[i:i + 2], i))
            i += 2
        elif c in _UN:
            jetons.append((_UN[c], c, i))
            i += 1
        elif c.isalnum() or c == "_":
            j = i
            while j < n and (texte[j].isalnum() or texte[j] in "_'"):
                j += 1
            mot = texte[i:j]
            if mot.lower() in _VRAI or mot.lower() in _FAUX:
                jetons.append(("CONST", mot, i))
            else:
                jetons.append(("ID", mot, i))
            i = j
        elif c in "<-=":
            raise ValueError(
                f"Connecteur inconnu «{c}» à la position {i + 1} : "
                "utilisez «->» pour l'implication et «<->» pour l'équivalence.")
        elif c in ":/":
            raise ValueError(
                f"Le symbole «{c}» (position {i + 1}) n'est pas autorisé dans "
                "une formule : il sert à séparer les parties d'un défaut.")
        else:
            raise ValueError(f"Caractère inattendu «{c}» à la position {i + 1}.")
    return jetons

#  Lecture : analyse syntaxique (descente récursive)

class _Parseur:
    def __init__(self, jetons: list):
        self.t = jetons
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def avance(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    # iff := imp ( '<->' imp )*
    def iff(self):
        g = self.imp()
        while self.peek() and self.peek()[0] == "IFF":
            self.avance()
            g = ("iff", g, self.imp())
        return g

    # imp := ou ( '->' imp )?            (associatif à droite)
    def imp(self):
        g = self.ou()
        if self.peek() and self.peek()[0] == "IMP":
            self.avance()
            return ("imp", g, self.imp())
        return g

    def ou(self):
        g = self.et()
        while self.peek() and self.peek()[0] == "OR":
            self.avance()
            g = ("or", g, self.et())
        return g

    def et(self):
        g = self.non()
        while self.peek() and self.peek()[0] == "AND":
            self.avance()
            g = ("and", g, self.non())
        return g

    def non(self):
        if self.peek() and self.peek()[0] == "NOT":
            self.avance()
            return ("not", self.non())
        return self.atome()

    def atome(self):
        tok = self.peek()
        if tok is None:
            raise ValueError("Formule incomplète : il manque une opérande à la fin.")
        ty, val, pos = tok
        if ty == "LP":
            self.avance()
            suivant = self.peek()
            if suivant is not None and suivant[0] == "RP":
                raise ValueError(f"Parenthèses vides à la position {pos + 1}.")
            e = self.iff()
            suivant = self.peek()
            if suivant is None:
                raise ValueError(
                    f"Parenthèse ouvrante «(» à la position {pos + 1} jamais fermée.")
            if suivant[0] != "RP":
                raise ValueError(
                    f"Connecteur manquant avant «{suivant[1]}» "
                    f"à la position {suivant[2] + 1}.")
            self.avance()
            return e
        if ty == "CONST":
            self.avance()
            return ("const", val.lower() in _VRAI)
        if ty == "ID":
            if val[0].isdigit():
                raise ValueError(
                    f"Identifiant invalide «{val}» à la position {pos + 1} : "
                    "il doit commencer par une lettre.")
            self.avance()
            suivant = self.peek()
            if suivant is not None and suivant[0] == "LP":
                self.avance()
                args = self.termes(suivant[2])
                return ("var", f"{val}({','.join(args)})")
            return ("var", val)
        if ty == "RP":
            raise ValueError(
                f"Parenthèse fermante «)» sans ouvrante à la position {pos + 1}.")
        if ty == "COMMA":
            raise ValueError(f"Virgule inattendue à la position {pos + 1}.")
        raise ValueError(
            f"Opérande manquante avant le connecteur «{val}» à la position {pos + 1}.")

    def termes(self, pos_parenthese: int) -> list:
        args = []
        while True:
            args.append(self.terme())
            tok = self.peek()
            if tok is None:
                raise ValueError(
                    f"Parenthèse ouvrante «(» à la position {pos_parenthese + 1} "
                    "jamais fermée.")
            if tok[0] == "COMMA":
                self.avance()
                continue
            if tok[0] == "RP":
                self.avance()
                return args
            raise ValueError(
                f"Symbole inattendu «{tok[1]}» à la position {tok[2] + 1} "
                "dans les arguments d'un prédicat.")

    def terme(self) -> str:
        tok = self.peek()
        if tok is None or tok[0] != "ID":
            ou = "à la fin" if tok is None else f"à la position {tok[2] + 1}"
            raise ValueError(f"Argument de prédicat attendu {ou}.")
        self.avance()
        nom = tok[1]
        suivant = self.peek()
        if suivant is not None and suivant[0] == "LP":
            self.avance()
            return f"{nom}({','.join(self.termes(suivant[2]))})"
        return nom


def lire_formule(texte: str) -> Formule:
    """Convertit un texte en Formule.

    Lève ValueError avec un message clair en français si la syntaxe est
    incorrecte (parenthèse manquante, connecteur inconnu, opérande absente...).
    """
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("La formule est vide.")
    parseur = _Parseur(_lexer(texte))
    arbre = parseur.iff()
    reste = parseur.peek()
    if reste is not None:
        if reste[0] == "RP":
            raise ValueError(
                f"Parenthèse fermante «)» sans ouvrante à la position {reste[2] + 1}.")
        raise ValueError(
            f"Connecteur manquant avant «{reste[1]}» à la position {reste[2] + 1}.")
    return Formule(arbre, texte.strip())


def decouper_virgules(texte: str) -> List[str]:
    """Découpe sur les virgules situées hors parenthèses (P(x,y), q -> r)."""
    morceaux, profondeur, courant = [], 0, []
    for c in texte:
        if c == "(":
            profondeur += 1
        elif c == ")":
            profondeur -= 1
        if c == "," and profondeur == 0:
            morceaux.append("".join(courant).strip())
            courant = []
        else:
            courant.append(c)
    morceaux.append("".join(courant).strip())
    return morceaux