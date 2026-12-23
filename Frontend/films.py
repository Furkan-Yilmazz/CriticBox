"""
Auteur: Thomas,Furkan(commentaires,correction des bugs)
Version: 2.0
Page des films : seulement la configuration, tout le reste est dans catalogue.py."""

import db
from catalogue import Page
from theme import date_fr


def film_infos(f):
    """Ligne sous le titre, sur la carte."""
    # [:4] garde seulement l'année de "2024-03-01"
    annee = (f.get("date_sortie") or "")[:4]
    duree = f.get("duree_min")
    # on assemble les morceaux non vides avec " · " (ex. "2024 · 166 min")
    return " · ".join(x for x in (annee, f"{duree} min" if duree else "") if x)


def film_fields(f):
    """Lignes d'informations de la fiche détaillée."""
    d = f.get("duree_min")
    return [
        ("RÉALISATEUR", f.get("realisateur")),
        # 166 min -> "2h 46" (// = heures entières, % = minutes restantes)
        ("DURÉE", f"{d // 60}h {d % 60:02d}" if d else None),
        ("DATE DE SORTIE", date_fr(f.get("date_sortie"))),
    ]


# Dictionnaire de configuration : il décrit TOUT ce qui est propre aux films.
# La classe Page (catalogue.py) lit ces clés pour construire l'écran, ce qui
# permet de réutiliser le même code pour les films et pour les jeux.
FILMS = {
    "kind": "film",                       # identifiant du type (utilisé par db.py)
    "logo": "FILMS/SERIES",                      # texte du logo dans la sidebar
    "window_title": "Film/Serie",               # titre de la fenêtre
    "heading": "Ma collection de films/series",  # grand titre de la page
    "plural": "films",                    # pour "12 films dans votre collection"
    "search_hint": "Rechercher un film/serie...",
    "loader": db.get_films,               # fonction qui charge les films (Supabase)
    "id_key": "id_film",                  # colonne de l'identifiant
    "title_key": "titre",                 # colonne du titre
    "desc_key": "synopsis",               # colonne de la description
    "infos": film_infos,                  # texte sous le titre sur la carte
    "fields": film_fields,                # lignes d'infos de la fiche
    "tags": lambda f: [],                 # pas de "plateformes" pour les films
    "tags_label": "",
    # Textes du bouton "à voir plus tard" et de la bande-annonce
    "later_text": "＋ À VOIR PLUS TARD",
    "later_in": "✓ DANS TA LISTE (RETIRER)",
    "later_label": "À VOIR PLUS TARD",
    "later_done": "Ajouté à ta liste À voir plus tard.",
    "trailer_text": "VOIR LA BANDE-ANNONCE",
    "trailer_query": "bande annonce",       # mot ajouté à la recherche YouTube
}


class FilmsPage(Page):
    """Page des films = la Page générique avec la configuration FILMS."""

    def __init__(self, master, on_switch):
        super().__init__(master, FILMS, on_switch)


# Permet de lancer directement ce fichier : on passe par main.py
if __name__ == "__main__":
    import main
    main.run("film/serie")
