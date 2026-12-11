"""
Auteur : Thomas Mendes
Version : 1.3
Date : 04/12/2026

Authentification : Inscription et Connexion
(page intégrée à la fenêtre principale, plus de fenêtre CTk séparée)
"""

import db
import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk


RED, RED_HOVER = "#ee0028", "#ff1a40"
BG, FIELD, LINE, MUTED = "#0d0d0d", "#1b1b1b", "#2b2b2b", "#9a9a9a"
FONT = "Arial"

# Délai avant de détruire / changer d'écran après un clic sur un bouton :
# CustomTkinter lance une animation de clic ~100 ms plus tard, il faut
# attendre qu'elle soit finie (sinon : "invalid command name ...click_animation").
CLICK_DELAY = 150


# PANNEAU GAUCHE

class Hero(tk.Canvas):

    def __init__(self, master):
        super().__init__(master, highlightthickness=0, bd=0, bg="#4d0012")
        self._img = None
        self.bind("<Configure>", self._draw)

    def _draw(self, e):
        if not self.winfo_exists():
            return

        w, h = max(e.width, 1), max(e.height, 1)

        img = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(img)

        top, bot = (155, 0, 40), (14, 0, 4)

        for y in range(h):
            t = (y / h) ** 0.9
            color = tuple(
                int(a + (b - a) * t)
                for a, b in zip(top, bot)
            )
            d.line([(0, y), (w, y)], fill=color)

        # master=self : l'image appartient bien à ce canvas
        self._img = ImageTk.PhotoImage(img, master=self)

        self.delete("all")
        self.create_image(0, 0, image=self._img, anchor="nw")

        x, y = int(w * 0.12), h // 2 - 70

        self.create_text(
            x, y,
            text="GAMES & FILMS",
            anchor="w",
            fill="white",
            font=(FONT, 30, "bold")
        )

        self.create_text(
            x, y + 45,
            text="Trouve ton prochain jeu ou film en quelques clics.",
            anchor="w",
            fill="white",
            font=(FONT, 12),
            width=int(w * 0.76)
        )

        textes = [
            "★  Note tes jeux et tes films",
            "♥  Garde tes favoris au même endroit",
            "+  Crée ta liste « à voir plus tard »"
        ]

        for i, texte in enumerate(textes):
            self.create_text(
                x, y + 85 + i * 26,
                text=texte,
                anchor="w",
                fill="white",
                font=(FONT, 10, "bold")
            )


# CHAMPS DE SAISIE

def field(parent, placeholder, secret=False):

    box = ctk.CTkFrame(
        parent,
        fg_color=FIELD,
        border_color=LINE,
        border_width=1,
        corner_radius=4,
        height=36,
        width=360
    )

    box.pack_propagate(False)

    entry = ctk.CTkEntry(
        box,
        placeholder_text=placeholder,
        show="•" if secret else "",
        fg_color="transparent",
        border_width=0,
        text_color="white",
        placeholder_text_color="#777",
        font=(FONT, 11)
    )

    entry.pack(side="left", fill="both", expand=True, padx=(6, 0))

    if secret:

        btn = ctk.CTkButton(
            box,
            text="Afficher",
            width=54,
            height=24,
            fg_color="transparent",
            hover=False,
            text_color="#cfcfcf",
            font=(FONT, 9)
        )

        def toggle():
            hidden = entry.cget("show") == "•"

            entry.configure(show="" if hidden else "•")
            btn.configure(text="Masquer" if hidden else "Afficher")

        btn.configure(command=toggle)
        btn.pack(side="right", padx=4)

    return box, entry


