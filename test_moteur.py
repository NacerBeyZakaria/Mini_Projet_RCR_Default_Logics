# -*- coding: utf-8 -*-
"""Jeu de tests du moteur logique (sans interface).  Lancer :  python test_moteur.py"""
import os
import tempfile
import unittest

from defauts import Theorie, lire_defaut, verifier_defaut
from exemples import EXEMPLES, construire
from extensions import (calculer_deductions, calculer_extensions, explorer_ordres, extensions_depuis_dict,
                        extensions_vers_dict, consequence_credule,
                        consequence_sceptique)
from formules import afficher_formule, lire_formule, variables
from raisonnement import (consequence, equivalentes, est_coherent,
                          sous_ensemble_incoherent)


def F(t):
    return lire_formule(t)


class TestFormules(unittest.TestCase):
    def test_affichage(self):
        self.assertEqual(afficher_formule(F("p -> ~v")), "p → ¬v")
        self.assertEqual(afficher_formule(F("~(a & b) <-> c | d")), "¬(a ∧ b) ↔ c ∨ d")
        self.assertEqual(afficher_formule(F("a -> b -> c")), "a → b → c")
        self.assertEqual(afficher_formule(F("(a -> b) -> c")), "(a → b) → c")

    def test_unicode_et_constantes(self):
        self.assertEqual(F("¬p ∧ q").arbre, F("~p & q").arbre)
        self.assertEqual(F("Vrai").arbre, ("const", True))
        self.assertEqual(F("FALSE").arbre, ("const", False))

    def test_predicats(self):
        self.assertEqual(variables([F("P(x, y) & Q")]), ["P(x,y)", "Q"])

    def test_erreurs(self):
        for mauvais in ["", "p &", "(p & q", "p & q)", "p q", "p $ q", "p - q",
                        "& p", "P()", "()", "1p", "p : q"]:
            with self.assertRaises(ValueError, msg=mauvais):
                F(mauvais)


class TestRaisonnement(unittest.TestCase):
    def test_coherence(self):
        self.assertTrue(est_coherent([F("p"), F("p -> q")]))
        self.assertFalse(est_coherent([F("p"), F("~p")]))
        self.assertTrue(est_coherent([]))

    def test_consequence(self):
        self.assertTrue(consequence([F("p"), F("p -> q")], F("q")))
        self.assertFalse(consequence([F("p")], F("q")))
        self.assertTrue(consequence([F("p"), F("~p")], F("zzz")))
        self.assertTrue(consequence([], F("p | ~p")))

    def test_equivalence(self):
        self.assertTrue(equivalentes(F("p -> q"), F("~p | q")))
        self.assertTrue(equivalentes(F("p <-> q"), F("(p -> q) & (q -> p)")))

    def test_sous_ensemble_incoherent(self):
        W = [F("a"), F("p"), F("p -> q"), F("~q"), F("b")]
        self.assertEqual(sorted(sous_ensemble_incoherent(W)), [1, 2, 3])
        self.assertEqual(sous_ensemble_incoherent([F("a")]), [])


class TestDefauts(unittest.TestCase):
    def test_lecture(self):
        d = lire_defaut("Oiseau(x) : Vole(x), ~Mort(x) / Vole(x)")
        self.assertEqual(len(d.justifications), 2)
        self.assertEqual(lire_defaut(": x / x").prerequis, None)

    def test_erreurs(self):
        for mauvais in ["a b", "a : b", "a / b", "a / b : c", "a : b / ", "a : b : c / d",
                        "a : b, / c", "a : (b / c"]:
            with self.assertRaises(ValueError, msg=mauvais):
                lire_defaut(mauvais)

    def test_types(self):
        self.assertEqual(lire_defaut("a : b / b").type(), "normal")
        self.assertEqual(lire_defaut("a : b & ~c / b").type(), "semi-normal")
        self.assertEqual(lire_defaut(": A / ~A").type(), "général")

    def test_avertissement(self):
        self.assertTrue(verifier_defaut(lire_defaut("a : x & ~x / b")))
        self.assertFalse(verifier_defaut(lire_defaut("a : x / b")))

    def test_json(self):
        t = construire("Diamant de Nixon")
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "t.json")
            t.sauvegarder(chemin)
            t2 = Theorie.charger(chemin)
        self.assertEqual(t.signature(), t2.signature())


