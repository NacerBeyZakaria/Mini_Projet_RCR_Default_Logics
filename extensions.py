# -*- coding: utf-8 -*-
"""
extensions.py
=============
Calcul des extensions d'une théorie des défauts (W, D) et conséquences
sceptiques / crédules.

Algorithme (cours, « Computing extensions in practice »)
--------------------------------------------------------
1. E ← Th(W)
2. Choisir un défaut d non encore appliqué, applicable (prérequis α ∈ E) et
   non bloqué (aucun ¬βi ∈ E) ; alors E ← Th(E ∪ {γ}).
3. Répéter 2 tant qu'un défaut peut être appliqué.
4. Vérification finale : chaque défaut appliqué ne doit pas être bloqué par
   le E final (une conclusion tardive peut réfuter une justification utilisée
   plus tôt : le processus n'est alors pas une extension).
5. Recommencer avec tous les ordres de choix → toutes les extensions.

Au lieu d'énumérer les n! permutations, on explore les ENSEMBLES de défauts
appliqués (E ne dépend que de cet ensemble) : chaque ensemble n'est visité
qu'une fois, ce qui donne au plus 2^n états.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from defauts import Defaut, Theorie
from formules import (Formule, depuis_arbre, formule_ascii, lire_formule, negation,
                      variables)
from raisonnement import consequence, est_coherent


class CalculTropLong(RuntimeError):
    """Levée quand l'exploration dépasse la limite d'états autorisée."""


@dataclass
class Extension:
    base: List[Formule]                      # In : W + conséquents appliqués
    appliques: List[Defaut]                  # défauts appliqués, dans l'ordre
    litteraux: List[Formule]                 # littéraux déduits (p ou ¬p)
    inconsistante: bool
    non_appliques: List[Tuple[Defaut, str]] = field(default_factory=list)
    # déductions classiques explicites : (règle, implication, prémisse, conclusion)
    deductions: List[Tuple[str, Formule, Formule, Formule]] = field(default_factory=list)

    @property
    def base_etendue(self) -> List[Formule]:
        """In + les conclusions des déductions classiques (pour l'affichage de Th(...))."""
        res = list(self.base)
        for _, _, _, concl in self.deductions:
            if concl not in res:
                res.append(concl)
        return res

    def contient(self, phi: Formule) -> bool:
        """φ ∈ E  (E = Th(In))."""
        return consequence(self.base, phi)


#  Applicabilité

def prerequis_derivable(base: List[Formule], d: Defaut) -> bool:
    """α ∈ Th(base) ?  (un prérequis vide est toujours dérivable)."""
    return d.prerequis is None or consequence(base, d.prerequis)


def justification_bloquante(base: List[Formule], d: Defaut) -> Optional[Formule]:
    """Première justification βi telle que ¬βi ∈ Th(base), sinon None."""
    for j in d.justifications:
        if consequence(base, negation(j)):
            return j
    return None


def est_applicable(base: List[Formule], d: Defaut) -> bool:
    """d est applicable : prérequis dérivable ET aucune justification bloquée."""
    return prerequis_derivable(base, d) and justification_bloquante(base, d) is None

#  Extensions

def calculer_deductions(base: List[Formule]) -> List[Tuple[str, Formule, Formule, Formule]]:
    """Déductions classiques portant sur les implications de la base.

    Pour chaque implication a → b de la base :
      * modus ponens : si a est déductible, on en tire b ;
      * contraposée + modus ponens : si ¬b est déductible, on en tire ¬a
        (a → b équivaut à ¬b → ¬a).
    Seules les conclusions qui ne figurent pas déjà telles quelles dans la base
    sont retournées sous la forme (règle, implication, prémisse, conclusion).
    """
    res = []
    for imp in base:
        if imp.arbre[0] != "imp":
            continue
        a, b = depuis_arbre(imp.arbre[1]), depuis_arbre(imp.arbre[2])
        if a == b:
            continue
        if b not in base and consequence(base, a):
            res.append(("modus ponens", imp, a, b))
        na, nb = negation(a), negation(b)
        if na not in base and consequence(base, nb):
            res.append(("contraposée + modus ponens", imp, nb, na))
    return res


def _litteraux(base: List[Formule], atomes: List[str]) -> List[Formule]:
    res = []
    for a in atomes:
        atome = lire_formule(a)
        if consequence(base, atome):
            res.append(atome)
        elif consequence(base, negation(atome)):
            res.append(negation(atome))
    return res


def _construire(theorie: Theorie, ordre: Tuple[int, ...], atomes: List[str]) -> Extension:
    base: List[Formule] = list(theorie.monde)
    appliques = [theorie.defauts[i] for i in ordre]
    for d in appliques:
        if d.consequent not in base:
            base.append(d.consequent)
    inconsistante = not est_coherent(base)
    non_appliques = []
    for i, d in enumerate(theorie.defauts):
        if i in ordre:
            continue
        if not prerequis_derivable(base, d):
            raison = f"prérequis « {d.prerequis} » non dérivable"
        else:
            j = justification_bloquante(base, d)
            raison = (f"bloqué : ¬({j}) est dérivable" if j is not None
                      else "non appliqué")
        non_appliques.append((d, raison))
    return Extension(base, appliques,
                     [] if inconsistante else _litteraux(base, atomes),
                     inconsistante, non_appliques,
                     [] if inconsistante else calculer_deductions(base))


def _equivalentes(a: List[Formule], b: List[Formule]) -> bool:
    """Th(a) = Th(b) ?"""
    return (all(consequence(a, f) for f in b)
            and all(consequence(b, f) for f in a))


def calculer_extensions(theorie: Theorie, max_etats: int = 200_000) -> List[Extension]:
    """Retourne toutes les extensions de la théorie (liste vide s'il n'y en a pas).

    Lève CalculTropLong si plus de `max_etats` ensembles de défauts sont visités.
    """
    D = theorie.defauts
    n = len(D)
    atomes = variables(list(theorie.monde)
                       + [f for d in D for f in
                          ([d.prerequis] if d.prerequis else [])
                          + d.justifications + [d.consequent]])
    visites = set()
    candidats: List[Tuple[int, ...]] = []
    pile: List[Tuple[int, ...]] = [()]

    while pile:
        ordre = pile.pop()
        cle = frozenset(ordre)
        if cle in visites:
            continue
        
        visites.add(cle)
        if len(visites) > max_etats:
            raise CalculTropLong(
                f"Plus de {max_etats} états explorés : théorie trop grande "
                "pour une énumération exhaustive.")
        base = list(theorie.monde) + [D[i].consequent for i in ordre]
        applicables = [i for i in range(n)
                       if i not in cle and est_applicable(base, D[i])]
        if applicables:
            for i in reversed(applicables):          # d1 d'abord (ordre naturel)
                pile.append(ordre + (i,))
        else:
            # Étape 4 : aucun défaut appliqué ne doit être bloqué par E final
            if all(justification_bloquante(base, D[i]) is None for i in ordre):
                candidats.append(ordre)

    extensions: List[Extension] = []
    for ordre in candidats:
        ext = _construire(theorie, ordre, atomes)
        if not any(_equivalentes(ext.base, e.base) for e in extensions):
            extensions.append(ext)
    return extensions


# alias portant le nom attendu par le sujet
extensions = calculer_extensions

#  Conséquences sceptique / crédule

@dataclass
class Execution:
    """Un ordre d'application des défauts et son issue (pour l'affichage)."""
    ordre: Tuple[int, ...]          # indices (0-based) des défauts, dans l'ordre d'application
    extension: Optional[int]        # indice de l'extension obtenue, None si rejeté
    raison: str = ""                # motif du rejet


def explorer_ordres(theorie: Theorie, exts: List[Extension],
                    max_executions: int = 2000) -> Tuple[List[Execution], bool]:
    """Énumère TOUS les ordres d'application (arbre de choix du cours).

    Chaque exécution applique des défauts un par un jusqu'à ce qu'aucun ne
    soit applicable, puis fait la vérification finale. Retourne la liste des
    exécutions et un booléen « tronqué » si la limite a été atteinte.
    """
    D = theorie.defauts
    n = len(D)
    runs: List[Execution] = []
    etat = {"tronque": False}

    def rec(ordre: Tuple[int, ...]) -> None:
        if len(runs) >= max_executions:
            etat["tronque"] = True
            return
        base = list(theorie.monde) + [D[i].consequent for i in ordre]
        applicables = [i for i in range(n) if i not in ordre and est_applicable(base, D[i])]
        if applicables:
            for i in applicables:
                rec(ordre + (i,))
            return
        for i in ordre:                                   # vérification finale
            j = justification_bloquante(base, D[i])
            if j is not None:
                runs.append(Execution(
                    ordre, None,
                    f"la justification « {j} » de d{i + 1} est réfutée par la conclusion finale"))
                return
        k = next((k for k, x in enumerate(exts) if _equivalentes(base, x.base)), None)
        runs.append(Execution(ordre, k))

    rec(())
    return runs, etat["tronque"]


def extensions_vers_dict(theorie: Theorie, exts: List[Extension],
                         runs: Optional[List[Execution]] = None, tronque: bool = False) -> dict:
    """Représentation JSON des extensions (défauts désignés par leur indice dans D)."""
    index = {d.signature(): i for i, d in enumerate(theorie.defauts)}
    return {
        "extensions": [{
            "base": [formule_ascii(f) for f in e.base],
            "appliques": [index[d.signature()] for d in e.appliques],
            "litteraux": [formule_ascii(f) for f in e.litteraux],
            "inconsistante": e.inconsistante,
            "non_appliques": [{"defaut": index[d.signature()], "raison": r}
                              for d, r in e.non_appliques],
        } for e in exts],
        "ordres": [{"ordre": list(r.ordre), "extension": r.extension, "raison": r.raison}
                   for r in (runs or [])],
        "ordres_tronques": bool(tronque),
    }


def extensions_depuis_dict(theorie: Theorie, data: dict) -> Tuple[List[Extension], List[Execution], bool]:
    """Reconstruit (extensions, exécutions, tronqué) depuis extensions_vers_dict."""
    D = theorie.defauts

    def indice(i) -> int:
        if not isinstance(i, int) or not 0 <= i < len(D):
            raise ValueError(f"indice de défaut invalide : {i!r}")
        return i

    def defaut(i) -> Defaut:
        return D[indice(i)]

    try:
        exts = [Extension(
            base=[lire_formule(f) for f in x["base"]],
            appliques=[defaut(i) for i in x["appliques"]],
            litteraux=[lire_formule(f) for f in x["litteraux"]],
            inconsistante=bool(x["inconsistante"]),
            non_appliques=[(defaut(n["defaut"]), str(n["raison"])) for n in x["non_appliques"]],
        ) for x in data["extensions"]]
        for x in exts:
            if not x.inconsistante:
                x.deductions = calculer_deductions(x.base)
        runs = [Execution(tuple(indice(i) for i in r["ordre"]),
                          r["extension"], str(r.get("raison", "")))
                for r in data.get("ordres", [])]
    except (KeyError, TypeError) as err:
        raise ValueError(f"section « extensions » invalide ({err})") from None
    return exts, runs, bool(data.get("ordres_tronques", False))


@dataclass
class Verdict:
    mode: str                  # 'sceptique' | 'credule'
    phi: Formule
    ok: bool
    contenant: List[int]       # indices (0-based) des extensions contenant φ
    total: int                 # nombre d'extensions
    niveau: Optional[int]      # 1..4 (hiérarchie du cours) ; None si aucune extension
    vacueux: bool = False      # sceptique « vrai » faute d'extension


def _niveau(theorie: Theorie, exts: List[Extension], phi: Formule,
            contenant: List[int]) -> Optional[int]:
    if consequence(theorie.monde, phi):
        return 1                       # certaine : φ ∈ Th(W)
    if not exts:
        return None
    if len(contenant) == len(exts):
        return 2                       # dans toutes les extensions
    if contenant:
        return 3                       # dans certaines extensions
    return 4                           # dans aucune


def _verdict(mode: str, theorie: Theorie, exts: List[Extension],
             phi: Formule) -> Verdict:
    contenant = [i for i, e in enumerate(exts) if e.contient(phi)]
    niveau = _niveau(theorie, exts, phi, contenant)
    if mode == "sceptique":
        ok = len(contenant) == len(exts)
        return Verdict(mode, phi, ok, contenant, len(exts), niveau,
                       vacueux=(len(exts) == 0))
    return Verdict(mode, phi, bool(contenant), contenant, len(exts), niveau)


def consequence_sceptique(theorie: Theorie, exts: List[Extension], phi: Formule) -> Verdict:
    """φ appartient à TOUTES les extensions (vrai à vide s'il n'y en a aucune)."""
    return _verdict("sceptique", theorie, exts, phi)


def consequence_credule(theorie: Theorie, exts: List[Extension], phi: Formule) -> Verdict:
    """φ appartient à AU MOINS UNE extension."""
    return _verdict("credule", theorie, exts, phi)