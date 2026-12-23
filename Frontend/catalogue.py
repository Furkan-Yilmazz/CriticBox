"""
Auteur: Thomas,Furkan(commentaires,correction des bugs)
Version: 2.0
Page catalogue commune aux films et aux jeux."""

import queue
import random
import threading

from customtkinter import *

import db
from fiche import Fiche
from authentification import AuthentificationApp
from profil import ProfilPage
from theme import BG, COVER_SIZE, GREY, PANEL, RED, download_image, placeholder

set_appearance_mode("dark")

# ───────────────────────── Sidebar (menu de gauche) ─────────────────────────

class Sidebar(CTkFrame):
    """Menu latéral : logo, bascule FILMS/SERIES/JEUX, recherche et boutons de filtre.
    Il ne contient aucune logique : chaque bouton appelle une fonction (on_...)
    fournie par la Page."""

    def __init__(self, master, cfg, on_search, on_home, on_random, on_favorites,
                 on_later, on_switch):
        super().__init__(master, width=200, fg_color="#121212", corner_radius=0)
        self.pack_propagate(False)   # garde la largeur de 200 px quoi qu'il y ait dedans

        # Logo (texte différent pour les films et les jeux, lu dans cfg)
        CTkLabel(self, text=cfg["logo"], font=("Impact", 35),
                 text_color=RED).pack(pady=(30, 10))

        # Bascule FILMS / JEUX : deux boutons créés dans une boucle
        toggle = CTkFrame(self, fg_color=PANEL, corner_radius=8)
        toggle.pack(padx=14, pady=(5, 10), fill="x")
        toggle.grid_columnconfigure((0, 1), weight=1)
        for col, (kind, text) in enumerate((("film", "FILMS/SERIES"), ("jeu", "JEUX"))):
            # le bouton du type affiché actuellement est rouge ("actif")
            actif = kind == cfg["kind"]
            CTkButton(toggle, text=text, height=26, corner_radius=8,
                      fg_color=RED if actif else "transparent",
                      hover_color="#c70022" if actif else GREY,
                      text_color="white" if actif else "#cccccc",
                      font=("Arial", 10, "bold"),
                      command=lambda k=kind: on_switch(k)   # k=kind fige la valeur
                      ).grid(row=0, column=col, padx=3, pady=3, sticky="ew")

        # Recherche : le filtre se met à jour à chaque lettre tapée
        self.search_entry = CTkEntry(self, placeholder_text=cfg["search_hint"],
                                     height=30, corner_radius=6, fg_color=PANEL,
                                     border_width=0, font=("Arial", 10))
        self.search_entry.pack(padx=14, pady=5, fill="x")
        self.search_entry.bind("<KeyRelease>",
                               lambda e: on_search(self.search_entry.get()))

        # Boutons de navigation / filtres
        self.btn_home = CTkButton(self, text="ACCUEIL", height=32, corner_radius=6,
                                  fg_color=RED, hover_color="#c70022",
                                  font=("Arial", 11, "bold"), command=on_home)
        self.btn_home.pack(padx=14, pady=5, fill="x")

        CTkButton(self, text="AU HASARD", height=32, corner_radius=6,
                  fg_color=GREY, hover_color="#3a3a3a",
                  font=("Arial", 11, "bold"), command=on_random
                  ).pack(padx=14, pady=5, fill="x")

        self.btn_fav = CTkButton(self, text="♥  MES FAVORIS", height=32, corner_radius=6,
                                 fg_color=GREY, hover_color="#3a3a3a",
                                 font=("Arial", 11, "bold"), command=on_favorites)
        self.btn_fav.pack(padx=14, pady=5, fill="x")

        self.btn_later = CTkButton(self, text=cfg["later_label"], height=32, corner_radius=6,
                                   fg_color=GREY, hover_color="#3a3a3a",
                                   font=("Arial", 11, "bold"), command=on_later)
        self.btn_later.pack(padx=14, pady=5, fill="x")

    # Les trois fonctions suivantes colorent en rouge le bouton de la vue active
    # et remettent les autres en gris.
    def set_home_active(self, active):
        self.btn_home.configure(fg_color=RED if active else GREY,
                                hover_color="#c70022" if active else "#3a3a3a")

    def set_favorites_active(self, active):
        self.btn_fav.configure(fg_color=RED if active else GREY,
                               hover_color="#c70022" if active else "#3a3a3a")

    def set_later_active(self, active):
        self.btn_later.configure(fg_color=RED if active else GREY,
                                 hover_color="#c70022" if active else "#3a3a3a")


