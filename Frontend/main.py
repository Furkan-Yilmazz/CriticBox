"""Fenêtre principale de GAMES & FILMS."""

from customtkinter import *

from films import FilmsPage
from games import GamesPage
from authentification import AuthentificationPage

set_appearance_mode("dark")

PAGES = {
    "film": FilmsPage,
    "jeu": GamesPage
}


class App(CTk):

    def __init__(self, start="film"):
        super().__init__()

        self.pages = {}
        self.current = None
        self.auth = None
        self.kind = start

        self.geometry("1200x800")
        self.minsize(1000, 650)

        self.show_auth()          # on commence par l'authentification

    # ----- authentification -----
    def show_auth(self):
        if self.current is not None:
            self.current.pack_forget()
            self.current = None

        if self.auth is None:
            self.auth = AuthentificationPage(self, self.auth_done)
        else:
            self.auth.afficher_connexion()

        self.auth.pack(fill="both", expand=True)

    def auth_done(self, connected, guest):
        self.auth.pack_forget()
        self.refresh_all()        # met à jour les cœurs / listes si connecté
        self.show(self.kind)

    # ----- catalogue -----
    def show(self, kind):
        if self.current is not None:
            self.current.pack_forget()

        self.kind = kind

        if kind not in self.pages:
            self.pages[kind] = PAGES[kind](self, self.show)

        self.current = self.pages[kind]
        self.current.pack(fill="both", expand=True)

        self.title(self.current.cfg["window_title"])

    def refresh_all(self):
        for page in self.pages.values():
            page.refresh_favorites()


def run(start="film"):
    App(start).mainloop()


if __name__ == "__main__":
    run("film")