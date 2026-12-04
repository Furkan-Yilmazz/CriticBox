"""Fenêtre principale de GAMES & FILMS."""

from customtkinter import *

from films import FilmsPage
from games import GamesPage
from authentification import AuthentificationApp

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

        self.geometry("1200x800")
        self.minsize(1000, 650)

        self.show(start)

    def show(self, kind):

        if self.current is not None:
            self.current.pack_forget()

        if kind not in self.pages:
            self.pages[kind] = PAGES[kind](self, self.show)

        self.current = self.pages[kind]
        self.current.pack(fill="both", expand=True)

        self.title(self.current.cfg["window_title"])

    def refresh_all(self):
        for page in self.pages.values():
            page.refresh_favorites()


def run(start="film"):

    auth = AuthentificationApp()
    auth.mainloop()

    if auth.connected or getattr(auth, "guest", False):
        app = App(start)
        app.mainloop()


if __name__ == "__main__":
    run("film")
