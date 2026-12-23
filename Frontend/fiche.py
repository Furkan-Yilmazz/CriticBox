"""
Auteur: Thomas,Furkan
Version: 2.2
Fenêtre de détails d'un film ou d'un jeu (même code pour les deux)."""

import threading
import webbrowser
from urllib.parse import quote_plus

from customtkinter import *

import db
from theme import POSTER_SIZE, RED, download_image, placeholder

# Couleurs propres à cette fenêtre
STAR_ON = "#ffc400"     # étoile allumée (jaune)
STAR_OFF = "#555555"    # étoile éteinte (gris)
BTN = "#292929"
BTN_HOVER = "#3b3b3b"


class Fiche(CTkToplevel):
    """Fenêtre secondaire (popup) affichant tous les détails d'un film / jeu :
    affiche, infos, note, commentaire, critiques des autres, boutons d'action."""

    W, H = 970, 1080   # taille de la fenêtre

    def __init__(self, master, cfg, item, is_favorite, on_favorite,
                 in_later=False, on_later=None):
        """
        cfg         : configuration films / jeux (voir films.py / games.py)
        item        : ligne de la base (dictionnaire) du film / jeu
        is_favorite : True si déjà en favori
        on_favorite : fonction appelée quand le favori change
        in_later    : True si déjà dans la liste "plus tard"
        on_later    : fonction appelée quand cette liste change
        """
        super().__init__(master)
        self.cfg = cfg
        self.item = item
        self.kind = cfg["kind"]
        self.item_id = item[cfg["id_key"]]
        self.titre = item.get(cfg["title_key"]) or ""
        self.is_favorite = is_favorite
        self.on_favorite = on_favorite
        self.in_later = in_later
        self.on_later = on_later
        self.poster_result = None  # None = en cours, False = échec, sinon image

        self.title(self.titre)
        self.resizable(True, True)
        self.configure(fg_color="#101112")
        self.transient(master)    # la fiche reste au-dessus de la fenêtre principale
        # On centre la fiche sur la fenêtre principale
        self.geometry(f"{self.W}x{self.H}+400+0")
        # grab_set (bloque la fenêtre principale) est fait avec un léger délai,
        # sinon la fenêtre n'est pas encore visible et l'appel échoue
        self.after(150, self._take_focus)

        contenu = CTkFrame(self, fg_color="transparent")
        contenu.pack(fill="both", expand=True, padx=20, pady=20)
        contenu.grid_columnconfigure(1, weight=1)   # la colonne de droite s'étire
        contenu.grid_rowconfigure(0, weight=1)

        # ── Affiche (à gauche) ──
        # image grise + titre en attendant le téléchargement de la vraie affiche
        self.poster = CTkLabel(
            contenu, text=self.titre, compound="center",
            image=CTkImage(placeholder(POSTER_SIZE), size=POSTER_SIZE),
            font=("Arial", 16, "bold"), text_color="white", wraplength=150
        )
        self.poster.grid(row=0, column=0, padx=(0, 22), sticky="n")

        # ── Informations (à droite) ──
        infos = CTkFrame(contenu, fg_color="transparent")
        infos.grid(row=0, column=1, sticky="nsew")

        CTkLabel(infos, text=self.titre.upper(), font=("Arial", 21, "bold"),
                 text_color="white", anchor="w", wraplength=480, justify="left"
                 ).pack(fill="x", pady=(0, 10))

        # cfg["fields"] renvoie la liste des lignes (réalisateur, durée... ou
        # développeur, éditeur...) : une fonction différente pour films et jeux
        for label, value in cfg["fields"](item):
            self._info(infos, label, value or "—")

        # ── Note moyenne de tous les utilisateurs ──
        CTkLabel(infos, text="NOTE MOYENNE", text_color="#aaaaaa",
                 font=("Arial", 9), anchor="w").pack(fill="x", pady=(3, 0))
        self.avg_label = CTkLabel(infos, text="", text_color="white",
                                  font=("Arial", 12, "bold"), anchor="w")
        self.avg_label.pack(fill="x")
        self.update_average()

        # ── Étoiles de notation ──
        CTkLabel(infos, text="TA NOTE (CLIQUE SUR UNE ÉTOILE)", text_color="#aaaaaa",
                 font=("Arial", 10), anchor="w").pack(fill="x", pady=(8, 0))
        etoiles = CTkFrame(infos, fg_color="transparent")
        etoiles.pack(anchor="w", pady=(0, 8))
        self.stars = []
        for n in range(1, 6):   # 5 boutons étoiles, numérotés de 1 à 5
            star = CTkButton(etoiles, text="★", width=29, height=30,
                             fg_color="transparent", hover_color=BTN,
                             text_color=STAR_OFF, font=("Arial", 23),
                             command=lambda v=n: self.rate(v))   # v=n fige la valeur
            star.pack(side="left", padx=(0, 1))
            self.stars.append(star)
        self.note_label = CTkLabel(etoiles, text="", text_color="white", font=("Arial", 11))
        self.note_label.pack(side="left", padx=(8, 0))

        # Si l'utilisateur a déjà noté ce titre, on pré-sélectionne sa note
        note = 0
        self.selected_note = 0
        if db.current_user_id() is not None:
            review = db.get_user_review(self.kind, self.item_id)
            if review:
                note = review.get("note") or 0
                self.selected_note = note
        self.show_note(note)

        # ── Plateformes (jeux uniquement) ──
        tags = cfg["tags"](item)    # liste vide pour les films : bloc ignoré
        if tags:
            CTkLabel(infos, text=cfg["tags_label"], text_color="#aaaaaa",
                     font=("Arial", 10), anchor="w").pack(fill="x", pady=(2, 4))
            ligne = CTkFrame(infos, fg_color="transparent")
            ligne.pack(anchor="w", pady=(0, 8))
            for nom in tags:   # une pastille arrondie par plateforme
                CTkLabel(ligne, text=nom, fg_color="#292b2d", corner_radius=14,
                         text_color="white", font=("Arial", 10), padx=10, pady=5
                         ).pack(side="left", padx=(0, 6))

        # ── Description ──
        CTkLabel(infos, text="DESCRIPTION", text_color="#aaaaaa",
                 font=("Arial", 10), anchor="w").pack(fill="x", pady=(2, 2))
        CTkLabel(infos, text=item.get(cfg["desc_key"]) or "Pas de description.",
                 text_color="#dddddd", font=("Arial", 11), wraplength=480,
                 justify="left", anchor="w").pack(fill="x", pady=(0, 10))

        # ── Zone de commentaire + bouton de publication ──
        CTkLabel(
            infos,
            text="TON COMMENTAIRE",
            text_color="#aaaaaa",
            font=("Arial", 10),
            anchor="w"
        ).pack(fill="x", pady=(5, 2))
        self.comment_box = CTkTextbox(
            infos,
            height=80,
            fg_color="#1a1a1a",
            text_color="white"
        )
        self.comment_box.pack(fill="x", pady=(0, 5))
        # on pré-remplit avec le commentaire déjà écrit par l'utilisateur
        if db.current_user_id() is not None:
            review = db.get_user_review(self.kind, self.item_id)
            if review and review.get("commentaire"):
                self.comment_box.insert("1.0", review["commentaire"])
        CTkButton(
            infos,
            text="PUBLIER LA CRITIQUE",
            height=32,
            fg_color=RED,
            hover_color="#c70022",
            command=self.publish_review
        ).pack(fill="x", pady=(0, 8))

        # ── Critiques des autres utilisateurs ──
        CTkLabel(
            infos,
            text="CRITIQUES DES UTILISATEURS",
            text_color="#aaaaaa",
            font=("Arial", 10),
            anchor="w"
        ).pack(fill="x", pady=(5, 2))
        self.reviews_frame = CTkScrollableFrame(
            infos,
            height=150,
            fg_color="#151515"
        )
        self.reviews_frame.pack(fill="x", pady=(0, 5))
        # (le second pack remplace le premier : la zone prend toute la place restante)
        self.reviews_frame.pack(fill="both", expand=True, pady=(0, 5))
        self.load_reviews()

        # ── Boutons du bas ──
        CTkButton(infos, text="FERMER", height=30, fg_color=BTN, hover_color=BTN_HOVER,
                  border_width=1, border_color="#555555", command=self.destroy
                  ).pack(fill="x", pady=3)
        # Le texte de ces deux boutons change selon l'état (voir _update_..._button)
        self.later_btn = CTkButton(infos, text="", height=30, fg_color=BTN,
                                   hover_color=BTN_HOVER, command=self.toggle_later)
        self.later_btn.pack(fill="x", pady=3)
        self._update_later_button()
        self.fav_btn = CTkButton(infos, text="", height=30, fg_color=BTN,
                                 hover_color=BTN_HOVER, command=self.toggle_fav)
        self.fav_btn.pack(fill="x", pady=3)
        self._update_fav_button()
        CTkButton(infos, text=cfg["trailer_text"], height=32, fg_color=RED,
                  hover_color="#c70022", command=self.open_trailer
                  ).pack(fill="x", pady=(5, 0))

        # Ligne de message (erreurs, confirmations)
        self.status = CTkLabel(infos, text="", text_color="#9a9a9a",
                               font=("Arial", 11), anchor="w")
        self.status.pack(fill="x", pady=(8, 0))

        # Affiche en grand, téléchargée en arrière-plan
        url = item.get("image_url")
        if url:
            threading.Thread(target=self._download, args=(url,), daemon=True).start()
            self.after(150, self._wait_poster)

    # ───────── affichage ─────────
    @staticmethod
    def _info(parent, label, value):
        """Affiche un bloc « petit libellé gris + valeur en gras »."""
        bloc = CTkFrame(parent, fg_color="transparent")
        bloc.pack(fill="x", pady=3)
        CTkLabel(bloc, text=label, text_color="#aaaaaa", font=("Arial", 9),
                 anchor="w").pack(fill="x")
        CTkLabel(bloc, text=value, text_color="white", font=("Arial", 12, "bold"),
                 anchor="w").pack(fill="x")

    def say(self, text):
        """Affiche un message en bas de la fiche."""
        self.status.configure(text=text)

    def update_average(self):
        """Affiche la moyenne des notes et le nombre d'avis."""
        moyenne, n = db.get_average(self.kind, self.item_id)
        if n:
            self.avg_label.configure(
                text=f"★ {moyenne:.1f} / 5  ({n} avis)".replace(".", ","))
        else:
            self.avg_label.configure(text="Pas encore de note")

    def show_note(self, note):
        """Allume les `note` premières étoiles et met à jour le texte « 4 / 5 »."""
        for i, star in enumerate(self.stars, start=1):
            star.configure(text_color=STAR_ON if i <= note else STAR_OFF)
        self.note_label.configure(text=f"{note} / 5" if note else "pas encore noté")

    def _update_fav_button(self):
        """Adapte le texte du bouton favoris à l'état actuel."""
        self.fav_btn.configure(
            text="♥ RETIRER DES FAVORIS" if self.is_favorite else "♡ AJOUTER AUX FAVORIS"
        )

    def _update_later_button(self):
        """Adapte le texte du bouton « plus tard » à l'état actuel."""
        self.later_btn.configure(
            text=self.cfg["later_in"] if self.in_later else self.cfg["later_text"]
        )

    def _take_focus(self):
        """Rend la fiche modale : la fenêtre principale est bloquée tant qu'elle est ouverte."""
        try:
            self.grab_set()
            self.focus()
        except Exception:
            pass   # la fiche a pu être fermée pendant le délai

    # ───────── affiche ─────────
    def _download(self, url):
        """(Thread) Télécharge l'affiche. Le résultat est lu par _wait_poster."""
        img = download_image(url, POSTER_SIZE)
        self.poster_result = img if img is not None else False

    def _wait_poster(self):
        """(Interface) Vérifie toutes les 150 ms si l'affiche est arrivée."""
        try:
            if self.poster_result is None:            # pas encore finie : on réessaie
                self.after(150, self._wait_poster)
            elif self.poster_result is not False:     # image reçue : on l'affiche
                self.poster.configure(
                    image=CTkImage(self.poster_result, size=POSTER_SIZE), text=""
                )
        except Exception:
            pass  # la fenêtre a été fermée entre-temps

    # ───────── actions ─────────
    def _logged(self):
        """Vérifie que l'utilisateur est connecté ; sinon affiche un message."""
        if db.current_user_id() is None:
            self.say("Connecte-toi pour utiliser cette fonction.")
            return False
        return True

    def rate(self, n):
        """Clic sur une étoile : on retient la note, elle sera enregistrée
        seulement au clic sur « PUBLIER LA CRITIQUE »."""
        if not self._logged():
            return

        self.selected_note = n
        self.show_note(n)
        self.say(f"Note sélectionnée : {n}/5. Clique sur PUBLIER LA CRITIQUE.")

    def publish_review(self):
        """Enregistre la note + le commentaire dans la base (avec vérifications)."""
        if not self._logged():
            return
        if self.selected_note == 0:
            self.say("Choisis une note sur 5.")
            return
        # "1.0" = début du texte, "end-1c" = fin sans le retour à la ligne final
        commentaire = self.comment_box.get("1.0", "end-1c").strip()
        if not commentaire:
            self.say("Écris un commentaire.")
            return
        if db.save_rating(
                self.kind,
                self.item_id,
                self.selected_note,
                commentaire
        ):
            self.say("Critique publiée !")
            self.load_reviews()
            self.say("Critique publiée !")
            self.load_reviews()
            self.update_average()  # ← nouvelle ligne
            # recharge la liste pour afficher la nouvelle critique
        else:
            self.say("Impossible de publier la critique.")

    def load_reviews(self):
        """Vide puis remplit la zone des critiques avec celles de la base."""
        # on supprime les anciennes cartes
        for widget in self.reviews_frame.winfo_children():
            widget.destroy()
        reviews = db.get_reviews(self.kind, self.item_id)
        if not reviews:
            CTkLabel(
                self.reviews_frame,
                text="Aucune critique pour l'instant.",
                text_color="#888888"
            ).pack(pady=10)
            return
        # une petite carte par critique
        for review in reviews:
            card = CTkFrame(
                self.reviews_frame,
                fg_color="#202020",
                corner_radius=8
            )
            card.pack(fill="x", padx=5, pady=5)
            note = review.get("note") or 0
            pseudo = review.get("pseudo") or "Utilisateur"
            commentaire = review.get("commentaire") or ""
            date = review.get("date_critique") or ""
            # "2026-11-20T14:30:00" -> "2026-11-20 14:30"
            date = str(date).replace("T", " ")[:16]
            CTkLabel(
                card,
                text=f"👤 {pseudo}    ★ {note}/5",
                text_color="white",
                font=("Arial", 11, "bold"),
                anchor="w"
            ).pack(fill="x", padx=10, pady=(8, 2))
            if date:
                CTkLabel(
                    card,
                    text=date,
                    text_color="#777777",
                    font=("Arial", 9),
                    anchor="w"
                ).pack(fill="x", padx=10)
            CTkLabel(
                card,
                text=commentaire,
                text_color="#dddddd",
                font=("Arial", 10),
                anchor="w",
                justify="left",
                wraplength=700
            ).pack(fill="x", padx=10, pady=(5, 8))

    def toggle_later(self):
        """Ajoute / retire de la liste « plus tard » et prévient la page."""
        if not self._logged():
            return
        state = db.toggle_watchlist(self.kind, self.item_id)
        if state is None:    # None = erreur base de données
            self.say("Erreur : liste non modifiée.")
            return
        self.in_later = state
        self._update_later_button()
        if self.on_later:
            self.on_later(state)     # met à jour la page derrière la fiche
        self.say(self.cfg["later_done"] if state else "Retiré de ta liste.")

    def toggle_fav(self):
        """Ajoute / retire des favoris et prévient la page."""
        if not self._logged():
            return
        state = db.toggle_favorite(self.kind, self.item_id)
        if state is None:
            self.say("Erreur : favori non modifié.")
            return
        self.is_favorite = state
        self._update_fav_button()
        self.on_favorite(state)      # met à jour le cœur de la carte
        self.say("Ajouté aux favoris." if state else "Retiré des favoris.")

    def open_trailer(self):
        """Ouvre la bande-annonce / le gameplay dans le navigateur."""
        url = self.item.get("trailer_url")
        if not url:  # pas de lien en base : recherche YouTube
            # quote_plus transforme les espaces et accents pour l'adresse web
            requete = quote_plus(f"{self.titre} {self.cfg['trailer_query']}")
            url = "https://www.youtube.com/results?search_query=" + requete
        webbrowser.open(url)
