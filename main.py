"""
Auteur: Thomas,Furkan(commentaires)
Version: 2.0

Fenêtre principale de GAMES & FILMS.

Point d'entrée de l'appli : lancer avec « python main.py » depuis ce dossier.
Structure du projet :
    backend/   -> db.py (accès Supabase) + db.env (clés, à ne jamais partager)
    frontend/  -> toutes les pages et fenêtres de l'interface
"""

import os
import sys

# Les fichiers sont rangés dans backend/ et frontend/ : on ajoute ces deux
# dossiers au chemin de recherche de Python pour que « import db »,
# « from catalogue import Page », etc. continuent de fonctionner.
_RACINE = os.path.dirname(os.path.abspath(__file__))
for _dossier in ("backend", "frontend"):
    sys.path.insert(0, os.path.join(_RACINE, _dossier))

from customtkinter import *

from films import FilmsPage
from games import GamesPage
from authentification import AuthentificationApp

set_appearance_mode("dark")

# Associe le "kind" d'une page à sa classe : permet de créer la bonne page
# à partir d'un simple texte ("film" ou "jeu")
PAGES = {
    "film": FilmsPage,
    "jeu": GamesPage
}


class App(CTk):
    """Fenêtre unique de l'appli : elle affiche tour à tour l'authentification,
    la page des films et la page des jeux."""

    def __init__(self, start="film"):
        super().__init__()

        self.pages = {}        # pages déjà créées (cache : on ne les recrée pas)
        self.current = None    # page actuellement affichée
        self.start = start     # page à ouvrir après l'authentification

        self.geometry("1200x800")
        self.minsize(1000, 650)

        # Au démarrage on affiche la page de connexion / inscription ;
        # open_app sera appelée quand l'utilisateur est connecté (ou invité)
        self.auth = AuthentificationApp(self, self.open_app)
        self.auth.pack(fill="both", expand=True)

    def open_app(self):
        # appelée par la page d'authentification (après un petit délai)
        if self.auth is not None:
            self.auth.destroy()   # on supprime l'écran d'authentification
            self.auth = None
        self.show(self.start)     # et on affiche le catalogue

    def show(self, kind):
        """Affiche la page "film" ou "jeu" (appelée aussi par la bascule FILMS/JEUX)."""

        # on cache la page actuelle sans la détruire (pour garder son état)
        if self.current is not None:
            self.current.pack_forget()

        # première visite de cette page : on la crée, puis on la garde en mémoire
        if kind not in self.pages:
            self.pages[kind] = PAGES[kind](self, self.show)

        self.current = self.pages[kind]
        self.current.pack(fill="both", expand=True)

        self.title(self.current.cfg["window_title"])

    def refresh_all(self):
        """Rafraîchit toutes les pages (après une connexion / déconnexion :
        les favoris et le bouton profil changent)."""
        for page in self.pages.values():
            page.refresh_favorites()


def run(start="film"):
    """Lance l'application."""
    app = App(start)
    app.mainloop()   # boucle principale : garde la fenêtre ouverte


if __name__ == "__main__":
    run("film")
