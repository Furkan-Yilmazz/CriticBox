"""affiche la page des films ou celle des jeux."""

from customtkinter import CTk

from films import FilmsPage
from games import GamesPage
from authentification import AuthentificationApp

PAGES = {"film": FilmsPage, "jeu": GamesPage}


class App(CTk):
    def __init__(self, start="film"):
        super().__init__()

        self.geometry("1100x700")
        self.pages = {}
        self.current = None

        self.show(start)

    def refresh_all(self):
        for page in self.pages.values():
            page.refresh_favorites()

    def show(self, kind):
        if kind == self.current:
            return
        if self.current:
            self.pages[self.current].pack_forget()
        if kind not in self.pages:
            self.pages[kind] = PAGES[kind](self, self.show)
        page = self.pages[kind]
        page.pack(fill="both", expand=True)
        self.title(page.cfg["window_title"])
        self.current = kind


def run(start="film"):
    # Afficher la grande fenêtre d'authentification
    auth = AuthentificationApp()
    auth.mainloop()

    # Afficher le catalogue uniquement après connexion
    if auth.connected:
        App(start).mainloop()

if __name__ == "__main__":
    run("film")
