"""
Auteur: Thomas,Furkan(commentaires,correction des bugs)
Version: 2.0

Page des jeux : seulement la configuration, tout le reste est dans catalogue.py."""

import db
from catalogue import Page
from theme import date_fr


def game_infos(g):
    """Ligne sous le titre, sur la carte."""
    # seulement l'année de sortie (les 4 premiers caractères de la date)
    return (g.get("date_sortie") or "")[:4]


def game_fields(g):
    """Lignes d'informations de la fiche détaillée."""
    return [
        ("DÉVELOPPEUR", g.get("studio_dev")),
        ("ÉDITEUR", g.get("editeur")),
        ("DATE DE SORTIE", date_fr(g.get("date_sortie"))),
    ]


def game_platforms(g):
    """Transforme "PC, PS5, Xbox" en liste ["PC", "PS5", "Xbox"] (pour les pastilles)."""
    return [p.strip() for p in (g.get("platform") or "").split(",") if p.strip()]


# Configuration propre aux jeux (mêmes clés que FILMS dans films.py).
# Page (catalogue.py) lit ce dictionnaire pour construire l'écran.
GAMES = {
    "kind": "jeu",                        # identifiant du type (utilisé par db.py)
    "logo": "JEUX",
    "window_title": "Jeux",
    "heading": "Ma collection de jeux",
    "plural": "jeux",
    "search_hint": "Rechercher un jeu...",
    "loader": db.get_games,               # charge les jeux depuis Supabase
    "id_key": "id_jeu",
    "title_key": "nom_jeu",
    "desc_key": "description",
    "infos": game_infos,
    "fields": game_fields,
    "tags": game_platforms,               # les plateformes s'affichent en pastilles
    "tags_label": "PLATEFORMES",
    "later_text": "＋ À JOUER PLUS TARD",
    "later_in": "✓ DANS TA LISTE (RETIRER)",
    "later_label": "À JOUER PLUS TARD",
    "later_done": "Ajouté à ta liste À jouer plus tard.",
    "trailer_text": "VOIR LE GAMEPLAY",
    "trailer_query": "gameplay",            # mot ajouté à la recherche YouTube
}


class GamesPage(Page):
    """Page des jeux = la Page générique avec la configuration GAMES."""

    def __init__(self, master, on_switch):
        super().__init__(master, GAMES, on_switch)


# Permet de lancer directement ce fichier : on passe par main.py
if __name__ == "__main__":
    import main
    main.run("jeu")
