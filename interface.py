# -*- coding: utf-8 -*-
"""
interface.py
============
Interface graphique (PyQt6) de l'application « Logique des défauts ».

RÈGLE DU SUJET : l'interface ne fait AUCUN calcul logique. Elle lit ce que
l'utilisateur saisit, appelle les fonctions des modules (formules, defauts,
raisonnement, extensions) et affiche leurs résultats.

Fonctionnalités d'ergonomie :
    * thème clair / sombre (mémorisé), palette de symboles ¬ ∧ ∨ → ↔
    * validation et aperçu EN DIRECT de chaque champ (erreur précise en rouge)
    * double-clic (ou menu contextuel) pour modifier un élément, Échap annule
    * calcul des extensions dans un thread (l'interface ne se fige pas)
    * résultats sous forme de cartes : base In, littéraux, défauts appliqués,
      défauts non appliqués (avec la raison), niveau dans la hiérarchie du cours
    * raccourcis : Ctrl+N / Ctrl+O / Ctrl+S / Ctrl+Maj+S / F5 / Suppr
"""
from __future__ import annotations

import os
from string import Template
from typing import List, Optional

from PyQt6.QtCore import (QPoint, QRect, QRectF, QSettings, QSize, Qt, QThread,
                          pyqtSignal)
from PyQt6.QtGui import (QColor, QFont, QFontMetrics, QGuiApplication,
                         QKeySequence, QPainter, QPen, QShortcut)
from PyQt6.QtWidgets import (QApplication, QFileDialog, QFrame, QGridLayout,
                             QHBoxLayout, QLabel, QLayout, QLineEdit,
                             QListWidget, QListWidgetItem, QMainWindow, QMenu,
                             QMessageBox, QProgressBar, QPushButton,
                             QScrollArea, QSizePolicy, QSplitter, QTabWidget, QStyle,
                             QStyledItemDelegate, QToolButton, QVBoxLayout,
                             QWidget)

from defauts import Defaut, Theorie, construire_defaut, verifier_defaut
from exemples import EXEMPLES
from exemples import construire as construire_exemple
from extensions import (CalculTropLong, Extension, Verdict, calculer_extensions,
                        explorer_ordres, extensions_depuis_dict, extensions_vers_dict,
                        consequence_credule, consequence_sceptique)
from formules import afficher_formule, decouper_virgules, lire_formule
from raisonnement import est_coherent, sous_ensemble_incoherent

#  Thèmes

FONT_UI = '"Segoe UI","Inter","SF Pro Text","Helvetica Neue","Noto Sans","Ubuntu","DejaVu Sans",sans-serif'
FONT_MONO = '"JetBrains Mono","Cascadia Code","Consolas","Menlo","DejaVu Sans Mono",monospace'
MONO_FAMILIES = ["JetBrains Mono", "Cascadia Code", "Consolas", "Menlo", "DejaVu Sans Mono", "monospace"]

CLAIR = dict(
    bg="#F4F5FA", card="#FFFFFF", border="#E2E5EF", text="#1E2235", muted="#6A7088",
    input="#FFFFFF", btn="#FFFFFF", btn_hover="#EEF0F8", primary="#4F46E5",
    primary_hover="#4338CA", primary_text="#FFFFFF",
    ok="#15803D", ok_bg="#E7F7EC", ok_border="#B7E4C5",
    danger="#B91C1C", danger_bg="#FDECEC", danger_border="#F5B5B5",
    warn="#B45309", warn_bg="#FFF4E0", warn_border="#F3D49A",
    info="#3730A3", info_bg="#EEF0FF", info_border="#C7CBFA",
    sel="#E8E9FD", hover="#F3F4FB", item="#F8F9FD", chip_bg="#ECEEF8", scroll="#C9CDE0",
)
SOMBRE = dict(
    bg="#0E1020", card="#171A2D", border="#2A2E4A", text="#E6E8F4", muted="#9298B5",
    input="#0F1224", btn="#20243C", btn_hover="#2A2F4D", primary="#7B83FF",
    primary_hover="#9097FF", primary_text="#0E1020",
    ok="#4ADE80", ok_bg="#14301F", ok_border="#1F5A35",
    danger="#F87171", danger_bg="#3A1717", danger_border="#6B2525",
    warn="#FBBF24", warn_bg="#3A2C10", warn_border="#6B5115",
    info="#A5ABFF", info_bg="#1E2248", info_border="#363C80",
    sel="#262B52", hover="#1E2240", item="#1B1F36", chip_bg="#23274A", scroll="#3A3F66",
)
C = dict(CLAIR)          # thème courant (lu aussi par le delegate de liste)

QSS = Template("""
* { outline: 0; }
QWidget { color: $text; font-family: $fui; }
QMainWindow, QWidget#racine { background: $bg; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QLabel { background: transparent; }

QFrame#entete { background: $card; border: none; border-bottom: 1px solid $border; }
QLabel#titreApp { font-size: 15pt; font-weight: 700; }
QLabel#sousTitre { color: $muted; font-size: 9pt; }

QFrame#carte { background: $card; border: 1px solid $border; border-radius: 14px; }
QLabel#carteTitre { font-size: 12pt; font-weight: 700; }
QLabel#libelle { color: $muted; font-weight: 600; font-size: 9pt; }
QLabel#aide { color: $muted; font-size: 9pt; }
QLabel#aide[kind="ok"] { color: $ok; font-family: $fmono; }
QLabel#aide[kind="erreur"] { color: $danger; }
QLabel#avert { background: $warn_bg; color: $warn; border: 1px solid $warn_border;
               border-radius: 9px; padding: 7px 10px; font-size: 9pt; }
QLabel#apercu { color: $text; font-family: $fmono; font-size: 10pt; }
QLabel#vide { color: $muted; font-size: 11pt; }

QLineEdit { background: $input; border: 1.5px solid $border; border-radius: 9px;
            padding: 8px 11px; font-family: $fmono; font-size: 11pt;
            selection-background-color: $primary; selection-color: $primary_text; }
QLineEdit:focus { border: 1.5px solid $primary; }
QLineEdit[etat="erreur"] { border: 1.5px solid $danger; }

QPushButton, QToolButton#menuBtn {
    background: $btn; border: 1px solid $border; border-radius: 9px;
    padding: 8px 14px; font-weight: 600; }
QPushButton:hover, QToolButton#menuBtn:hover { background: $btn_hover; }
QPushButton:pressed { background: $sel; }
QPushButton:disabled { color: $muted; background: $bg; }
QPushButton#primaire { background: $primary; color: $primary_text; border: none; }
QPushButton#primaire:hover { background: $primary_hover; }
QPushButton#primaire:disabled { background: $chip_bg; color: $muted; }
QPushButton#danger { color: $danger; }
QPushButton#danger:hover { background: $danger_bg; border-color: $danger_border; }
QToolButton#menuBtn::menu-indicator { image: none; width: 0px; }

QToolButton#symbole { background: $chip_bg; border: 1px solid transparent; border-radius: 7px;
    min-width: 30px; max-width: 30px; min-height: 26px; max-height: 26px;
    color: $primary; font-weight: 700; font-size: 11pt; font-family: $fmono; }
QToolButton#symbole:hover { background: $sel; border: 1px solid $primary; }

QLabel#puce { background: $chip_bg; color: $muted; border-radius: 10px;
              padding: 3px 10px; font-weight: 600; font-size: 9pt; }
QLabel#puce[kind="ok"] { background: $ok_bg; color: $ok; }
QLabel#puce[kind="danger"] { background: $danger_bg; color: $danger; }
QLabel#puce[kind="warn"] { background: $warn_bg; color: $warn; }
QLabel#puce[kind="info"] { background: $info_bg; color: $info; }
QLabel#puce[mono="true"] { font-family: $fmono; font-size: 10pt; }

QFrame#banniere { background: $info_bg; border: 1px solid $info_border; border-radius: 12px; }
QFrame#banniere[kind="success"] { background: $ok_bg; border: 1px solid $ok_border; }
QFrame#banniere[kind="danger"] { background: $danger_bg; border: 1px solid $danger_border; }
QFrame#banniere[kind="warn"] { background: $warn_bg; border: 1px solid $warn_border; }
QLabel#banTitre { font-weight: 700; font-size: 11pt; color: $info; }
QFrame#banniere[kind="success"] QLabel#banTitre { color: $ok; }
QFrame#banniere[kind="danger"] QLabel#banTitre { color: $danger; }
QFrame#banniere[kind="warn"] QLabel#banTitre { color: $warn; }
QLabel#banTexte { color: $text; }

QFrame#extCarte { background: $item; border: 1px solid $border; border-radius: 12px; }
QLabel#extTitre { font-weight: 700; font-size: 11pt; color: $primary; }
QLabel#legende { color: $muted; font-size: 8pt; font-weight: 700; }
QLabel#mono { font-family: $fmono; font-size: 10pt; }
QLabel#monoMuted { font-family: $fmono; font-size: 9pt; color: $muted; }

QListWidget { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { height: 0; }

QTabWidget::pane { border: none; top: 0px; }
QTabBar { qproperty-drawBase: 0; background: transparent; }
QTabBar::tab { background: transparent; color: $muted; padding: 9px 22px; margin-right: 6px;
               border-radius: 10px; font-weight: 700; font-size: 10.5pt; }
QTabBar::tab:hover { background: $chip_bg; color: $text; }
QTabBar::tab:selected { background: $card; color: $primary; border: 1px solid $border; }
QLabel#infoW { background: $info_bg; color: $info; border: 1px solid $info_border;
               border-radius: 9px; padding: 8px 10px; }
QLabel#infoW[kind="ok"] { background: $ok_bg; color: $ok; border: 1px solid $ok_border; }
QLabel#infoW[kind="danger"] { background: $danger_bg; color: $danger; border: 1px solid $danger_border; }
QSplitter::handle { background: transparent; }
QSplitter::handle:horizontal { width: 12px; }
QSplitter::handle:vertical { height: 12px; }

QProgressBar { background: $chip_bg; border: none; border-radius: 3px; max-height: 6px; }
QProgressBar::chunk { background: $primary; border-radius: 3px; }

QStatusBar { background: $card; border-top: 1px solid $border; color: $muted; }
QStatusBar::item { border: none; }
QMenu { background: $card; border: 1px solid $border; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 8px 20px; border-radius: 6px; }
QMenu::item:selected { background: $sel; color: $text; }
QMenu::separator { height: 1px; background: $border; margin: 4px 8px; }
QToolTip { background: $card; color: $text; border: 1px solid $border; padding: 6px 8px; }
QMessageBox { background: $card; }
""")


