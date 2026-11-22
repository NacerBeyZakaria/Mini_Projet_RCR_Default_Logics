# -*- coding: utf-8 -*-
"""
main.py — point d'entrée : lance l'interface « Logique des défauts ».

    python main.py
"""
import sys

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication

from interface import FenetrePrincipale


def main() -> int:
    sys.setrecursionlimit(5000)          # DPLL récursif sur de grandes formules
    app = QApplication(sys.argv)
    app.setApplicationName("Logique des défauts")
    app.setStyle("Fusion")               # rendu identique sur Windows / macOS / Linux
    police = QFont()
    police.setPointSizeF(10)
    app.setFont(police)
    fenetre = FenetrePrincipale()
    fenetre.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())