def lits(ext):
    return sorted(afficher_formule(x) for x in ext.litteraux)


class TestExtensions(unittest.TestCase):
    def test_enonce(self):
        exts = calculer_extensions(construire("Exemple de l'énoncé (o, p, v)"))
        self.assertEqual(len(exts), 1)
        self.assertEqual(lits(exts[0]), sorted(["o", "v", "¬p"]))

    def test_tweety(self):
        exts = calculer_extensions(construire("Tweety est un oiseau"))
        self.assertEqual(len(exts), 1)
        self.assertTrue(exts[0].contient(F("Vole(tweety)")))

    def test_pingouin(self):
        t = construire("Tweety est un pingouin")
        exts = calculer_extensions(t)
        self.assertEqual(len(exts), 1)
        self.assertTrue(exts[0].contient(F("~Vole(tweety)")))
        self.assertEqual(len(exts[0].appliques), 0)

    def test_semi_normal(self):
        exts = calculer_extensions(construire("Tweety et Polly (semi-normal)"))
        self.assertEqual(len(exts), 1)
        self.assertTrue(exts[0].contient(F("Vole(polly)")))
        self.assertFalse(exts[0].contient(F("Vole(tweety)")))

    def test_deux_extensions(self):
        t = construire("Deux extensions")
        exts = calculer_extensions(t)
        self.assertEqual(len(exts), 2)
        self.assertTrue(exts[0].contient(F("C")))
        self.assertTrue(exts[1].contient(F("~B")))
        self.assertTrue(consequence_sceptique(t, exts, F("A")).ok)
        self.assertFalse(consequence_sceptique(t, exts, F("C")).ok)
        self.assertTrue(consequence_credule(t, exts, F("C")).ok)
        self.assertTrue(consequence_credule(t, exts, F("C | ~B")).ok)
        self.assertTrue(consequence_sceptique(t, exts, F("C | ~B")).ok)
        self.assertFalse(consequence_credule(t, exts, F("B")).ok)

    def test_nixon(self):
        t = construire("Diamant de Nixon")
        exts = calculer_extensions(t)
        self.assertEqual(len(exts), 2)
        self.assertFalse(consequence_sceptique(t, exts, F("Pacifiste(nixon)")).ok)
        self.assertFalse(consequence_sceptique(t, exts, F("~Pacifiste(nixon)")).ok)
        self.assertTrue(consequence_credule(t, exts, F("Pacifiste(nixon)")).ok)
        self.assertTrue(consequence_credule(t, exts, F("~Pacifiste(nixon)")).ok)
        self.assertFalse(consequence_credule(
            t, exts, F("Pacifiste(nixon) & ~Pacifiste(nixon)")).ok)

    def test_aucune_extension(self):
        t = construire("Aucune extension")
        exts = calculer_extensions(t)
        self.assertEqual(exts, [])
        self.assertTrue(consequence_sceptique(t, exts, F("A")).vacueux)
        self.assertFalse(consequence_credule(t, exts, F("A")).ok)

    def test_verification_finale(self):
        exts = calculer_extensions(construire("Vérification finale (défauts généraux)"))
        self.assertEqual(len(exts), 1)
        self.assertTrue(exts[0].contient(F("~A")))
        self.assertFalse(exts[0].contient(F("B")))

    def test_monde_incoherent(self):
        t = Theorie()
        t.ajouter_formule(F("p"))
        t.ajouter_formule(F("~p"))
        t.ajouter_defaut(lire_defaut(": q / q"))
        exts = calculer_extensions(t)
        self.assertEqual(len(exts), 1)
        self.assertTrue(exts[0].inconsistante)

    def test_theorie_normale_a_toujours_une_extension(self):
        t = Theorie()
        for d in ["a : b / b", "b : ~a / ~a", ": c / c", "c : ~c / ~c"]:
            t.ajouter_defaut(lire_defaut(d))
        self.assertGreaterEqual(len(calculer_extensions(t)), 1)

    def test_niveaux(self):
        t = construire("Deux extensions")
        exts = calculer_extensions(t)
        self.assertEqual(consequence_sceptique(t, exts, F("A")).niveau, 1)
        self.assertEqual(consequence_sceptique(t, exts, F("C | ~B")).niveau, 2)
        self.assertEqual(consequence_credule(t, exts, F("C")).niveau, 3)
        self.assertEqual(consequence_credule(t, exts, F("B")).niveau, 4)

    def test_ordres_explores(self):
        t = construire("Deux extensions")
        exts = calculer_extensions(t)
        runs, tronque = explorer_ordres(t, exts)
        self.assertFalse(tronque)
        self.assertEqual({r.ordre: r.extension for r in runs}, {(0,): 0, (1,): 1})

    def test_ordres_rejetes(self):
        t = construire("Vérification finale (défauts généraux)")
        exts = calculer_extensions(t)
        runs, _ = explorer_ordres(t, exts)
        res = {r.ordre: r.extension for r in runs}
        self.assertIsNone(res[(0, 1)])        # d1 puis d2 : rejeté
        self.assertEqual(res[(1,)], 0)        # d2 puis d1 bloqué : extension

    def test_sauvegarde_des_extensions(self):
        for nom in EXEMPLES:
            th = construire(nom)
            exts = calculer_extensions(th)
            runs, tr = explorer_ordres(th, exts)
            with tempfile.TemporaryDirectory() as dossier:
                chemin = os.path.join(dossier, "t.json")
                th.sauvegarder(chemin, extensions_vers_dict(th, exts, runs, tr))
                th2 = Theorie.charger(chemin)
            self.assertEqual(th.signature(), th2.signature())
            exts2, runs2, tr2 = extensions_depuis_dict(th2, th2.donnees_extensions)
            self.assertEqual(len(exts), len(exts2), nom)
            for a, b in zip(exts, exts2):
                self.assertEqual([f.arbre for f in a.base], [f.arbre for f in b.base])
                self.assertEqual(lits(a), lits(b))
                self.assertEqual([x.signature() for x in a.appliques],
                                 [x.signature() for x in b.appliques])
            self.assertEqual([(r.ordre, r.extension) for r in runs],
                             [(r.ordre, r.extension) for r in runs2])

    def test_fichier_sans_extensions(self):
        th = construire("Nixon" if "Nixon" in EXEMPLES else "Diamant de Nixon")
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "t.json")
            th.sauvegarder(chemin)
            self.assertIsNone(Theorie.charger(chemin).donnees_extensions)

    def test_deductions_enonce(self):
        exts = calculer_extensions(construire("Exemple de l'énoncé (o, p, v)"))
        d = [(r, afficher_formule(i), afficher_formule(p), afficher_formule(c))
             for r, i, p, c in exts[0].deductions]
        # p -> ~v et v (conclusion du défaut)  =>  ¬p
        self.assertIn(("contraposée + modus ponens", "p → ¬v", "v", "¬p"), d)

    def test_base_etendue_contient_les_deductions(self):
        th = Theorie()
        for f in ["Q -> ~R", "R"]:
            th.ajouter_formule(F(f))
        th.ajouter_defaut(lire_defaut("R : C / C"))
        ext = calculer_extensions(th)[0]
        base = [afficher_formule(f) for f in ext.base_etendue]
        self.assertEqual(base, ["Q → ¬R", "R", "C", "¬Q"])
        self.assertEqual(len(ext.base), 3)          # In inchangée

    def test_deductions_modus_ponens_en_chaine(self):
        base = [F("p"), F("p -> q"), F("q -> r")]
        d = {(r, afficher_formule(c)) for r, _, _, c in calculer_deductions(base)}
        self.assertEqual(d, {("modus ponens", "q"), ("modus ponens", "r")})

    def test_deductions_contraposee(self):
        base = [F("a -> b"), F("~b")]
        d = calculer_deductions(base)
        self.assertEqual(len(d), 1)
        self.assertEqual(afficher_formule(d[0][3]), "¬a")
        self.assertEqual(calculer_deductions([F("a -> b"), F("b")]), [])  # rien de nouveau

    def test_tous_les_exemples_se_calculent(self):
        for nom in EXEMPLES:
            calculer_extensions(construire(nom))


if __name__ == "__main__":
    unittest.main(verbosity=2)