def decouper_ensemble(texte: str) -> List[str]:
    """'{a, p -> b; c}' -> ['a', 'p -> b', 'c']  (accolades facultatives, séparateurs , ; ou retour ligne)."""
    t = texte.strip()
    if t.startswith("{") and t.endswith("}"):
        t = t[1:-1]
    t = t.replace(";", ",").replace("\n", ",")
    return [m for m in decouper_virgules(t) if m]


def repolir(w: QWidget) -> None:
    """Force Qt à réévaluer la feuille de style (après changement de propriété)."""
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def puce(texte: str, kind: str = "neutre", mono: bool = False) -> QLabel:
    lab = QLabel(texte)
    lab.setObjectName("puce")
    lab.setProperty("kind", kind)
    lab.setProperty("mono", "true" if mono else "false")
    lab.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return lab

#  Mise en page « flux » (puces qui passent à la ligne)

class FlowLayout(QLayout):
    def __init__(self, parent=None, h: int = 6, v: int = 6):
        super().__init__(parent)
        self._items: list = []
        self._h, self._v = h, v
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._disposer(QRect(0, 0, w, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._disposer(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        taille = QSize()
        for it in self._items:
            taille = taille.expandedTo(it.minimumSize())
        return taille

    def _disposer(self, rect: QRect, test: bool) -> int:
        x, y, ligne = rect.x(), rect.y(), 0
        for it in self._items:
            s = it.sizeHint()
            if x + s.width() > rect.right() + 1 and ligne > 0:
                x, y, ligne = rect.x(), y + ligne + self._v, 0
            if not test:
                it.setGeometry(QRect(QPoint(x, y), s))
            x += s.width() + self._h
            ligne = max(ligne, s.height())
        return y + ligne - rect.y()


#  Liste d'éléments (formules / défauts) avec rendu « carte »

ROLE = Qt.ItemDataRole.UserRole
ALIGN_VG = (Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft).value
ALIGN_CENTRE = Qt.AlignmentFlag.AlignCenter.value
ALIGN_CENTRE_WRAP = ALIGN_CENTRE | Qt.TextFlag.TextWordWrap.value


def _police(base: QFont, mono: bool = False, delta: float = 0.0, gras: bool = False) -> QFont:
    f = QFont(base)
    if f.pointSizeF() <= 0:
        f.setPointSizeF(10)
    f.setPointSizeF(f.pointSizeF() + delta)
    if mono:
        f.setFamilies(MONO_FAMILIES)
    f.setBold(gras)
    return f


class ElementDelegate(QStyledItemDelegate):
    """Dessine chaque ligne comme une petite carte : [étiquette] texte ... [tag]."""
    HAUTEUR = 46

    def sizeHint(self, option, index):
        return QSize(option.rect.width(), self.HAUTEUR)

    def paint(self, p: QPainter, option, index):
        d = index.data(ROLE) or {}
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(option.rect).adjusted(2, 2, -2, -2)
        sel = bool(option.state & QStyle.StateFlag.State_Selected)
        hov = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if d.get("etat") == "bad":
            fond, bord = C["danger_bg"], C["danger"]
        elif sel:
            fond, bord = C["sel"], C["primary"]
        elif hov:
            fond, bord = C["hover"], C["border"]
        else:
            fond, bord = C["item"], C["border"]
        p.setBrush(QColor(fond))
        p.setPen(QPen(QColor(bord), 1.3))
        p.drawRoundedRect(r, 9, 9)

        # étiquette (1, 2, d1, d2...)
        f_lab = _police(option.font, gras=True, delta=-0.5)
        p.setFont(f_lab)
        fm = QFontMetrics(f_lab)
        label = d.get("label", "")
        w_lab = max(28, fm.horizontalAdvance(label) + 16)
        r_lab = QRectF(r.left() + 9, r.center().y() - 12, w_lab, 24)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C["chip_bg"] if d.get("etat") != "bad" else C["danger_border"]))
        p.drawRoundedRect(r_lab, 7, 7)
        p.setPen(QColor(C["primary"] if d.get("etat") != "bad" else C["danger"]))
        p.drawText(r_lab, ALIGN_CENTRE, label)

        # tag à droite
        x_max = r.right() - 10
        tag = d.get("tag", "")
        if tag:
            f_tag = _police(option.font, gras=True, delta=-1.5)
            fmt = QFontMetrics(f_tag)
            w_tag = fmt.horizontalAdvance(tag) + 18
            r_tag = QRectF(x_max - w_tag, r.center().y() - 11, w_tag, 22)
            kind = d.get("tag_kind", "neutre")
            fond_t, txt_t = {
                "ok": (C["ok_bg"], C["ok"]), "info": (C["info_bg"], C["info"]),
                "warn": (C["warn_bg"], C["warn"]),
            }.get(kind, (C["chip_bg"], C["muted"]))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(fond_t))
            p.drawRoundedRect(r_tag, 11, 11)
            p.setFont(f_tag)
            p.setPen(QColor(txt_t))
            p.drawText(r_tag, ALIGN_CENTRE, tag)
            x_max = r_tag.left() - 10

        # texte
        f_txt = _police(option.font, mono=True, delta=0.5)
        p.setFont(f_txt)
        p.setPen(QColor(C["text"]))
        x0 = r_lab.right() + 12
        texte = QFontMetrics(f_txt).elidedText(
            d.get("texte", ""), Qt.TextElideMode.ElideRight, int(max(10, x_max - x0)))
        p.drawText(QRectF(x0, r.top(), max(10, x_max - x0), r.height()), ALIGN_VG, texte)
        p.restore()


class ListeElements(QListWidget):
    """QListWidget avec message d'état vide et rendu en cartes."""

    def __init__(self, texte_vide: str, parent=None):
        super().__init__(parent)
        self._vide = texte_vide
        self.setMouseTracking(True)
        self.setItemDelegate(ElementDelegate(self))
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.setEditTriggers(QListWidget.EditTrigger.NoEditTriggers)
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setMinimumHeight(70)

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.count() == 0:
            p = QPainter(self.viewport())
            p.setPen(QColor(C["muted"]))
            p.drawText(self.viewport().rect().adjusted(24, 0, -24, 0),
                       ALIGN_CENTRE_WRAP, self._vide)


#  Champs de saisie

