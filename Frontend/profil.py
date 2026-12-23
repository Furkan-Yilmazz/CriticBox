"""
Auteur: Furkan
Version: 2.0
Page « Mon profil » : infos du compte, changement de pseudo / mot de passe
et liste des notes données.

Elle s'affiche par-dessus la fenêtre principale (voir Page.show_profile dans
catalogue.py) et ne crée AUCUNE nouvelle fenêtre CTk.

Fonctions que cette page cherche dans db.py (toutes optionnelles : si l'une
n'existe pas encore, la page s'affiche quand même avec une valeur par défaut) :

    db.current_pseudo()            -> "Alexandre"
    db.member_since()              -> "2026-11-03"  (date ISO d'inscription)
    db.get_user_ratings()          -> [ {"kind": "jeu" | "film/serie",
                                         "title": "The Forest",
                                         "note": 4,
                                         "date": "2026-11-20",
                                         "comment": "Très bonne expérience !"}, ... ]
                                      (la clé "comment" est facultative)
    db.update_pseudo(nouveau)      -> (True, "")  ou  (False, "message d'erreur")
    db.change_password(ancien, nouveau)
                                   -> (True, "")  ou  (False, "message d'erreur")
"""

from customtkinter import *

import db
from theme import BG, MOIS

# ── Couleurs propres à la page profil ──
CARD = "#1e1e1e"        # fond des cartes
FIELD = "#2a2a2a"       # fond des champs de saisie
MUTED = "#9a9a9a"       # texte secondaire (gris)
GOLD = "#ffc400"        # étoiles
GREEN = "#2ecc71"       # messages de succès
RED = "#ee0028"
RED_HOVER = "#c70022"

# Mois abrégés pour la liste des notes (ex. "20 NOV. 2026")
MOIS_COURT = ["JANV.", "FÉVR.", "MARS", "AVR.", "MAI", "JUIN",
              "JUIL.", "AOÛT", "SEPT.", "OCT.", "NOV.", "DÉC."]


# ───────────────────────── petites fonctions utiles ─────────────────────────
def _call(name, *args, default=None):
    """Appelle db.<name>(*args) si elle existe, sinon renvoie default."""
    fn = getattr(db, name, None)    # cherche la fonction par son nom (texte)
    if fn is None:
        print(f"[profil] db.{name}() n'existe pas encore dans db.py")
        return default
    try:
        return fn(*args)
    except Exception as error:
        print(f"[profil] db.{name}() a échoué :", error)
        return default


def _call_write(name, *args):
    """Comme _call, mais pour les actions qui renvoient (ok, message)."""
    fn = getattr(db, name, None)
    if fn is None:
        return False, f"db.{name}() n'existe pas encore dans db.py."
    try:
        result = fn(*args)
    except Exception as error:
        return False, str(error)
    # on accepte (ok, message) ou simplement un booléen
    if isinstance(result, tuple):
        return bool(result[0]), (result[1] if len(result) > 1 else "")
    return bool(result), ""


def _depuis(iso):
    """'2026-11-03' -> 'novembre 2026' ('' si la date est inconnue)."""
    try:
        annee, mois = str(iso)[:10].split("-")[:2]
        return f"{MOIS[int(mois) - 1]} {annee}"
    except Exception:
        return ""


def _date_courte(iso):
    """'2026-11-20' -> '20 NOV. 2026'."""
    try:
        annee, mois, jour = str(iso)[:10].split("-")
        return f"{int(jour)} {MOIS_COURT[int(mois) - 1]} {annee}"
    except Exception:
        return ""


def _fmt(n):
    """4.5 -> '4,5' ; 5.0 -> '5'."""
    # :g enlève le ".0" inutile ; on met la virgule à la française
    return f"{n:g}".replace(".", ",")


def _card(parent):
    """Crée un cadre gris arrondi (une « carte »)."""
    return CTkFrame(parent, fg_color=CARD, corner_radius=8)


def _titre_carte(card, titre, sous_titre):
    """Ajoute un titre et un sous-titre en haut d'une carte."""
    CTkLabel(card, text=titre, font=("Arial", 15, "bold"),
             text_color="white", anchor="w").pack(fill="x", padx=14, pady=(14, 0))
    CTkLabel(card, text=sous_titre, font=("Arial", 10),
             text_color=MUTED, anchor="w").pack(fill="x", padx=14, pady=(2, 8))


