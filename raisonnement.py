# -*- coding: utf-8 -*-
"""
raisonnement.py
===============
Raisonnement classique (logique propositionnelle) :

    * cohérence d'un ensemble de formules,
    * conséquence logique  Γ ⊨ φ,
    * recherche d'un sous-ensemble minimal incohérent.

Méthode : encodage de Tseitin (formule -> clauses CNF de taille linéaire)
puis algorithme DPLL (propagation unitaire + séparation). Aucune dépendance
externe. Les prédicats (P(x)) sont des atomes propositionnels.
"""
from __future__ import annotations

from typing import Dict, Iterable, List

from formules import Formule, negation

#  Encodage de Tseitin

class _Encodeur:
    def __init__(self) -> None:
        self.n = 0
        self.atomes: Dict[str, int] = {}
        self.memo: Dict[tuple, int] = {}
        self.clauses: List[List[int]] = []
        self._vrai = None

    def _nouveau(self) -> int:
        self.n += 1
        return self.n

    def lit(self, a: tuple) -> int:
        """Retourne le littéral (entier signé) représentant le sous-arbre `a`."""
        if a in self.memo:
            return self.memo[a]
        k = a[0]
        if k == "var":
            if a[1] not in self.atomes:
                self.atomes[a[1]] = self._nouveau()
            res = self.atomes[a[1]]
        elif k == "const":
            if self._vrai is None:
                self._vrai = self._nouveau()
                self.clauses.append([self._vrai])
            res = self._vrai if a[1] else -self._vrai
        elif k == "not":
            res = -self.lit(a[1])
        else:
            x, y = self.lit(a[1]), self.lit(a[2])
            v = self._nouveau()
            c = self.clauses
            if k == "and":
                c += [[-v, x], [-v, y], [v, -x, -y]]
            elif k == "or":
                c += [[-v, x, y], [v, -x], [v, -y]]
            elif k == "imp":
                c += [[-v, -x, y], [v, x], [v, -y]]
            else:  # iff
                c += [[-v, -x, y], [-v, x, -y], [v, x, y], [v, -x, -y]]
            res = v
        self.memo[a] = res
        return res

#  DPLL

def _affecter(clauses: List[List[int]], lit: int):
    """Simplifie les clauses sous l'hypothèse `lit` ; None si clause vide."""
    nouvelles = []
    for c in clauses:
        if lit in c:
            continue
        if -lit in c:
            c2 = [x for x in c if x != -lit]
            if not c2:
                return None
            nouvelles.append(c2)
        else:
            nouvelles.append(c)
    return nouvelles


def _dpll(clauses: List[List[int]]) -> bool:
    while True:                       # propagation unitaire
        unitaire = next((c[0] for c in clauses if len(c) == 1), None)
        if unitaire is None:
            break
        clauses = _affecter(clauses, unitaire)
        if clauses is None:
            return False
    if not clauses:
        return True
    choix = clauses[0][0]
    for lit in (choix, -choix):
        reste = _affecter(clauses, lit)
        if reste is not None and _dpll(reste):
            return True
    return False


def _satisfiable(arbres: Iterable[tuple]) -> bool:
    enc = _Encodeur()
    for a in arbres:
        enc.clauses.append([enc.lit(a)])
    return _dpll(enc.clauses)

#  API publique

_CACHE: Dict[tuple, bool] = {}


def est_coherent(formules: Iterable[Formule]) -> bool:
    """Vrai si l'ensemble de formules admet un modèle (ensemble vide : cohérent)."""
    return _satisfiable([f.arbre for f in formules])


def consequence(base: Iterable[Formule], phi: Formule) -> bool:
    """Vrai si  base ⊨ phi  (une base incohérente a pour conséquence tout)."""
    cle = (frozenset(f.arbre for f in base), phi.arbre)
    if cle not in _CACHE:
        if len(_CACHE) > 300_000:
            _CACHE.clear()
        _CACHE[cle] = not _satisfiable(list(cle[0]) + [negation(phi).arbre])
    return _CACHE[cle]


def equivalentes(a: Formule, b: Formule) -> bool:
    """Vrai si a ⊨ b et b ⊨ a."""
    return consequence([a], b) and consequence([b], a)


def sous_ensemble_incoherent(formules: List[Formule]) -> List[int]:
    """Indices d'un sous-ensemble MINIMAL incohérent (liste vide si cohérent).

    Méthode par suppression : on retire une à une les formules dont l'absence
    laisse l'ensemble incohérent ; ce qui reste est minimal.
    """
    formules = list(formules)
    if est_coherent(formules):
        return []
    garde = list(range(len(formules)))
    for i in range(len(formules)):
        essai = [j for j in garde if j != i]
        if not est_coherent(formules[j] for j in essai):
            garde = essai
    return garde