# PAGE D'AUTHENTIFICATION
class AuthentificationApp(ctk.CTkFrame):

    PREFS = ["Jeux", "Films", "Les deux"]

    def __init__(self, master, on_success, start_page="inscription"):
        super().__init__(master, fg_color=BG)

        self.on_success = on_success
        self.connected = False
        self.guest = False

        self.grid_columnconfigure((0, 1), weight=1, uniform="c")
        self.grid_rowconfigure(0, weight=1)

        self.pref = tk.StringVar(value="Les deux")

        self.hero = Hero(self)
        self.hero.grid(row=0, column=0, sticky="nsew")

        self.right = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        self.right.grid(row=0, column=1, sticky="nsew")

        self.profil = ctk.CTkLabel(
            self.right,
            text="👤",
            width=30,
            height=30,
            corner_radius=15,
            fg_color="#3a3a3a",
            font=(FONT, 12)
        )

        self.profil.place(relx=1, x=-24, y=20, anchor="ne")

        if start_page == "connexion":
            self.afficher_connexion()
        else:
            self.afficher_inscription()

    # NETTOYAGE DE LA PAGE

    def nettoyer_page(self):

        for widget in self.right.winfo_children():

            if widget != self.profil:
                widget.destroy()

    # INSCRIPTION

    def afficher_inscription(self):

        self.nettoyer_page()

        self.winfo_toplevel().title("Créer un compte – GAMES")

        f = ctk.CTkFrame(
            self.right,
            fg_color="transparent",
            width=360,
            height=640
        )

        f.pack_propagate(False)
        f.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            f, text="GAMES",
            text_color=RED,
            font=(FONT, 17, "bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            f, text="CRÉER UN COMPTE",
            font=(FONT, 25, "bold")
        ).pack(anchor="w", pady=(8, 6))

        ctk.CTkLabel(
            f,
            text="Rejoins-nous pour noter, sauvegarder et découvrir.",
            text_color=MUTED,
            font=(FONT, 10)
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            f, text="PSEUDO",
            font=(FONT, 9)
        ).pack(anchor="w", pady=(8, 4))

        box, self.pseudo = field(f, "Ton pseudo")
        box.pack()

        ctk.CTkLabel(
            f, text="MOT DE PASSE",
            font=(FONT, 9)
        ).pack(anchor="w", pady=(10, 4))

        box, self.pw = field(f, "8 caractères minimum", secret=True)
        box.pack()

        ctk.CTkLabel(
            f, text="CONFIRMER LE MOT DE PASSE",
            font=(FONT, 9)
        ).pack(anchor="w", pady=(10, 4))

        box, self.pw2 = field(f, "Répète le mot de passe", secret=True)
        box.pack()

        ctk.CTkLabel(
            f, text="TU PRÉFÈRES",
            font=(FONT, 9)
        ).pack(anchor="w", pady=(10, 4))

        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(fill="x")

        row.grid_columnconfigure((0, 1, 2), weight=1, uniform="p")

        self.pref_btns = {}

        for i, p in enumerate(self.PREFS):

            b = ctk.CTkButton(
                row,
                text=p,
                height=30,
                corner_radius=4,
                font=(FONT, 9, "bold"),
                command=lambda p=p: self.set_pref(p)
            )

            b.grid(
                row=0,
                column=i,
                sticky="ew",
                padx=(0 if i == 0 else 4, 0 if i == 2 else 4)
            )

            self.pref_btns[p] = b

        self.set_pref("Les deux")

        self.cgu = ctk.CTkCheckBox(
            f,
            text="J'accepte les conditions d'utilisation",
            font=(FONT, 9),
            text_color=MUTED,
            fg_color=RED,
            hover_color=RED_HOVER,
            border_color=LINE,
            checkbox_width=14,
            checkbox_height=14,
            corner_radius=2
        )

        self.cgu.pack(anchor="w", pady=14)

        ctk.CTkButton(
            f,
            text="CRÉER MON COMPTE",
            height=34,
            corner_radius=4,
            fg_color=RED,
            hover_color=RED_HOVER,
            font=(FONT, 10, "bold"),
            command=self.submit_inscription
        ).pack(fill="x")

        # BOUTON INVITÉ

        ctk.CTkButton(
            f,
            text="CONTINUER EN INVITÉ",
            height=34,
            corner_radius=4,
            fg_color=FIELD,
            hover_color=LINE,
            font=(FONT, 10, "bold"),
            command=self.continuer_invite
        ).pack(fill="x", pady=(8, 0))

        self.msg = ctk.CTkLabel(
            f,
            text="",
            text_color="#ff6b81",
            font=(FONT, 9),
            wraplength=360
        )

        self.msg.pack(pady=(8, 0))

        foot = ctk.CTkFrame(f, fg_color="transparent")
        foot.pack(pady=(4, 0))

        ctk.CTkLabel(
            foot,
            text="Déjà un compte ?",
            text_color=MUTED,
            font=(FONT, 10)
        ).pack(side="left")

        ctk.CTkButton(
            foot,
            text="Se connecter",
            fg_color="transparent",
            hover=False,
            text_color=RED,
            font=(FONT, 10, "bold"),
            width=0,
            command=lambda: self.after(CLICK_DELAY, self.afficher_connexion)
        ).pack(side="left", padx=4)

    # CONNEXION

    def afficher_connexion(self):

        self.nettoyer_page()

        self.winfo_toplevel().title("Connexion – GAMES")

        f = ctk.CTkFrame(
            self.right,
            fg_color="transparent",
            width=360,
            height=520
        )

        f.pack_propagate(False)
        f.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            f, text="GAMES",
            text_color=RED,
            font=(FONT, 17, "bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            f, text="CONNEXION",
            font=(FONT, 25, "bold")
        ).pack(anchor="w", pady=(8, 6))

        ctk.CTkLabel(
            f,
            text="Content de te revoir ! Connecte-toi pour retrouver tes favoris.",
            text_color=MUTED,
            font=(FONT, 10)
        ).pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(
            f, text="PSEUDO",
            font=(FONT, 9)
        ).pack(anchor="w", pady=(8, 4))

        box, self.user = field(f, "Ton pseudo")
        box.pack()

        ctk.CTkLabel(
            f, text="MOT DE PASSE",
            font=(FONT, 9)
        ).pack(anchor="w", pady=(12, 4))

        box, self.login_pw = field(f, "Mot de passe", secret=True)
        box.pack()

        ctk.CTkButton(
            f,
            text="SE CONNECTER",
            height=34,
            corner_radius=4,
            fg_color=RED,
            hover_color=RED_HOVER,
            font=(FONT, 10, "bold"),
            command=self.submit_connexion
        ).pack(fill="x", pady=(14, 0))

        # BOUTON INVITÉ

        ctk.CTkButton(
            f,
            text="CONTINUER EN INVITÉ",
            height=34,
            corner_radius=4,
            fg_color=FIELD,
            hover_color=LINE,
            font=(FONT, 10, "bold"),
            command=self.continuer_invite
        ).pack(fill="x", pady=(8, 0))

        self.msg = ctk.CTkLabel(
            f,
            text="",
            text_color="#ff6b81",
            font=(FONT, 9)
        )

        self.msg.pack(pady=(8, 0))

        foot = ctk.CTkFrame(f, fg_color="transparent")
        foot.pack(pady=(6, 0))

        ctk.CTkLabel(
            foot,
            text="Pas encore de compte ?",
            text_color=MUTED,
            font=(FONT, 10)
        ).pack(side="left")

        ctk.CTkButton(
            foot,
            text="Créer un compte",
            fg_color="transparent",
            hover=False,
            text_color=RED,
            font=(FONT, 10, "bold"),
            width=0,
            command=lambda: self.after(CLICK_DELAY, self.afficher_inscription)
        ).pack(side="left", padx=4)

    # FONCTIONS
    def continuer_invite(self):
        self.guest = True
        self.connected = False
        self.after(CLICK_DELAY, self.on_success)

    def set_pref(self, value):

        self.pref.set(value)

        for p, b in self.pref_btns.items():

            on = p == value

            b.configure(
                fg_color=RED if on else FIELD,
                hover_color=RED_HOVER if on else LINE
            )

    def submit_inscription(self):

        pseudo = self.pseudo.get().strip()
        password = self.pw.get()

        if not pseudo:
            return self.msg.configure(text="Choisis un pseudo.")

        if len(password) < 8:
            return self.msg.configure(
                text="Le mot de passe doit contenir au moins 8 caractères."
            )

        if password != self.pw2.get():
            return self.msg.configure(
                text="Les mots de passe ne correspondent pas."
            )

        if not self.cgu.get():
            return self.msg.configure(
                text="Accepte les conditions d'utilisation pour continuer."
            )

        # db.sign_up renvoie (True, None) ou (False, "message d'erreur")
        ok, erreur = db.sign_up(pseudo, password, self.pref.get())

        if ok:
            self.msg.configure(
                text="Compte créé ! Tu peux maintenant te connecter.",
                text_color="#4ade80"
            )
        else:
            self.msg.configure(
                text=f"Erreur lors de l'inscription : {erreur}",
                text_color="#ff6b81"
            )

    def submit_connexion(self):

        pseudo = self.user.get().strip()
        password = self.login_pw.get()

        if not pseudo or not password:
            return self.msg.configure(
                text="Renseigne ton pseudo et ton mot de passe."
            )

        succes, erreur = db.sign_in(pseudo, password)

        if not succes:
            return self.msg.configure(text=erreur)

        self.connected = True
        self.guest = False
        self.after(CLICK_DELAY, self.on_success)


# TEST : lancer ce fichier seul affiche uniquement la page d'authentification
if __name__ == "__main__":

    ctk.set_appearance_mode("dark")

    app = ctk.CTk()
    app.geometry("1100x760")
    app.minsize(900, 620)

    AuthentificationApp(
        app,
        lambda: print("connexion réussie / invité")
    ).pack(fill="both", expand=True)

    app.mainloop()