def _champ(card, label, placeholder="", secret=False, valeur=""):
    """Ajoute un libellé + un champ de saisie ; renvoie le champ.
    secret=True masque les caractères (mots de passe), valeur = texte pré-rempli."""
    CTkLabel(card, text=label, font=("Arial", 8, "bold"),
             text_color=MUTED, anchor="w").pack(fill="x", padx=14, pady=(4, 2))
    entry = CTkEntry(card, placeholder_text=placeholder, height=36,
                     corner_radius=6, fg_color=FIELD, border_width=0,
                     text_color="white", font=("Arial", 11),
                     show="•" if secret else "")
    entry.pack(fill="x", padx=14)
    if valeur:
        entry.insert(0, valeur)
    return entry


def _bouton_rouge(parent, texte, commande):
    """Crée un bouton rouge standard (le placement est fait par l'appelant)."""
    return CTkButton(parent, text=texte, height=34, corner_radius=6,
                     fg_color=RED, hover_color=RED_HOVER,
                     font=("Arial", 9, "bold"), command=commande)


# ───────────────────────────────── la page ─────────────────────────────────
class ProfilPage(CTkFrame):
    """Page profil : s'affiche par-dessus la fenêtre principale."""

    def __init__(self, master, on_back, on_logout=None):
        """
        on_back   : fonction appelée par le bouton RETOUR
        on_logout : fonction appelée par SE DÉCONNECTER (bouton absent si None)
        """
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.on_back = on_back
        self.on_logout = on_logout
        self.filtre = "tout"    # filtre actif de la liste des notes : tout / jeu / film

        # Données lues dans db.py (avec valeurs par défaut si indisponibles)
        self.pseudo = _call("current_pseudo", default="") or "Utilisateur"
        self.depuis = _depuis(_call("member_since", default=""))
        self.notes = _call("get_user_ratings", default=[]) or []

        # Toute la page défile verticalement si la fenêtre est petite
        scroll = CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        scroll.pack(fill="both", expand=True)

        body = CTkFrame(scroll, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=40, pady=30)
        # deux colonnes de même largeur (uniform="col")
        body.grid_columnconfigure((0, 1), weight=1, uniform="col")

        # Construction par blocs : en-tête, identité, colonne gauche, colonne droite
        self._build_header(body)
        self._build_identity(body)
        self._build_left(body)
        self._build_right(body)

    # ───────── en-tête : titre + boutons ─────────
    def _build_header(self, body):
        top = CTkFrame(body, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        top.grid_columnconfigure(0, weight=1)

        # Titre et sous-titre à gauche
        titres = CTkFrame(top, fg_color="transparent")
        titres.grid(row=0, column=0, sticky="w")
        CTkLabel(titres, text="MON PROFIL", font=("Arial", 32, "bold"),
                 text_color="white", anchor="w").pack(anchor="w")
        CTkLabel(titres,
                 text="Gère tes informations personnelles et retrouve toutes tes évaluations.",
                 font=("Arial", 11), text_color=MUTED, anchor="w").pack(anchor="w", pady=(6, 0))

        # Boutons à droite
        boutons = CTkFrame(top, fg_color="transparent")
        boutons.grid(row=0, column=1, sticky="ne")

        # after(150, ...) : on laisse l'animation du clic se terminer
        # avant de détruire la page (évite l'erreur "click_animation")
        CTkButton(boutons, text="←  RETOUR", width=130, height=34, corner_radius=6,
                  fg_color=RED, hover_color=RED_HOVER, font=("Arial", 10, "bold"),
                  command=lambda: self.after(150, self.on_back)).pack()

        if self.on_logout is not None:
            CTkButton(boutons, text="SE DÉCONNECTER", width=130, height=30,
                      corner_radius=6, fg_color=FIELD, hover_color="#3a3a3a",
                      font=("Arial", 9, "bold"),
                      command=lambda: self.after(150, self.on_logout)
                      ).pack(pady=(8, 0))

    # ───────── carte identité ─────────
    def _build_identity(self, body):
        """Bandeau avec l'avatar (initiale), le pseudo et la date d'inscription."""
        card = _card(body)
        card.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        card.grid_columnconfigure(2, weight=1)

        # Avatar rond : première lettre du pseudo en majuscule
        self.avatar = CTkLabel(card, text=self.pseudo[:1].upper(), width=48, height=48,
                               corner_radius=24, fg_color=RED, text_color="white",
                               font=("Arial", 20))
        self.avatar.grid(row=0, column=0, padx=14, pady=14)

        texte = CTkFrame(card, fg_color="transparent")
        texte.grid(row=0, column=1, sticky="w")
        self.name_label = CTkLabel(texte, text=self.pseudo, font=("Arial", 16, "bold"),
                                   text_color="white", anchor="w")
        self.name_label.pack(anchor="w")

        details = f"Membre depuis {self.depuis}" if self.depuis else ""
        CTkLabel(texte, text=details, font=("Arial", 9), text_color=MUTED,
                 anchor="w").pack(anchor="w", pady=(2, 0))

        CTkLabel(card, text="●  COMPTE ACTIF", font=("Arial", 9, "bold"),
                 text_color=GREEN).grid(row=0, column=2, padx=14)

    # ───────── colonne gauche : pseudo + mot de passe ─────────
    def _build_left(self, body):
        left = CTkFrame(body, fg_color="transparent")
        left.grid(row=2, column=0, sticky="new", padx=(0, 7))

        # Carte « Informations personnelles » : changement de pseudo
        info = _card(left)
        info.pack(fill="x", pady=(0, 14))
        _titre_carte(info, "Informations personnelles",
                     "Modifie le nom affiché sur ton profil.")
        self.pseudo_entry = _champ(info, "PSEUDO", "Ton pseudo", valeur=self.pseudo)
        _bouton_rouge(info, "ENREGISTRER LE PSEUDO",
                      self.save_pseudo).pack(fill="x", padx=14, pady=(10, 4))
        # étiquette où s'affichent le succès ou l'erreur
        self.pseudo_msg = CTkLabel(info, text="", font=("Arial", 9), anchor="w",
                                   wraplength=300, justify="left")
        self.pseudo_msg.pack(fill="x", padx=14, pady=(0, 10))

        # Carte « Sécurité du compte » : changement de mot de passe
        secu = _card(left)
        secu.pack(fill="x")
        _titre_carte(secu, "Sécurité du compte",
                     "Change ton mot de passe en toute sécurité.")
        self.pw_actuel = _champ(secu, "MOT DE PASSE ACTUEL", "Mot de passe actuel", secret=True)
        self.pw_nouveau = _champ(secu, "NOUVEAU MOT DE PASSE", "8 caractères minimum", secret=True)
        self.pw_confirm = _champ(secu, "CONFIRMER LE MOT DE PASSE",
                                 "Répéter le nouveau mot de passe", secret=True)
        _bouton_rouge(secu, "MODIFIER LE MOT DE PASSE",
                      self.save_password).pack(fill="x", padx=14, pady=(10, 4))
        self.pw_msg = CTkLabel(secu, text="", font=("Arial", 9), anchor="w",
                               wraplength=300, justify="left")
        self.pw_msg.pack(fill="x", padx=14, pady=(0, 10))

    # ───────── colonne droite : mes notes ─────────
    def _build_right(self, body):
        card = _card(body)
        card.grid(row=2, column=1, sticky="new", padx=(7, 0))
        _titre_carte(card, "Mes notes", "Retrouve ici toutes les notes que tu as données.")

        # Bandeau « moyenne » : chiffre + 5 étoiles
        resume = CTkFrame(card, fg_color=FIELD, corner_radius=8)
        resume.pack(fill="x", padx=14, pady=(0, 10))
        self.avg_label = CTkLabel(resume, text="", font=("Arial", 22, "bold"),
                                  text_color="white")
        self.avg_label.pack(side="left", padx=14, pady=12)
        self.avg_stars = []
        for _ in range(5):
            s = CTkLabel(resume, text="★", font=("Arial", 13), text_color="#555555")
            s.pack(side="left")
            self.avg_stars.append(s)
        self._update_average()

        # Filtres TOUT / JEUX / FILMS (petits boutons « chips »)
        chips = CTkFrame(card, fg_color="transparent")
        chips.pack(fill="x", padx=14, pady=(0, 8))
        self.chips = {}
        for cle, texte in (("tout", "TOUT"), ("jeu", "JEUX"), ("film", "FILMS/SERIES")):
            b = CTkButton(chips, text=texte, width=54, height=24, corner_radius=6,
                          font=("Arial", 8, "bold"),
                          command=lambda c=cle: self.set_filtre(c))
            b.pack(side="left", padx=(0, 6))
            self.chips[cle] = b

        # Liste des notes (remplie par _render_notes)
        self.list_frame = CTkFrame(card, fg_color="transparent")
        self.list_frame.pack(fill="x", padx=14, pady=(0, 14))

        # Active le filtre « tout » : colore le bon bouton et affiche la liste
        self.set_filtre("tout")

    def _update_average(self):
        """Calcule la moyenne des notes et allume le bon nombre d'étoiles."""
        valeurs = [r.get("note") for r in self.notes if r.get("note")]
        if not valeurs:
            self.avg_label.configure(text="— / 5")
            moyenne = 0
        else:
            moyenne = sum(valeurs) / len(valeurs)
            self.avg_label.configure(text=f"{moyenne:.1f}".replace(".", ",") + " / 5")
        # étoiles allumées = moyenne arrondie
        for i, star in enumerate(self.avg_stars, start=1):
            star.configure(text_color=GOLD if i <= round(moyenne) else "#555555")

    def set_filtre(self, cle):
        """Change le filtre (tout / jeu / film) et réaffiche la liste."""
        self.filtre = cle
        # le bouton du filtre actif est rouge, les autres gris
        for k, b in self.chips.items():
            actif = k == cle
            b.configure(fg_color=RED if actif else FIELD,
                        hover_color=RED_HOVER if actif else "#3a3a3a",
                        text_color="white" if actif else "#dddddd")
        self._render_notes()

    def _render_notes(self):
        """Vide puis redessine la liste des notes selon le filtre actif."""
        for w in self.list_frame.winfo_children():
            w.destroy()

        # on garde les notes du bon type (ou toutes si le filtre est « tout »)
        items = [r for r in self.notes
                 if self.filtre == "tout" or r.get("kind") == self.filtre]

        if not items:
            CTkLabel(self.list_frame, text="Aucune note pour l'instant.",
                     font=("Arial", 10), text_color=MUTED).pack(pady=14)
            return

        for r in items:
            ligne = CTkFrame(self.list_frame, fg_color=FIELD, corner_radius=8)
            ligne.pack(fill="x", pady=(0, 8))

            # Titre du film / jeu
            CTkLabel(ligne, text=r.get("title") or "—", font=("Arial", 11, "bold"),
                     text_color="white", anchor="w").pack(fill="x", padx=12, pady=(10, 0))

            # Type + date (ex. « JEU · 20 NOV. 2026 »)
            genre = "JEU" if r.get("kind") == "jeu" else "FILM/SERIE"
            date = _date_courte(r.get("date"))
            CTkLabel(ligne, text=f"{genre} · {date}" if date else genre,
                     font=("Arial", 8, "bold"), text_color=MUTED,
                     anchor="w").pack(fill="x", padx=12, pady=(2, 0))

            # Note + commentaire éventuel
            note = r.get("note") or 0
            texte = f"★ {_fmt(note)} / 5"
            if r.get("comment"):
                texte += f"   ·   {r['comment']}"
            CTkLabel(ligne, text=texte, font=("Arial", 9), text_color=GOLD,
                     anchor="w", wraplength=340, justify="left"
                     ).pack(fill="x", padx=12, pady=(4, 10))

    # ───────── actions ─────────
    def _say(self, label, text, ok):
        """Affiche un message : vert si ok, rose si erreur."""
        label.configure(text=text, text_color=GREEN if ok else "#ff6b81")

    def save_pseudo(self):
        """Clic sur ENREGISTRER LE PSEUDO : vérifie, enregistre, met à jour l'écran."""
        nouveau = self.pseudo_entry.get().strip()
        if not nouveau:
            return self._say(self.pseudo_msg, "Choisis un pseudo.", False)
        if nouveau == self.pseudo:
            return self._say(self.pseudo_msg, "C'est déjà ton pseudo.", False)

        ok, erreur = _call_write("update_pseudo", nouveau)
        if not ok:
            return self._say(self.pseudo_msg, erreur or "Impossible d'enregistrer le pseudo.", False)

        # succès : on met à jour le nom et l'initiale de l'avatar
        self.pseudo = nouveau
        self.name_label.configure(text=nouveau)
        self.avatar.configure(text=nouveau[:1].upper())
        self._say(self.pseudo_msg, "Pseudo enregistré.", True)

    def save_password(self):
        """Clic sur MODIFIER LE MOT DE PASSE : vérifie les champs puis appelle db.py."""
        actuel = self.pw_actuel.get()
        nouveau = self.pw_nouveau.get()
        confirm = self.pw_confirm.get()

        # vérifications faites ici, avant de contacter la base
        if not actuel or not nouveau or not confirm:
            return self._say(self.pw_msg, "Remplis les trois champs.", False)
        if len(nouveau) < 8:
            return self._say(self.pw_msg,
                             "Le nouveau mot de passe doit contenir au moins 8 caractères.", False)
        if nouveau != confirm:
            return self._say(self.pw_msg, "Les mots de passe ne correspondent pas.", False)

        ok, erreur = _call_write("change_password", actuel, nouveau)
        if not ok:
            return self._say(self.pw_msg, erreur or "Impossible de changer le mot de passe.", False)

        # succès : on vide les trois champs
        for entry in (self.pw_actuel, self.pw_nouveau, self.pw_confirm):
            entry.delete(0, "end")
        self._say(self.pw_msg, "Mot de passe modifié.", True)