# ───────────────────────── Carte (film ou jeu) ─────────────────────────
class Card(CTkFrame):
    """Une carte de la grille : affiche, cœur des favoris, titre et infos."""

    def __init__(self, master, cfg, item, is_favorite, on_open, on_heart):
        super().__init__(master, width=150, fg_color=PANEL, corner_radius=8)
        self.item = item                               # ligne complète de la base
        self.item_id = item.get(cfg["id_key"])         # id_film ou id_jeu
        self.title = item.get(cfg["title_key"]) or ""
        self.is_favorite = is_favorite
        self.poster = None                             # image réelle (une fois téléchargée)

        # Affiche : image grise + titre en attendant le téléchargement
        self.cover = CTkLabel(
            self, text=self.title, compound="center",
            image=CTkImage(placeholder(), size=COVER_SIZE),
            font=("Arial", 13, "bold"), text_color="white", wraplength=100
        )
        self.cover.pack(padx=10, pady=(10, 8))

        # Cœur posé par-dessus l'affiche (place = position libre en pixels)
        self.heart_btn = CTkButton(self, text="♡", width=22, height=22, corner_radius=11,
                                   fg_color="#0f0f0f", hover_color=GREY, font=("Arial", 12),
                                   command=lambda: on_heart(self))
        self.heart_btn.place(x=COVER_SIZE[0] - 14, y=18)
        self.set_favorite(is_favorite)

        self.name_label = CTkLabel(self, text=self.title, font=("Arial", 11, "bold"),
                                   text_color="white", wraplength=130)
        self.name_label.pack(pady=(0, 2))

        # cfg["infos"] est une fonction propre aux films / jeux (voir films.py / games.py)
        self.info_label = CTkLabel(self, text=cfg["infos"](item), font=("Arial", 9),
                                   text_color="#9a9a9a")
        self.info_label.pack(pady=(0, 10))

        # Un clic n'importe où sur la carte (sauf le cœur) ouvre la fiche
        for widget in (self, self.cover, self.name_label, self.info_label):
            widget.bind("<Button-1>", lambda e: on_open(self))

    def set_favorite(self, value):
        """Met à jour le cœur : ♥ rouge si favori, ♡ blanc sinon."""
        self.is_favorite = value
        self.heart_btn.configure(text="♥" if value else "♡",
                                 text_color=RED if value else "white")

    def set_poster(self, pil_image):
        """Remplace l'image grise par la vraie affiche."""
        self.poster = pil_image
        self.cover.configure(image=CTkImage(pil_image, size=COVER_SIZE), text="")


