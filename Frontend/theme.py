"""
Auteur: Thomas,Furkan(commentaires)
Version: 2.0

Couleurs, tailles et petites fonctions partagées par toute l'appli."""

from io import BytesIO
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageOps

# ── Palette de couleurs (utilisée par toutes les pages) ──
RED = "#eb0028"     # rouge principal (boutons actifs, logo)
BG = "#0f0f0f"      # fond général de l'appli
PANEL = "#1a1a1a"   # fond des cartes et des champs
GREY = "#2a2a2a"    # boutons inactifs

# ── Tailles d'images (largeur, hauteur) en pixels ──
COVER_SIZE = (130, 190)    # affiche sur la carte
POSTER_SIZE = (190, 280)   # affiche dans la fiche détaillée

# Noms des mois en français, pour afficher les dates (index 0 = janvier)
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def date_fr(iso):
    """'2011-11-18' -> '18 novembre 2011' ('—' si la date est absente)."""
    try:
        # on découpe la date ISO en trois morceaux : année, mois, jour
        annee, mois, jour = str(iso).split("-")
        # int() enlève les zéros ("05" -> 5) ; mois - 1 car la liste commence à 0
        return f"{int(jour)} {MOIS[int(mois) - 1]} {annee}"
    except Exception:
        # date vide (None), mal formée, etc. -> on affiche un tiret
        return "—"


def rounded(img, radius=8):
    """Applique des coins arrondis à une image."""
    img = img.convert("RGBA")                 # RGBA = couleurs + transparence
    mask = Image.new("L", img.size, 0)        # masque noir = tout transparent
    # on dessine un rectangle arrondi blanc (255) = zone qui reste visible
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, img.width - 1, img.height - 1], radius, fill=255
    )
    img.putalpha(mask)                        # le masque devient la transparence
    return img


def placeholder(size=COVER_SIZE):
    """Image grise affichée en attendant l'affiche (ou si elle ne charge pas)."""
    return rounded(Image.new("RGB", size, "#262626"))


def download_image(url, size=COVER_SIZE):
    """Télécharge une affiche et la recadre à la taille voulue. None si échec."""
    try:
        # certains sites refusent les requêtes sans User-Agent : on se fait passer
        # pour un navigateur
        req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(req, timeout=8) as response:   # abandon après 8 secondes
            data = response.read()
        img = Image.open(BytesIO(data)).convert("RGB")
        # ImageOps.fit recadre l'image au centre pour remplir exactement `size`
        # sans la déformer
        return rounded(ImageOps.fit(img, size, Image.LANCZOS))
    except Exception as error:
        # on n'interrompt pas l'appli : la carte garde son image grise
        print("Affiche non chargée :", url, "-", error)
        return None