class ChampLigne(QLineEdit):
    focus_recu = pyqtSignal(object)
    echap = pyqtSignal()

    def focusInEvent(self, e):
        self.focus_recu.emit(self)
        super().focusInEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.echap.emit()
            return
        super().keyPressEvent(e)


class ChampFormule(QWidget):
    """Libellé + champ + aide dynamique (aperçu ou erreur précise)."""
    modifie = pyqtSignal()
    entree = pyqtSignal()

    def __init__(self, libelle: str, placeholder: str, mode: str = "formule", parent=None):
        super().__init__(parent)
        self.mode = mode                      # 'formule' | 'liste'
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(4)
        if libelle:
            lab = QLabel(libelle)
            lab.setObjectName("libelle")
            v.addWidget(lab)
        self.edit = ChampLigne()
        self.edit.setPlaceholderText(placeholder)
        self.edit.setClearButtonEnabled(True)
        self.edit.setMinimumHeight(38)
        v.addWidget(self.edit)
        self.aide = QLabel("")
        self.aide.setObjectName("aide")
        self.aide.setWordWrap(True)
        self.aide.setMinimumHeight(16)
        v.addWidget(self.aide)
        self.edit.textChanged.connect(self._valider)
        self.edit.returnPressed.connect(self.entree.emit)

    def texte(self) -> str:
        return self.edit.text()

    def definir(self, t: str) -> None:
        self.edit.setText(t)

    def vider(self) -> None:
        self.edit.clear()

    def _marquer(self, etat: str, texte: str, kind: str) -> None:
        self.edit.setProperty("etat", etat)
        self.aide.setProperty("kind", kind)
        self.aide.setText(texte)
        repolir(self.edit)
        repolir(self.aide)

    def valider(self) -> bool:
        return self._valider()

    def _valider(self) -> bool:
        t = self.edit.text()
        if not t.strip():
            self._marquer("neutre", "", "neutre")
            self.modifie.emit()
            return True
        try:
            if self.mode == "ensemble":
                morceaux = decouper_ensemble(t)
                if not morceaux:
                    raise ValueError("La formule est vide.")
                apercu = ",  ".join(afficher_formule(lire_formule(m)) for m in morceaux)
                if len(morceaux) > 1:
                    apercu = f"{len(morceaux)} formules :  " + apercu
            elif self.mode == "liste":
                morceaux = decouper_virgules(t)
                if any(not m for m in morceaux):
                    raise ValueError("Justification vide (virgule en trop ?).")
                apercu = ",  ".join(afficher_formule(lire_formule(m)) for m in morceaux)
            else:
                apercu = afficher_formule(lire_formule(t))
            self._marquer("ok", "⟶  " + apercu, "ok")
            ok = True
        except ValueError as e:
            self._marquer("erreur", "⚠  " + str(e), "erreur")
            ok = False
        self.modifie.emit()
        return ok


class BarreSymboles(QWidget):
    """Boutons d'insertion de symboles dans le dernier champ actif."""
    SYMBOLES = [("¬", "¬", "Négation   ~"), ("∧", " ∧ ", "Et   &"), ("∨", " ∨ ", "Ou   |"),
                ("→", " → ", "Implication   ->"), ("↔", " ↔ ", "Équivalence   <->"),
                ("(", "(", "Parenthèse ouvrante"), (")", ")", "Parenthèse fermante"),
                ("⊤", "⊤", "Vrai   true"), ("⊥", "⊥", "Faux   false")]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cible: Optional[QLineEdit] = None
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(5)
        for aff, ins, tip in self.SYMBOLES:
            b = QToolButton()
            b.setObjectName("symbole")
            b.setText(aff)
            b.setToolTip(tip)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, t=ins: self._inserer(t))
            h.addWidget(b)
        h.addStretch()

    def lier(self, champ: ChampFormule) -> None:
        champ.edit.focus_recu.connect(self._definir_cible)
        if self.cible is None:
            self.cible = champ.edit

    def _definir_cible(self, edit) -> None:
        self.cible = edit

    def _inserer(self, t: str) -> None:
        if self.cible is not None:
            self.cible.insert(t)
            self.cible.setFocus()


#  Briques d'affichage

class Carte(QFrame):
    def __init__(self, titre: str, parent=None):
        super().__init__(parent)
        self.setObjectName("carte")
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(18, 14, 18, 14)
        self.v.setSpacing(8)
        tete = QHBoxLayout()
        tete.setSpacing(8)
        t = QLabel(titre)
        t.setObjectName("carteTitre")
        tete.addWidget(t)
        tete.addStretch()
        self.badges = QHBoxLayout()
        self.badges.setSpacing(6)
        tete.addLayout(self.badges)
        self.v.addLayout(tete)


def banniere(titre: str, texte: str = "", kind: str = "info") -> QFrame:
    f = QFrame()
    f.setObjectName("banniere")
    f.setProperty("kind", kind)
    v = QVBoxLayout(f)
    v.setContentsMargins(16, 12, 16, 12)
    v.setSpacing(4)
    t = QLabel(titre)
    t.setObjectName("banTitre")
    t.setWordWrap(True)
    t.setTextFormat(Qt.TextFormat.PlainText)
    v.addWidget(t)
    if texte:
        x = QLabel(texte)
        x.setObjectName("banTexte")
        x.setWordWrap(True)
        x.setTextFormat(Qt.TextFormat.PlainText)
        x.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(x)
    return f


def legende(texte: str) -> QLabel:
    lab = QLabel(texte)
    lab.setObjectName("legende")
    return lab


def texte_mono(texte: str, muted: bool = False) -> QLabel:
    lab = QLabel(texte)
    lab.setObjectName("monoMuted" if muted else "mono")
    lab.setWordWrap(True)
    lab.setTextFormat(Qt.TextFormat.PlainText)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lab


class PanneauResultats(QScrollArea):
    """Zone de résultats : bannières (haut), cartes en grille 2 colonnes, détails (bas)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        contenu = QWidget()
        self.lay = QVBoxLayout(contenu)
        self.lay.setContentsMargins(0, 0, 8, 0)
        self.lay.setSpacing(12)
        self.vide = QLabel("Aucun résultat pour le moment.\n"
                           "Saisissez W et D, puis cliquez sur « Générer les extensions » (F5).")
        self.vide.setObjectName("vide")
        self.vide.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.vide.setWordWrap(True)
        self.vide.setMinimumHeight(160)
        self.haut = QVBoxLayout()
        self.haut.setSpacing(12)
        self.grille = QGridLayout()
        self.grille.setSpacing(12)
        self.grille.setColumnStretch(0, 1)
        self.grille.setColumnStretch(1, 1)
        self.bas = QVBoxLayout()
        self.bas.setSpacing(12)
        self.lay.addWidget(self.vide)
        self.lay.addLayout(self.haut)
        self.lay.addLayout(self.grille)
        self.lay.addLayout(self.bas)
        self.lay.addStretch()
        self.setWidget(contenu)
        self._init_compteurs()

    def _init_compteurs(self) -> None:
        self.nb = 0
        self.nb_cartes = 0
        self._ligne = 0
        self._col = 0

    def vider(self) -> None:
        for layout in (self.haut, self.grille, self.bas):
            while layout.count():
                w = layout.takeAt(0).widget()
                if w is not None:
                    w.hide()
                    w.setParent(None)
                    w.deleteLater()
        self._init_compteurs()
        self.vide.show()

    def ajouter(self, w: QWidget) -> None:
        """Bannière en pleine largeur (en haut)."""
        self.vide.hide()
        self.haut.addWidget(w)
        self.nb += 1

    def ajouter_bas(self, w: QWidget) -> None:
        """Bloc de détails en pleine largeur (sous les cartes)."""
        self.vide.hide()
        self.bas.addWidget(w)

    def ajouter_carte(self, w: QWidget, pleine: bool = False) -> None:
        """Carte d'extension : 2 colonnes, ou pleine largeur si `pleine`."""
        self.vide.hide()
        if pleine:
            self.grille.addWidget(w, self._ligne, 0, 1, 2, Qt.AlignmentFlag.AlignTop)
            self._ligne += 1
        else:
            self.grille.addWidget(w, self._ligne, self._col, Qt.AlignmentFlag.AlignTop)
            self._col += 1
            if self._col == 2:
                self._col, self._ligne = 0, self._ligne + 1
        self.nb_cartes += 1
        self.nb += 1


