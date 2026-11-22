# -*- coding: utf-8 -*-
"""
defauts.py
==========
Classes `Defaut` et `Theorie`, lecture d'un défaut saisi au clavier,
sauvegarde / chargement JSON.

Un défaut s'écrit :   prérequis : just1, just2 / conséquent
Le prérequis peut être vide (« : x / x »). Les justifications sont séparées
par des virgules (hors parenthèses : P(x,y) reste un seul atome).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

from formules import (Formule, afficher_formule, decouper_virgules,
                      formule_ascii, lire_formule)
from raisonnement import consequence, est_coherent

VRAI = Formule(("const", True), "true")

#  Défaut

@dataclass
class Defaut:
    """Défaut  α : β1, …, βn / γ."""
    prerequis: Optional[Formule]            # None = prérequis vide (⊤)
    justifications: List[Formule]
    consequent: Formule
    texte: str = field(default="", compare=False)

    @property
    def prerequis_effectif(self) -> Formule:
        return self.prerequis if self.prerequis is not None else VRAI

    def __str__(self) -> str:
        pre = afficher_formule(self.prerequis) + " " if self.prerequis else ""
        jus = ", ".join(afficher_formule(j) for j in self.justifications)
        return f"{pre}: {jus} / {afficher_formule(self.consequent)}".replace(
            ":  /", ": /")

    def ascii(self) -> str:
        pre = formule_ascii(self.prerequis) + " " if self.prerequis else ""
        jus = ", ".join(formule_ascii(j) for j in self.justifications)
        return f"{pre}: {jus} / {formule_ascii(self.consequent)}"

    def signature(self) -> tuple:
        return (self.prerequis.arbre if self.prerequis else None,
                tuple(j.arbre for j in self.justifications),
                self.consequent.arbre)

    def type(self) -> str:
        """'normal', 'semi-normal' ou 'général' (classification du cours)."""
        if len(self.justifications) == 1:
            j, c = self.justifications[0], self.consequent
            if consequence([j], c) and consequence([c], j):
                return "normal"
            if consequence([j], c):
                return "semi-normal"
        return "général"


def verifier_defaut(d: Defaut) -> List[str]:
    """Avertissements (liste vide si tout va bien)."""
    avertissements = []
    for j in d.justifications:
        if not est_coherent([j]):
            avertissements.append(
                f"La justification « {afficher_formule(j)} » est incohérente : "
                "ce défaut ne sera jamais applicable.")
    if not est_coherent([d.consequent]):
        avertissements.append(
            f"Le conséquent « {afficher_formule(d.consequent)} » est incohérent : "
            "appliquer ce défaut rendrait l'extension incohérente.")
    return avertissements


def _lire_partie(nom: str, texte: str) -> Formule:
    try:
        return lire_formule(texte)
    except ValueError as e:
        raise ValueError(f"{nom} : {e}") from None


def construire_defaut(prerequis: str, justifications: str, consequent: str) -> Defaut:
    """Construit un défaut à partir des trois champs de saisie."""
    pre = _lire_partie("Prérequis", prerequis) if prerequis.strip() else None
    justs: List[Formule] = []
    if justifications.strip():
        for i, morceau in enumerate(decouper_virgules(justifications), start=1):
            if not morceau:
                raise ValueError(
                    f"Justification n°{i} vide (virgule en trop ?).")
            justs.append(_lire_partie(f"Justification n°{i}", morceau))
    if not consequent.strip():
        raise ValueError("Conséquent : le conséquent est obligatoire.")
    cons = _lire_partie("Conséquent", consequent)
    d = Defaut(pre, justs, cons)
    d.texte = d.ascii()
    return d


def lire_defaut(texte: str) -> Defaut:
    """Lit un défaut écrit « prérequis : just1, just2 / conséquent ».

    Lève ValueError si « : » ou « / » manque, est en double, ou si une partie
    n'est pas une formule correcte.
    """
    if texte.count(":") == 0:
        raise ValueError("Le défaut doit contenir un « : » "
                         "(prérequis : justifications / conséquent).")
    if texte.count(":") > 1:
        raise ValueError("Le défaut contient plusieurs « : » ; un seul est permis.")
    if texte.count("/") == 0:
        raise ValueError("Le défaut doit contenir un « / » "
                         "(prérequis : justifications / conséquent).")
    if texte.count("/") > 1:
        raise ValueError("Le défaut contient plusieurs « / » ; un seul est permis.")
    if texte.index(":") > texte.index("/"):
        raise ValueError("Le « : » doit précéder le « / ».")
    pre, reste = texte.split(":")
    justs, cons = reste.split("/")
    return construire_defaut(pre, justs, cons)

#  Théorie

class Theorie:
    """Théorie des défauts T = (W, D)."""

    FORMAT = "logique-des-defauts"

    def __init__(self, nom: str = "Sans titre") -> None:
        self.nom = nom
        self.monde: List[Formule] = []
        self.defauts: List[Defaut] = []
        self.donnees_extensions: Optional[dict] = None   # contenu brut relu d'un fichier

    # modification 
    def ajouter_formule(self, f: Formule) -> bool:
        """Ajoute f à W ; False si une formule identique y figure déjà."""
        if f in self.monde:
            return False
        self.monde.append(f)
        return True

    def ajouter_defaut(self, d: Defaut) -> bool:
        if any(d.signature() == x.signature() for x in self.defauts):
            return False
        self.defauts.append(d)
        return True

    def supprimer_formule(self, i: int) -> None:
        del self.monde[i]

    def supprimer_defaut(self, i: int) -> None:
        del self.defauts[i]

    def vider(self) -> None:
        self.monde.clear()
        self.defauts.clear()

    def copie(self) -> "Theorie":
        t = Theorie(self.nom)
        t.monde = list(self.monde)
        t.defauts = list(self.defauts)
        return t

    def signature(self) -> tuple:
        return (tuple(f.arbre for f in self.monde),
                tuple(d.signature() for d in self.defauts))

    # sauvegarde / chargement
    def vers_dict(self) -> dict:
        return {
            "format": self.FORMAT,
            "version": 1,
            "nom": self.nom,
            "monde": [formule_ascii(f) for f in self.monde],
            "defauts": [{
                "prerequis": formule_ascii(d.prerequis) if d.prerequis else "",
                "justifications": [formule_ascii(j) for j in d.justifications],
                "consequent": formule_ascii(d.consequent),
            } for d in self.defauts],
        }

    @classmethod
    def depuis_dict(cls, data: dict) -> "Theorie":
        if not isinstance(data, dict) or "monde" not in data or "defauts" not in data:
            raise ValueError("Fichier invalide : clés « monde » et « defauts » attendues.")
        t = cls(str(data.get("nom", "Sans titre")))
        for i, txt in enumerate(data["monde"], start=1):
            try:
                t.ajouter_formule(lire_formule(str(txt)))
            except ValueError as e:
                raise ValueError(f"Formule n°{i} de W (« {txt} ») : {e}") from None
        for i, dd in enumerate(data["defauts"], start=1):
            try:
                t.ajouter_defaut(construire_defaut(
                    str(dd.get("prerequis", "")),
                    ", ".join(str(j) for j in dd.get("justifications", [])),
                    str(dd.get("consequent", ""))))
            except (ValueError, AttributeError) as e:
                raise ValueError(f"Défaut n°{i} : {e}") from None
        if "extensions" in data:
            t.donnees_extensions = data
        return t

    def sauvegarder(self, chemin: str, supplement: Optional[dict] = None) -> None:
        """Enregistre en JSON. `supplement` (ex. extensions calculées) est fusionné."""
        contenu = self.vers_dict()
        if supplement:
            contenu.update(supplement)
        with open(chemin, "w", encoding="utf-8") as fh:
            json.dump(contenu, fh, ensure_ascii=False, indent=2)

    @classmethod
    def charger(cls, chemin: str) -> "Theorie":
        try:
            with open(chemin, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as e:
            raise ValueError(f"Fichier JSON illisible : {e}") from None
        return cls.depuis_dict(data)