# ───────────────────────── Page principale ─────────────────────────
class Page(CTkFrame):
    """Page complète (sidebar + grille de cartes). Le même code sert pour les films
    et les jeux : seul le dictionnaire `cfg` change (voir films.py et games.py)."""

    COLUMNS = 5   # nombre de cartes par ligne

    def __init__(self, master, cfg, on_switch):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.cfg = cfg
        self.fiche = None            # fenêtre de détails ouverte (ou None)
        self.auth = None             # écran d'authentification superposé (ou None)
        self.profil = None           # page profil superposée (ou None)
        self.only_favs = False       # True = on n'affiche que les favoris
        self.only_later = False      # True = on n'affiche que la liste "plus tard"
        self.later_ids = set()       # ids présents dans la liste "plus tard"
        self.query = ""              # texte de la recherche
        self.cards = []              # toutes les cartes créées
        self.visible = []            # cartes actuellement affichées (après filtres)
        self.pending = 0             # nombre d'affiches pas encore téléchargées
        self.poster_queue = queue.Queue()   # file où le thread dépose les images

        # Menu de gauche : on lui passe les fonctions à appeler pour chaque bouton
        self.sidebar = Sidebar(self, cfg, self.on_search, self.go_home, self.random_item,
                               self.toggle_favorites_view, self.toggle_later_view, on_switch)
        self.sidebar.pack(side="left", fill="y")

        main = CTkFrame(self, fg_color=BG, corner_radius=0)
        main.pack(side="left", fill="both", expand=True)

        # En-tête : titre à gauche, bouton profil / connexion à droite
        header = CTkFrame(main, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(25, 0))
        CTkLabel(header, text=cfg["heading"], font=("Arial", 24, "bold"),
                 text_color="white").pack(side="left")
        self.profile_btn = CTkButton(header, text="", command=self.show_profile)
        self.profile_btn.pack(side="right", anchor="n")
        self.update_profile_button()

        # Sous-titre : compteur de résultats ou message d'information
        self.subtitle = CTkLabel(main, text="Chargement...", font=("Arial", 11),
                                 text_color="#9a9a9a")
        self.subtitle.pack(anchor="w", padx=25, pady=(0, 12))

        # Zone défilante qui contient la grille de cartes
        self.grid_frame = CTkScrollableFrame(main, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=(25, 10), pady=(0, 10))

        # On charge les données 100 ms après l'affichage : la fenêtre apparaît d'abord
        self.after(100, self.load)

    # ───────── chargement ─────────
    def load(self):
        """Charge le catalogue depuis Supabase et crée une carte par film / jeu."""
        items = self.cfg["loader"]()                       # get_films ou get_games
        favs = db.get_favorites(self.cfg["kind"])
        self.later_ids = db.get_watchlist(self.cfg["kind"])
        for item in items:
            card = Card(self.grid_frame, self.cfg, item,
                        item.get(self.cfg["id_key"]) in favs,
                        self.open_fiche, self.on_heart)
            self.cards.append(card)
        self.refresh_grid()

        if items:
            self.pending = len(items)
            # Les affiches sont téléchargées dans un thread séparé pour que
            # l'interface ne se fige pas
            threading.Thread(target=self._download_posters, args=(items,),
                             daemon=True).start()
            self.after(100, self._poll_posters)

    def _download_posters(self, items):
        """(Thread) Télécharge les affiches une à une et les dépose dans la file."""
        for index, item in enumerate(items):
            url = item.get("image_url")
            self.poster_queue.put((index, download_image(url) if url else None))

    def _poll_posters(self):
        """(Interface) Vérifie la file toutes les 150 ms et affiche les nouvelles affiches.
        On ne touche pas à l'interface depuis le thread : tkinter ne le supporte pas."""
        try:
            while True:
                index, img = self.poster_queue.get_nowait()
                self.pending -= 1
                if img is not None:
                    self.cards[index].set_poster(img)
        except queue.Empty:
            pass    # la file est vide pour l'instant : normal
        if self.pending > 0:     # il reste des affiches à venir : on revérifie plus tard
            self.after(150, self._poll_posters)

    # ───────── grille, recherche, favoris ─────────
    def refresh_grid(self):
        """Réaffiche la grille en appliquant la recherche et les filtres actifs."""
        q = self.query.lower().strip()
        # une carte est visible si elle passe les trois tests : texte, favoris, "plus tard"
        self.visible = [c for c in self.cards
                        if q in c.title.lower()
                        and (c.is_favorite or not self.only_favs)
                        and (c.item_id in self.later_ids or not self.only_later)]
        # on retire toutes les cartes de la grille, puis on repose les visibles
        for card in self.cards:
            card.grid_forget()
        for i, card in enumerate(self.visible):
            # i // 5 = numéro de ligne, i % 5 = numéro de colonne
            card.grid(row=i // self.COLUMNS, column=i % self.COLUMNS,
                      padx=(0, 12), pady=(0, 12))

        # Texte du sous-titre selon la situation
        n = len(self.visible)
        if not self.cards:
            text = "Aucun élément trouvé (vérifie la connexion Supabase)"
        elif self.only_favs:
            text = f"{n} favori(s)" if n else "Aucun favori pour l'instant"
        elif self.only_later:
            text = f"{n} dans ta liste" if n else "Ta liste est vide pour l'instant"
        elif q:
            text = f"{n} résultat(s) sur {len(self.cards)}"
        else:
            text = f"{n} {self.cfg['plural']} dans votre collection"
        self.subtitle.configure(text=text, text_color="#9a9a9a")
        self.sidebar.set_home_active(not (self.only_favs or self.only_later))

    def notice(self, text):
        """Affiche un message en rouge dans le sous-titre pendant 2,5 secondes."""
        self.subtitle.configure(text=text, text_color=RED)
        self.after(2500, self.refresh_grid)

    def go_home(self):
        """Bouton ACCUEIL : supprime tous les filtres et vide la recherche."""
        self.only_favs = self.only_later = False
        self.query = ""
        self.sidebar.search_entry.delete(0, "end")
        self.sidebar.set_favorites_active(False)
        self.sidebar.set_later_active(False)
        self.refresh_grid()

    def on_search(self, text):
        """Appelée à chaque lettre tapée dans la barre de recherche."""
        self.query = text
        self.refresh_grid()

    def toggle_favorites_view(self):
        """Bouton MES FAVORIS : active / désactive le filtre (connexion requise)."""
        if not self.only_favs and db.current_user_id() is None:
            self.notice("Connecte-toi pour voir tes favoris (bouton 👤 en haut à droite).")
            return
        self.only_favs = not self.only_favs
        self.only_later = False     # les deux filtres ne se combinent pas
        self.sidebar.set_favorites_active(self.only_favs)
        self.sidebar.set_later_active(False)
        self.refresh_grid()

    def toggle_later_view(self):
        """Bouton "À VOIR / À JOUER PLUS TARD" : même principe que les favoris."""
        if not self.only_later and db.current_user_id() is None:
            self.notice("Connecte-toi pour voir ta liste (bouton 👤 en haut à droite).")
            return
        self.only_later = not self.only_later
        self.only_favs = False
        self.sidebar.set_later_active(self.only_later)
        self.sidebar.set_favorites_active(False)
        self.refresh_grid()

    def on_heart(self, card):
        """Clic sur le cœur d'une carte : ajoute / retire le favori."""
        if db.current_user_id() is None:
            self.notice("Connecte-toi pour utiliser les favoris (bouton 👤 en haut à droite).")
            return
        state = db.toggle_favorite(self.cfg["kind"], card.item_id)
        if state is None:     # None = erreur côté base de données
            self.notice("Erreur : favori non modifié.")
            return
        card.set_favorite(state)
        if self.only_favs:    # dans la vue favoris, la carte doit disparaître
            self.refresh_grid()

    def random_item(self):
        """Bouton AU HASARD : ouvre la fiche d'un film / jeu tiré au sort
        parmi ceux affichés (ou parmi tous si rien n'est affiché)."""
        pool = self.visible or self.cards
        if pool:
            self.open_fiche(random.choice(pool))

    # ───────── fenêtres ─────────
    def open_fiche(self, card):
        """Ouvre la fenêtre de détails d'une carte."""
        # une seule fiche à la fois : si elle est déjà ouverte, on lui redonne le focus
        if self.fiche is not None and self.fiche.winfo_exists():
            self.fiche.focus()
            return

        # Fonctions de rappel : la fiche les appelle quand l'utilisateur
        # change un favori ou la liste "plus tard", pour mettre la page à jour
        def favorite_changed(state, c=card):
            c.set_favorite(state)
            if self.only_favs:
                self.refresh_grid()

        def later_changed(state, c=card):
            if state:
                self.later_ids.add(c.item_id)
            else:
                self.later_ids.discard(c.item_id)
            if self.only_later:
                self.refresh_grid()

        self.fiche = Fiche(self.winfo_toplevel(), self.cfg, card.item,
                           card.is_favorite, favorite_changed,
                           card.item_id in self.later_ids, later_changed)

    def update_profile_button(self):
        """« SE CONNECTER » si invité, avatar 👤 si connecté."""
        if db.current_user_id() is None:
            self.profile_btn.configure(
                text="SE CONNECTER", width=120, height=36, corner_radius=8,
                fg_color=RED, hover_color="#c70022", font=("Arial", 11, "bold"))
        else:
            self.profile_btn.configure(
                text="👤", width=36, height=36, corner_radius=18,
                fg_color="#3a3a3a", hover_color="#4a4a4a", font=("Arial", 14))

    def show_profile(self):
        """Clic sur le bouton en haut à droite : affiche l'authentification (invité)
        ou la page profil (connecté), par-dessus toute la fenêtre."""
        top = self.winfo_toplevel()   # la fenêtre principale (App)

        # ── Pas connecté : page d'authentification par-dessus la fenêtre ──
        if db.current_user_id() is None:
            if self.auth is not None and self.auth.winfo_exists():
                return     # déjà affichée

            def success():
                # délai : laisse finir l'animation du bouton cliqué
                def finish():
                    if self.auth is not None and self.auth.winfo_exists():
                        self.auth.destroy()
                    self.auth = None
                    self.after_auth()     # rafraîchit favoris + bouton profil
                self.after(150, finish)

            auth = AuthentificationApp(top, success)
            # place(relwidth=1, relheight=1) = recouvre toute la fenêtre
            auth.place(relx=0, rely=0, relwidth=1, relheight=1)
            auth.lift()      # la met au premier plan
            self.auth = auth
            return

        # ── Connecté : page « Mon profil » par-dessus la fenêtre ──
        if self.profil is not None and self.profil.winfo_exists():
            return

        def close_profil():
            if self.profil is not None and self.profil.winfo_exists():
                self.profil.destroy()
            self.profil = None

        def logout():
            db.sign_out()
            close_profil()
            self.after_auth()

        page = ProfilPage(top, on_back=close_profil, on_logout=logout)
        page.place(relx=0, rely=0, relwidth=1, relheight=1)
        page.lift()
        self.profil = page

    def after_auth(self):
        """Après une connexion / déconnexion : rafraîchit toutes les pages si possible
        (App.refresh_all), sinon seulement celle-ci."""
        refresh = getattr(self.winfo_toplevel(), "refresh_all", None)
        if refresh:
            refresh()
        else:
            self.refresh_favorites()

    def refresh_favorites(self):
        """Met à jour le bouton profil, les cœurs et la liste "plus tard"
        selon l'utilisateur actuellement connecté."""
        self.update_profile_button()
        favs = db.get_favorites(self.cfg["kind"])
        for card in self.cards:
            card.set_favorite(card.item_id in favs)
        self.later_ids = db.get_watchlist(self.cfg["kind"])
        # déconnecté : on quitte les vues "favoris" / "plus tard"
        if db.current_user_id() is None:
            self.only_favs = self.only_later = False
            self.sidebar.set_favorites_active(False)
            self.sidebar.set_later_active(False)
        self.refresh_grid()