class Calcul(QThread):
    """Calcule les extensions hors du thread de l'interface."""
    termine = pyqtSignal(object)
    echec = pyqtSignal(str)

    def __init__(self, theorie: Theorie):
        super().__init__()
        self.theorie = theorie

    def run(self) -> None:
        try:
            exts = calculer_extensions(self.theorie)
            runs, tronque = explorer_ordres(self.theorie, exts)
            self.termine.emit((exts, runs, tronque))
        except CalculTropLong as e:
            self.echec.emit(str(e))
        except Exception as e:                       # pragma: no cover
            self.echec.emit(f"Erreur interne : {e}")


#  Fenêtre principale

NIVEAUX = {
    1: "certaine : φ est une conséquence classique de W",
    2: "φ appartient à toutes les extensions (sceptique et crédule)",
    3: "φ appartient à certaines extensions seulement (crédule uniquement)",
    4: "φ n'appartient à aucune extension",
}


class FenetrePrincipale(QMainWindow):
    def __init__(self):
        super().__init__()
        self.reglages = QSettings("USTHB-RCR", "LogiqueDesDefauts")
        self.theorie = Theorie()
        self.chemin: Optional[str] = None
        self.modifie = False
        self.cache_ext: Optional[List[Extension]] = None
        self.cache_sig = None
        self.edit_w: Optional[int] = None
        self.edit_d: Optional[int] = None
        self.w_incoh: set = set()
        self.worker: Optional[Calcul] = None
        self.runs: list = []
        self.tronque = False
        self._txt: List[str] = []
        self.theme = self.reglages.value("theme", "clair")

        self.setMinimumSize(1020, 680)
        self.resize(1360, 820)
        self._construire()
        self._raccourcis()
        self._appliquer_theme(self.theme)
        self._rafraichir()

    # ------------------------------------------------------------------ UI --
    def _construire(self) -> None:
        racine = QWidget()
        racine.setObjectName("racine")
        self.setCentralWidget(racine)
        v = QVBoxLayout(racine)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._entete())

        corps = QWidget()
        cv = QVBoxLayout(corps)
        cv.setContentsMargins(18, 16, 18, 14)
        self.onglets = QTabWidget()
        self.onglets.setDocumentMode(True)
        page = QWidget()
        ph = QHBoxLayout(page)
        ph.setContentsMargins(0, 8, 0, 0)
        ph.setSpacing(14)
        ph.addWidget(self._carte_w(), 5)
        ph.addWidget(self._carte_d(), 6)
        self.onglets.addTab(page, "Théorie  (W, D)")
        self.onglets.addTab(self._page_resultats(), "Résultats")
        cv.addWidget(self.onglets, 1)
        cv.addWidget(self._barre_actions())
        v.addWidget(corps, 1)

        self.lbl_compte = QLabel("")
        self.statusBar().addPermanentWidget(self.lbl_compte)
        self.statusBar().showMessage("Prêt. Ajoutez des formules à W et des défauts à D.")

    def _entete(self) -> QFrame:
        f = QFrame()
        f.setObjectName("entete")
        h = QHBoxLayout(f)
        h.setContentsMargins(22, 12, 22, 12)
        h.setSpacing(8)
        bloc = QVBoxLayout()
        bloc.setSpacing(0)
        t = QLabel("Logique des défauts")
        t.setObjectName("titreApp")
        s = QLabel("Théorie Δ = (W, D) · extensions de Reiter · conséquences sceptiques et crédules")
        s.setObjectName("sousTitre")
        bloc.addWidget(t)
        bloc.addWidget(s)
        h.addLayout(bloc)
        h.addSpacing(14)
        self.puce_nom = puce("Sans titre", "info")
        h.addWidget(self.puce_nom)
        h.addStretch()

        def bouton(texte, slot, tip):
            b = QPushButton(texte)
            b.setToolTip(tip)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(slot)
            h.addWidget(b)
            return b

        bouton("Nouveau", self.nouveau, "Nouvelle théorie vide  (Ctrl+N)")
        bouton("Ouvrir…", self.ouvrir, "Charger une théorie JSON  (Ctrl+O)")
        bouton("Enregistrer", self.enregistrer, "Enregistrer en JSON  (Ctrl+S)")

        self.btn_exemples = QToolButton()
        self.btn_exemples.setObjectName("menuBtn")
        self.btn_exemples.setText("Exemples  ▾")
        self.btn_exemples.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_exemples.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.btn_exemples)
        menu.setToolTipsVisible(True)
        for nom, (desc, _, _) in EXEMPLES.items():
            a = menu.addAction(nom)
            a.setToolTip(desc)
            a.triggered.connect(lambda _=False, n=nom: self.charger_exemple(n))
        self.btn_exemples.setMenu(menu)
        h.addWidget(self.btn_exemples)

        self.btn_theme = bouton("Mode sombre", self.basculer_theme, "Changer de thème")
        bouton("?", self.aide, "Aide sur la syntaxe  (F1)")
        return f

    def _carte_w(self) -> Carte:
        c = Carte("Monde  W")
        self.puce_w_n = puce("0 formule")
        self.puce_w_coh = puce("vide")
        c.badges.addWidget(self.puce_w_n)
        c.badges.addWidget(self.puce_w_coh)

        self.champ_w = ChampFormule("FORMULE(S)", "ex.  p -> ~v      ou un ensemble :  { o, p -> o, p -> ~v }",
                                     mode="ensemble")
        self.champ_w.entree.connect(self.ajouter_formule)
        self.champ_w.edit.echap.connect(self.annuler_edition_w)
        c.v.addWidget(self.champ_w)
        self.barre_w = BarreSymboles()
        self.barre_w.lier(self.champ_w)

        h = QHBoxLayout()
        self.btn_add_w = QPushButton("Ajouter la formule")
        self.btn_add_w.setObjectName("primaire")
        self.btn_add_w.clicked.connect(self.ajouter_formule)
        self.btn_cancel_w = QPushButton("Annuler")
        self.btn_cancel_w.clicked.connect(self.annuler_edition_w)
        self.btn_cancel_w.hide()
        h.addWidget(self.barre_w, 1)
        h.addWidget(self.btn_cancel_w)
        h.addWidget(self.btn_add_w)
        c.v.addLayout(h)

        self.liste_w = ListeElements("W est vide.\nAjoutez les faits et règles certains.")
        self.liste_w.itemDoubleClicked.connect(lambda it: self.editer_w(self.liste_w.row(it)))
        self.liste_w.customContextMenuRequested.connect(
            lambda pos: self._menu_contextuel(self.liste_w, pos, self.editer_w, self.supprimer_w))
        c.v.addWidget(self.liste_w, 1)
        self.info_w = QLabel("")
        self.info_w.setObjectName("infoW")
        self.info_w.setWordWrap(True)
        self.info_w.hide()
        c.v.addWidget(self.info_w)

        pied = QHBoxLayout()
        b = QPushButton("Supprimer")
        b.setObjectName("danger")
        b.clicked.connect(self.supprimer_w)
        pied.addWidget(b)
        pied.addStretch()
        self.btn_coh = QPushButton("Vérifier la cohérence de W")
        self.btn_coh.clicked.connect(self.verifier_coherence)
        pied.addWidget(self.btn_coh)
        c.v.addLayout(pied)
        return c

    def _carte_d(self) -> Carte:
        c = Carte("Défauts  D")
        self.puce_d_n = puce("0 défaut")
        c.badges.addWidget(self.puce_d_n)

        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(6)
        self.champ_pre = ChampFormule("PRÉREQUIS  α   (peut être vide)", "ex.  Oiseau(x)")
        self.champ_con = ChampFormule("CONSÉQUENT  γ", "ex.  Vole(x)")
        self.champ_jus = ChampFormule("JUSTIFICATIONS  β₁, …, βₙ   (séparées par des virgules)",
                                      "ex.  Vole(x), ~Pingouin(x)", mode="liste")
        g.addWidget(self.champ_pre, 0, 0)
        g.addWidget(self.champ_con, 0, 1)
        g.addWidget(self.champ_jus, 1, 0, 1, 2)
        c.v.addLayout(g)
        for ch in (self.champ_pre, self.champ_jus, self.champ_con):
            ch.entree.connect(self.ajouter_defaut)
            ch.modifie.connect(self._maj_apercu_d)
            ch.edit.echap.connect(self.annuler_edition_d)
        self.barre_d = BarreSymboles()
        for ch in (self.champ_pre, self.champ_jus, self.champ_con):
            self.barre_d.lier(ch)

        self.apercu_d = QLabel("")
        self.apercu_d.setObjectName("apercu")
        self.apercu_d.setWordWrap(True)
        c.v.addWidget(self.apercu_d)
        self.avert_d = QLabel("")
        self.avert_d.setObjectName("avert")
        self.avert_d.setWordWrap(True)
        self.avert_d.hide()
        c.v.addWidget(self.avert_d)

        h = QHBoxLayout()
        self.btn_add_d = QPushButton("Ajouter le défaut")
        self.btn_add_d.setObjectName("primaire")
        self.btn_add_d.clicked.connect(self.ajouter_defaut)
        self.btn_cancel_d = QPushButton("Annuler")
        self.btn_cancel_d.clicked.connect(self.annuler_edition_d)
        self.btn_cancel_d.hide()
        h.addWidget(self.barre_d, 1)
        h.addWidget(self.btn_cancel_d)
        h.addWidget(self.btn_add_d)
        c.v.addLayout(h)

        self.liste_d = ListeElements("D est vide.\nAjoutez des règles par défaut  α : β / γ.")
        self.liste_d.itemDoubleClicked.connect(lambda it: self.editer_d(self.liste_d.row(it)))
        self.liste_d.customContextMenuRequested.connect(
            lambda pos: self._menu_contextuel(self.liste_d, pos, self.editer_d, self.supprimer_d))
        c.v.addWidget(self.liste_d, 1)

        pied = QHBoxLayout()
        b = QPushButton("Supprimer")
        b.setObjectName("danger")
        b.clicked.connect(self.supprimer_d)
        pied.addWidget(b)
        pied.addStretch()
        c.v.addLayout(pied)
        return c

    def _barre_actions(self) -> QFrame:
        """Barre toujours visible : générer, tester φ (sceptique / crédule)."""
        c = QFrame()
        c.setObjectName("carte")
        v = QVBoxLayout(c)
        v.setContentsMargins(16, 12, 16, 10)
        v.setSpacing(6)
        h = QHBoxLayout()
        h.setSpacing(10)
        self.btn_gen = QPushButton("Générer les extensions")
        self.btn_gen.setObjectName("primaire")
        self.btn_gen.setToolTip("Calcule toutes les extensions de (W, D)  (F5)")
        self.btn_gen.clicked.connect(self.generer)
        self.champ_phi = ChampFormule("", "Formule φ à tester, ex.  Vole(tweety)")
        self.champ_phi.edit.setMinimumWidth(260)
        self.btn_scep = QPushButton("Sceptique ?")
        self.btn_scep.setToolTip("φ appartient-elle à TOUTES les extensions ?")
        self.btn_scep.clicked.connect(lambda: self.tester("sceptique"))
        self.btn_cred = QPushButton("Crédule ?")
        self.btn_cred.setToolTip("φ appartient-elle à AU MOINS UNE extension ?")
        self.btn_cred.clicked.connect(lambda: self.tester("credule"))
        self.champ_phi.entree.connect(lambda: self.tester("sceptique"))
        for b in (self.btn_gen, self.btn_scep, self.btn_cred):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        h.addWidget(self.btn_gen, 0, Qt.AlignmentFlag.AlignTop)
        h.addSpacing(16)
        h.addWidget(self.champ_phi, 1)
        h.addWidget(self.btn_scep, 0, Qt.AlignmentFlag.AlignTop)
        h.addWidget(self.btn_cred, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(h)
        self.progres = QProgressBar()
        self.progres.setRange(0, 0)
        self.progres.setTextVisible(False)
        self.progres.hide()
        v.addWidget(self.progres)
        return c

    def _page_resultats(self) -> Carte:
        c = Carte("Résultats")
        self.puce_obsolete = puce("obsolète : la théorie a changé", "warn")
        self.puce_obsolete.hide()
        c.badges.addWidget(self.puce_obsolete)
        b_copier = QPushButton("Copier")
        b_copier.setToolTip("Copier les résultats dans le presse-papiers")
        b_copier.clicked.connect(self.copier_resultats)
        b_effacer = QPushButton("Effacer")
        b_effacer.clicked.connect(self.effacer_resultats)
        c.badges.addWidget(b_copier)
        c.badges.addWidget(b_effacer)
        self.resultats = PanneauResultats()
        c.v.addWidget(self.resultats, 1)
        return c

    def _vider_resultats(self) -> None:
        self.resultats.vider()
        self.onglets.setTabText(1, "Résultats")

    def _maj_onglet(self) -> None:
        n = self.resultats.nb_cartes
        self.onglets.setTabText(1, f"Résultats ({n})" if n else "Résultats")

    def _raccourcis(self) -> None:
        def sc(seq, slot, parent=self, ctx=Qt.ShortcutContext.WindowShortcut):
            s = QShortcut(QKeySequence(seq), parent)
            s.setContext(ctx)
            s.activated.connect(slot)

        sc(QKeySequence.StandardKey.New, self.nouveau)
        sc(QKeySequence.StandardKey.Open, self.ouvrir)
        sc(QKeySequence.StandardKey.Save, self.enregistrer)
        sc("Ctrl+Shift+S", lambda: self.enregistrer(sous=True))
        sc("F5", self.generer)
        sc("F1", self.aide)
        sc(QKeySequence.StandardKey.Delete, self.supprimer_w, self.liste_w,
           Qt.ShortcutContext.WidgetShortcut)
        sc(QKeySequence.StandardKey.Delete, self.supprimer_d, self.liste_d,
           Qt.ShortcutContext.WidgetShortcut)

    # --------------------------------------------------------------- thème --
    def _appliquer_theme(self, nom: str) -> None:
        self.theme = nom
        C.clear()
        C.update(SOMBRE if nom == "sombre" else CLAIR)
        QApplication.instance().setStyleSheet(QSS.substitute(**C, fui=FONT_UI, fmono=FONT_MONO))
        self.btn_theme.setText("Mode clair" if nom == "sombre" else "Mode sombre")
        self.reglages.setValue("theme", nom)
        for lst in (self.liste_w, self.liste_d):
            lst.viewport().update()

    def basculer_theme(self) -> None:
        self._appliquer_theme("clair" if self.theme == "sombre" else "sombre")

    # --------------------------------------------------------- rafraîchir --
    def _rafraichir(self) -> None:
        self._maj_liste_w()
        self._maj_liste_d()
        self._maj_entete()

    def _maj_entete(self) -> None:
        nom = self.theorie.nom + (" •" if self.modifie else "")
        self.puce_nom.setText(nom)
        self.setWindowTitle(f"Logique des défauts — {self.theorie.nom}{' *' if self.modifie else ''}")
        n_w, n_d = len(self.theorie.monde), len(self.theorie.defauts)
        self.puce_w_n.setText(f"{n_w} formule{'s' if n_w > 1 else ''}")
        self.puce_d_n.setText(f"{n_d} défaut{'s' if n_d > 1 else ''}")
        if not n_w:
            self._puce_etat(self.puce_w_coh, "vide", "neutre")
        elif est_coherent(self.theorie.monde):
            self._puce_etat(self.puce_w_coh, "cohérent", "ok")
        else:
            self._puce_etat(self.puce_w_coh, "incohérent", "danger")
        self.lbl_compte.setText(f"W : {n_w}   ·   D : {n_d}   ")

    @staticmethod
    def _puce_etat(lab: QLabel, texte: str, kind: str) -> None:
        lab.setText(texte)
        lab.setProperty("kind", kind)
        repolir(lab)

    def _maj_liste_w(self) -> None:
        ligne = self.liste_w.currentRow()
        self.liste_w.clear()
        for i, f in enumerate(self.theorie.monde):
            it = QListWidgetItem()
            it.setData(ROLE, {"label": str(i + 1), "texte": afficher_formule(f),
                              "etat": "bad" if i in self.w_incoh else "normal"})
            it.setToolTip(afficher_formule(f))
            self.liste_w.addItem(it)
        if 0 <= ligne < self.liste_w.count():
            self.liste_w.setCurrentRow(ligne)

    def _maj_liste_d(self) -> None:
        ligne = self.liste_d.currentRow()
        self.liste_d.clear()
        for i, d in enumerate(self.theorie.defauts):
            avert = verifier_defaut(d)
            tag, kind = ("⚠ inapplicable", "warn") if any("justification" in a for a in avert) \
                else (d.type(), {"normal": "ok", "semi-normal": "info"}.get(d.type(), "neutre"))
            it = QListWidgetItem()
            it.setData(ROLE, {"label": f"d{i + 1}", "texte": str(d), "tag": tag, "tag_kind": kind})
            it.setToolTip("\n".join([str(d), f"Type : {d.type()}"] + avert))
            self.liste_d.addItem(it)
        if 0 <= ligne < self.liste_d.count():
            self.liste_d.setCurrentRow(ligne)

    def _theorie_modifiee(self) -> None:
        self.modifie = True
        self.cache_ext = None
        self.w_incoh = set()
        self.info_w.hide()
        if self.resultats.nb:
            self.puce_obsolete.show()
        self._rafraichir()

    # ----------------------------------------------------------- W : actions --
    def ajouter_formule(self) -> None:
        texte = self.champ_w.texte()
        if self.edit_w is not None:                      # modification d'UNE formule
            morceaux = [texte]
        else:                                            # ajout d'une ou plusieurs formules
            morceaux = decouper_ensemble(texte) or [texte]
        formules = []
        for k, m in enumerate(morceaux, start=1):
            try:
                formules.append(lire_formule(m))
            except ValueError as e:
                prefixe = f"Formule n°{k} (« {m.strip()} ») : " if len(morceaux) > 1 else ""
                QMessageBox.critical(self, "Formule invalide", prefixe + str(e))
                self.champ_w.edit.setFocus()
                return                                   # rien n'est ajouté
        if self.edit_w is not None:
            f = formules[0]
            autres = [x for i, x in enumerate(self.theorie.monde) if i != self.edit_w]
            if f in autres:
                self.statusBar().showMessage("Cette formule figure déjà dans W.", 4000)
                return
            self.theorie.monde[self.edit_w] = f
            msg = "Formule modifiée."
        else:
            ajoutees = sum(1 for f in formules if self.theorie.ajouter_formule(f))
            if ajoutees == 0:
                self.statusBar().showMessage("Ces formules figurent déjà dans W (ignorées).", 4000)
                return
            doublons = len(formules) - ajoutees
            msg = (f"{ajoutees} formule{'s' if ajoutees > 1 else ''} ajoutée{'s' if ajoutees > 1 else ''}"
                   + (f" ({doublons} déjà présente{'s' if doublons > 1 else ''}, ignorée{'s' if doublons > 1 else ''})"
                      if doublons else "."))
        self.annuler_edition_w()
        self.champ_w.vider()
        self._theorie_modifiee()
        self.liste_w.scrollToBottom()
        self.statusBar().showMessage(msg, 4000)
        self.champ_w.edit.setFocus()

    def editer_w(self, row: int) -> None:
        if not 0 <= row < len(self.theorie.monde):
            return
        self.edit_w = row
        self.champ_w.definir(afficher_formule(self.theorie.monde[row]))
        self.btn_add_w.setText("Mettre à jour")
        self.btn_cancel_w.show()
        self.champ_w.edit.setFocus()
        self.champ_w.edit.selectAll()
        self.statusBar().showMessage(f"Modification de la formule {row + 1} (Échap pour annuler).")

    def annuler_edition_w(self) -> None:
        if self.edit_w is not None:
            self.champ_w.vider()
        self.edit_w = None
        self.btn_add_w.setText("Ajouter la formule")
        self.btn_cancel_w.hide()

    def supprimer_w(self) -> None:
        row = self.liste_w.currentRow()
        if row < 0:
            self.statusBar().showMessage("Sélectionnez d'abord une formule à supprimer.", 4000)
            return
        self.annuler_edition_w()
        self.theorie.supprimer_formule(row)
        self._theorie_modifiee()
        self.statusBar().showMessage("Formule supprimée.", 4000)

    def verifier_coherence(self) -> None:
        idx = sous_ensemble_incoherent(self.theorie.monde)
        self.w_incoh = set(idx)
        self._maj_liste_w()
        if not self.theorie.monde:
            kind, texte = "info", "W est vide : un ensemble vide est trivialement cohérent."
        elif not idx:
            kind, texte = "ok", "✓  W est cohérent : il admet au moins un modèle."
        else:
            lignes = "\n".join(f"•  {i + 1}.  {afficher_formule(self.theorie.monde[i])}" for i in idx)
            kind = "danger"
            texte = ("✗  W est incohérent. Sous-ensemble minimal incohérent (en rouge dans la liste) :\n"
                     + lignes + "\nSupprimez ou modifiez l'une de ces formules.")
        self.info_w.setText(texte)
        self.info_w.setProperty("kind", kind)
        repolir(self.info_w)
        self.info_w.show()

    # ----------------------------------------------------------- D : actions --
    def _maj_apercu_d(self) -> None:
        champs = (self.champ_pre, self.champ_jus, self.champ_con)
        if not any(c.texte().strip() for c in champs):
            self.apercu_d.setText("")
            self.avert_d.hide()
            return
        try:
            d = construire_defaut(self.champ_pre.texte(), self.champ_jus.texte(),
                                  self.champ_con.texte())
        except ValueError:
            self.apercu_d.setText("")
            self.avert_d.hide()
            return
        self.apercu_d.setText(f"Aperçu :  {d}      [{d.type()}]")
        avert = verifier_defaut(d)
        self.avert_d.setText("⚠  " + "\n⚠  ".join(avert))
        self.avert_d.setVisible(bool(avert))

    def ajouter_defaut(self) -> None:
        try:
            d = construire_defaut(self.champ_pre.texte(), self.champ_jus.texte(),
                                  self.champ_con.texte())
        except ValueError as e:
            QMessageBox.critical(self, "Défaut invalide", str(e))
            return
        avert = verifier_defaut(d)
        if self.edit_d is not None:
            autres = [x.signature() for i, x in enumerate(self.theorie.defauts) if i != self.edit_d]
            if d.signature() in autres:
                self.statusBar().showMessage("Ce défaut figure déjà dans D.", 4000)
                return
            self.theorie.defauts[self.edit_d] = d
            msg = "Défaut modifié."
        elif self.theorie.ajouter_defaut(d):
            msg = f"Défaut ajouté : {d}"
        else:
            self.statusBar().showMessage("Ce défaut figure déjà dans D (ignoré).", 4000)
            return
        if avert:
            msg += "   —   ⚠ " + avert[0]
        self.annuler_edition_d()
        for c in (self.champ_pre, self.champ_jus, self.champ_con):
            c.vider()
        self._theorie_modifiee()
        self.liste_d.scrollToBottom()
        self.statusBar().showMessage(msg, 8000 if avert else 4000)
        self.champ_pre.edit.setFocus()

    def editer_d(self, row: int) -> None:
        if not 0 <= row < len(self.theorie.defauts):
            return
        d = self.theorie.defauts[row]
        self.edit_d = row
        self.champ_pre.definir(afficher_formule(d.prerequis) if d.prerequis else "")
        self.champ_jus.definir(", ".join(afficher_formule(j) for j in d.justifications))
        self.champ_con.definir(afficher_formule(d.consequent))
        self.btn_add_d.setText("Mettre à jour")
        self.btn_cancel_d.show()
        self.champ_con.edit.setFocus()
        self.statusBar().showMessage(f"Modification du défaut d{row + 1} (Échap pour annuler).")

    def annuler_edition_d(self) -> None:
        if self.edit_d is not None:
            for c in (self.champ_pre, self.champ_jus, self.champ_con):
                c.vider()
        self.edit_d = None
        self.btn_add_d.setText("Ajouter le défaut")
        self.btn_cancel_d.hide()

    def supprimer_d(self) -> None:
        row = self.liste_d.currentRow()
        if row < 0:
            self.statusBar().showMessage("Sélectionnez d'abord un défaut à supprimer.", 4000)
            return
        self.annuler_edition_d()
        self.theorie.supprimer_defaut(row)
        self._theorie_modifiee()
        self.statusBar().showMessage("Défaut supprimé.", 4000)

    def _menu_contextuel(self, liste: QListWidget, pos, editer, supprimer) -> None:
        it = liste.itemAt(pos)
        if it is None:
            return
        liste.setCurrentItem(it)
        m = QMenu(self)
        m.addAction("Modifier").triggered.connect(lambda: editer(liste.row(it)))
        m.addAction("Supprimer").triggered.connect(supprimer)
        m.exec(liste.viewport().mapToGlobal(pos))

    # ---------------------------------------------------- calcul (thread) --
    def _occupe(self, oui: bool) -> None:
        for b in (self.btn_gen, self.btn_scep, self.btn_cred):
            b.setEnabled(not oui)
        self.progres.setVisible(oui)
        if oui:
            self.statusBar().showMessage("Calcul des extensions en cours…")

    def _calculer(self, suite) -> None:
        sig = self.theorie.signature()
        if self.cache_ext is not None and self.cache_sig == sig:
            suite(self.cache_ext)
            return
        if self.worker is not None:
            return
        self._occupe(True)
        self.worker = Calcul(self.theorie.copie())
        self.worker.termine.connect(lambda exts, s=sig: self._fin_calcul(exts, s, suite))
        self.worker.echec.connect(self._echec_calcul)
        self.worker.finished.connect(self._worker_fini)
        self.worker.start()

    def _fin_calcul(self, res, sig, suite) -> None:
        exts, self.runs, self.tronque = res
        self.cache_ext, self.cache_sig = exts, sig
        self._occupe(False)
        self.statusBar().showMessage(f"{len(exts)} extension{'s' if len(exts) > 1 else ''} calculée"
                                     f"{'s' if len(exts) > 1 else ''}.", 5000)
        suite(exts)

    def _echec_calcul(self, message: str) -> None:
        self._occupe(False)
        QMessageBox.warning(self, "Calcul interrompu", message)

    def _worker_fini(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
        self.worker = None

    # ------------------------------------------------------- affichage --
    def _poster(self, widget: QWidget, texte: str) -> None:
        self.resultats.ajouter(widget)
        self._txt.append(texte)

    def _nom_defaut(self, d: Defaut) -> str:
        for i, x in enumerate(self.theorie.defauts):
            if x.signature() == d.signature():
                return f"d{i + 1}"
        return "d?"

    def _carte_extension(self, i: int, ext: Extension, phi=None, compact: bool = False) -> QFrame:
        f = QFrame()
        f.setObjectName("extCarte")
        v = QVBoxLayout(f)
        v.setContentsMargins(16, 12, 16, 14)
        v.setSpacing(6)
        h = QHBoxLayout()
        t = QLabel(f"Extension  E{i + 1}")
        t.setObjectName("extTitre")
        h.addWidget(t)
        h.addStretch()
        if ext.inconsistante:
            h.addWidget(puce("inconsistante (contient tout)", "danger"))
        if phi is not None:
            h.addWidget(puce("contient φ", "ok"))
        v.addLayout(h)

        base = ", ".join(afficher_formule(x) for x in ext.base_etendue) or "∅"
        v.addWidget(legende("BASE  In   (E = Th(In))"))
        v.addWidget(texte_mono(f"Th({{ {base} }})"))
        plain = [f"E{i + 1} = Th({{ {base} }})"]

        if not ext.inconsistante:
            v.addWidget(legende("LITTÉRAUX DÉDUITS"))
            zone = QWidget()
            fl = FlowLayout(zone, 6, 6)
            for lit in ext.litteraux:
                neg = lit.arbre[0] == "not"
                fl.addWidget(puce(afficher_formule(lit), "danger" if neg else "ok", mono=True))
            if not ext.litteraux:
                fl.addWidget(puce("aucun", "neutre"))
            v.addWidget(zone)
            plain.append("    littéraux : " + (", ".join(afficher_formule(x) for x in ext.litteraux)
                                                or "aucun"))

        v.addWidget(legende("DÉFAUTS APPLIQUÉS"))
        if ext.appliques:
            for k, d in enumerate(ext.appliques, 1):
                ligne = f"{k}.  {self._nom_defaut(d)} :  {d}    ⟹   + {afficher_formule(d.consequent)}"
                v.addWidget(texte_mono(ligne))
                plain.append("    " + ligne)
        else:
            v.addWidget(texte_mono("aucun  (E = Th(W))", muted=True))
            plain.append("    défauts appliqués : aucun")

        if ext.deductions:
            v.addWidget(legende("DÉDUCTIONS CLASSIQUES  (modus ponens / contraposée)"))
            for regle, imp, prem, concl in ext.deductions:
                ligne = (f"{afficher_formule(imp)} ,  {afficher_formule(prem)}"
                         f"   ⊢   {afficher_formule(concl)}")
                rang = QHBoxLayout()
                rang.setSpacing(8)
                rang.addWidget(texte_mono(ligne), 1)
                rang.addWidget(puce(regle, "info"), 0, Qt.AlignmentFlag.AlignTop)
                v.addLayout(rang)
                plain.append(f"    déduction : {ligne}   [{regle}]")

        if not compact:
            ordres = [r.ordre for r in self.runs if r.extension == i]
            if ordres:
                v.addWidget(legende("ORDRES D'APPLICATION MENANT À CETTE EXTENSION"))
                for o in ordres[:6]:
                    v.addWidget(texte_mono(self._fmt_ordre(o)))
                    plain.append("    ordre : " + self._fmt_ordre(o))
                if len(ordres) > 6:
                    v.addWidget(texte_mono(f"… et {len(ordres) - 6} autre(s) ordre(s)", muted=True))

        if not compact and ext.non_appliques:
            v.addWidget(legende("DÉFAUTS NON APPLIQUÉS"))
            for d, raison in ext.non_appliques:
                ligne = f"{self._nom_defaut(d)} :  {d}   —   {raison}"
                v.addWidget(texte_mono(ligne, muted=True))
                plain.append("    non appliqué : " + ligne)
        self._txt.append("\n".join(plain))
        return f

    @staticmethod
    def _fmt_ordre(ordre) -> str:
        return " → ".join(f"d{k + 1}" for k in ordre) if ordre else "(aucun défaut appliqué)"

    def _carte_exploration(self) -> QFrame:
        """Tous les ordres d'application essayés et leur issue."""
        f = QFrame()
        f.setObjectName("extCarte")
        v = QVBoxLayout(f)
        v.setContentsMargins(16, 12, 16, 14)
        v.setSpacing(8)
        t = QLabel("Ordres d'application explorés")
        t.setObjectName("extTitre")
        v.addWidget(t)
        rejetes = sum(1 for r in self.runs if r.extension is None)
        resume = (f"{len(self.runs)} ordre(s) essayé(s) : {len(self.runs) - rejetes} aboutissent à une "
                  f"extension, {rejetes} sont rejetés par la vérification finale. "
                  "Deux ordres différents peuvent donner des extensions différentes ou la même.")
        if self.tronque:
            resume += "  (liste tronquée)"
        v.addWidget(texte_mono(resume, muted=True))
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(6)
        g.setColumnStretch(2, 1)
        plain = ["Ordres explorés :"]
        for k, r in enumerate(self.runs):
            g.addWidget(texte_mono(self._fmt_ordre(r.ordre)), k, 0)
            if r.extension is None:
                g.addWidget(puce("rejeté", "danger"), k, 1)
                g.addWidget(texte_mono(r.raison, muted=True), k, 2)
                plain.append(f"    {self._fmt_ordre(r.ordre)}  ⟹  rejeté ({r.raison})")
            else:
                g.addWidget(puce(f"E{r.extension + 1}", "ok"), k, 1)
                plain.append(f"    {self._fmt_ordre(r.ordre)}  ⟹  E{r.extension + 1}")
        v.addLayout(g)
        self._txt.append("\n".join(plain))
        return f

    def generer(self) -> None:
        self._calculer(self._afficher_extensions)

    def _afficher_extensions(self, exts: List[Extension]) -> None:
        self.onglets.setCurrentIndex(1)
        self._vider_resultats()
        self._txt = []
        self.puce_obsolete.hide()
        n = len(exts)
        if n == 0:
            self._poster(banniere(
                "Aucune extension",
                "Les défauts se contredisent eux-mêmes : appliquer l'un détruit sa propre "
                "justification (ex. « : A / ¬A »). Les théories de défauts normaux ont "
                "toujours au moins une extension.", "danger"), "Aucune extension.")
            return
        if any(e.inconsistante for e in exts):
            sous = "W est incohérent : l'unique extension est l'ensemble de toutes les formules."
        elif n == 1:
            sous = "Une seule vue cohérente du monde."
        else:
            sous = ("Plusieurs points de vue possibles : un raisonneur sceptique n'adopte que ce "
                    "qui est commun à toutes, un raisonneur crédule en choisit une.")
        self._poster(banniere(f"{n} extension{'s' if n > 1 else ''}", sous, "success"),
                     f"{n} extension(s).")
        for i, e in enumerate(exts):
            self.resultats.ajouter_carte(self._carte_extension(i, e), pleine=(n == 1))
        if self.runs:
            self.resultats.ajouter_bas(self._carte_exploration())
        self._maj_onglet()

    def tester(self, mode: str) -> None:
        try:
            phi = lire_formule(self.champ_phi.texte())
        except ValueError as e:
            QMessageBox.critical(self, "Formule φ invalide", str(e))
            self.champ_phi.edit.setFocus()
            return
        self._calculer(lambda exts: self._afficher_verdict(mode, phi, exts))

    def _afficher_verdict(self, mode: str, phi, exts: List[Extension]) -> None:
        fn = consequence_sceptique if mode == "sceptique" else consequence_credule
        ver: Verdict = fn(self.theorie, exts, phi)
        self.onglets.setCurrentIndex(1)
        self._vider_resultats()
        self._txt = []
        self.puce_obsolete.hide()
        sphi = afficher_formule(phi)
        nom = "sceptique" if mode == "sceptique" else "crédule"
        liste = ", ".join(f"E{i + 1}" for i in ver.contenant)

        if ver.vacueux:
            titre, kind = f"« {sphi} » : conséquence sceptique (à vide)", "warn"
            detail = "La théorie n'a aucune extension : la condition « dans toutes les extensions » est vide."
        elif ver.ok:
            titre, kind = f"« {sphi} » est une conséquence {nom}  ✓", "success"
            detail = (f"Elle appartient à toutes les extensions ({ver.total}/{ver.total})."
                      if mode == "sceptique" else
                      f"Elle appartient à {len(ver.contenant)} extension(s) sur {ver.total} : {liste}.")
        else:
            titre, kind = f"« {sphi} » n'est pas une conséquence {nom}  ✗", "danger"
            detail = (f"Elle appartient à {len(ver.contenant)} extension(s) sur {ver.total}"
                      + (f" : {liste}." if ver.contenant else "."))
        if ver.niveau is not None:
            detail += f"\nNiveau {ver.niveau}/4 — {NIVEAUX[ver.niveau]}."
        self._poster(banniere(titre, detail, kind), f"{titre}\n{detail}")
        for i in ver.contenant:
            self.resultats.ajouter_carte(self._carte_extension(i, exts[i], phi=phi, compact=True),
                                         pleine=(len(ver.contenant) == 1))
        self._maj_onglet()

    def effacer_resultats(self) -> None:
        self._vider_resultats()
        self._txt = []
        self.puce_obsolete.hide()
        self.w_incoh = set()
        self.info_w.hide()
        self._maj_liste_w()

    def copier_resultats(self) -> None:
        if not self._txt:
            self.statusBar().showMessage("Rien à copier.", 3000)
            return
        QGuiApplication.clipboard().setText("\n\n".join(self._txt))
        self.statusBar().showMessage("Résultats copiés dans le presse-papiers.", 3000)

    # -------------------------------------------------------- fichiers --
    def _confirmer_perte(self) -> bool:
        if not self.modifie:
            return True
        r = QMessageBox.question(
            self, "Modifications non enregistrées",
            f"La théorie « {self.theorie.nom} » a été modifiée.\nVoulez-vous l'enregistrer ?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Cancel:
            return False
        if r == QMessageBox.StandardButton.Save:
            return self.enregistrer()
        return True

    def _remplacer_theorie(self, t: Theorie, chemin: Optional[str] = None) -> None:
        self.theorie = t
        self.chemin = chemin
        self.modifie = False
        self.cache_ext = None
        self.w_incoh = set()
        self.info_w.hide()
        self.annuler_edition_w()
        self.annuler_edition_d()
        self._vider_resultats()
        self._txt = []
        self.puce_obsolete.hide()
        self._rafraichir()

    def nouveau(self) -> None:
        if self._confirmer_perte():
            self._remplacer_theorie(Theorie())
            self.statusBar().showMessage("Nouvelle théorie.", 3000)

    def charger_exemple(self, nom: str) -> None:
        if not self._confirmer_perte():
            return
        self._remplacer_theorie(construire_exemple(nom))
        self.statusBar().showMessage(f"Exemple chargé — {EXEMPLES[nom][0]}", 9000)

    def _dossier(self) -> str:
        return str(self.reglages.value("dossier", os.path.expanduser("~")))

    def ouvrir(self) -> None:
        if not self._confirmer_perte():
            return
        chemin, _ = QFileDialog.getOpenFileName(self, "Ouvrir une théorie", self._dossier(),
                                                "Théories (*.json);;Tous les fichiers (*)")
        if not chemin:
            return
        try:
            t = Theorie.charger(chemin)
        except (ValueError, OSError) as e:
            QMessageBox.critical(self, "Ouverture impossible", str(e))
            return
        t.nom = os.path.splitext(os.path.basename(chemin))[0]
        self.reglages.setValue("dossier", os.path.dirname(chemin))
        self._remplacer_theorie(t, chemin)
        msg = f"Théorie chargée : {chemin}"
        if t.donnees_extensions is not None:
            try:
                exts, runs, tr = extensions_depuis_dict(t, t.donnees_extensions)
                self.cache_ext, self.cache_sig = exts, t.signature()
                self.runs, self.tronque = runs, tr
                self._afficher_extensions(exts)
                self.onglets.setCurrentIndex(0)
                msg += f"  —  {len(exts)} extension{'s' if len(exts) > 1 else ''} retrouvée{'s' if len(exts) > 1 else ''} (onglet Résultats)"
            except ValueError as err:
                msg += f"  —  extensions du fichier ignorées ({err})"
        self.statusBar().showMessage(msg, 8000)

    def _supplement_extensions(self) -> Optional[dict]:
        """Extensions à enregistrer avec la théorie (calculées si nécessaire)."""
        if not (self.theorie.monde or self.theorie.defauts):
            return None
        sig = self.theorie.signature()
        if self.cache_ext is None or self.cache_sig != sig:
            try:
                exts = calculer_extensions(self.theorie)
                runs, tr = explorer_ordres(self.theorie, exts)
            except CalculTropLong:
                return None
            self.cache_ext, self.cache_sig, self.runs, self.tronque = exts, sig, runs, tr
        return extensions_vers_dict(self.theorie, self.cache_ext, self.runs, self.tronque)

    def enregistrer(self, sous: bool = False) -> bool:
        chemin = self.chemin
        if sous is True or not chemin:
            defaut = os.path.join(self._dossier(), f"{self.theorie.nom}.json")
            chemin, _ = QFileDialog.getSaveFileName(self, "Enregistrer la théorie", defaut,
                                                    "Théories (*.json)")
            if not chemin:
                return False
            if not chemin.lower().endswith(".json"):
                chemin += ".json"
        try:
            self.theorie.nom = os.path.splitext(os.path.basename(chemin))[0]
            self.theorie.sauvegarder(chemin, self._supplement_extensions())
        except OSError as e:
            QMessageBox.critical(self, "Enregistrement impossible", str(e))
            return False
        self.chemin = chemin
        self.modifie = False
        self.reglages.setValue("dossier", os.path.dirname(chemin))
        self._maj_entete()
        self.statusBar().showMessage(f"Théorie enregistrée : {chemin}", 5000)
        return True

    def closeEvent(self, e) -> None:
        if self._confirmer_perte():
            e.accept()
        else:
            e.ignore()

    # ------------------------------------------------------------ aide --
    def aide(self) -> None:
        QMessageBox.information(self, "Aide — syntaxe", """
<h3>Formules</h3>
<table cellspacing="6">
<tr><td><b>Connecteur</b></td><td><b>Saisie</b></td><td><b>Symbole</b></td></tr>
<tr><td>Négation</td><td><code>~</code></td><td>¬</td></tr>
<tr><td>Et</td><td><code>&amp;</code></td><td>∧</td></tr>
<tr><td>Ou</td><td><code>|</code></td><td>∨</td></tr>
<tr><td>Implication</td><td><code>-&gt;</code></td><td>→</td></tr>
<tr><td>Équivalence</td><td><code>&lt;-&gt;</code></td><td>↔</td></tr>
<tr><td>Vrai / Faux</td><td><code>true</code> / <code>false</code></td><td>⊤ / ⊥</td></tr>
</table>
<p>Atomes : <code>p</code>, <code>Q</code>, <code>Oiseau(tweety)</code>, <code>R(x,y)</code>.<br>
Priorités : ¬ &gt; ∧ &gt; ∨ &gt; → &gt; ↔.</p>
<h3>Défauts</h3>
<p><code>prérequis : just1, just2 / conséquent</code><br>
Le prérequis peut être vide : <code>: A / ¬A</code>.</p>
<h3>Astuces</h3>
<p>Double-clic sur un élément pour le modifier · Échap annule · Suppr supprime ·
F5 génère les extensions · Entrée dans le champ φ lance le test sceptique.</p>
""")