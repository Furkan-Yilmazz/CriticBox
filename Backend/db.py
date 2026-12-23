"""
Auteur: Thomas,Furkan
Version: 2.1

Accès aux données Supabase pour l'application Games & Films.

Prérequis :
    pip install supabase python-dotenv.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

# Lit le fichier db.env (ou .env) situé à côté de db.py.
# Il doit contenir SUPABASE_URL et SUPABASE_KEY (ne jamais partager ce fichier).
for _nom in ("db.env", ".env"):
    load_dotenv(Path(__file__).with_name(_nom))

# Connexion Supabase partagée : créée une seule fois, à la première utilisation
_client = None


def client():
    """Renvoie le client Supabase (le crée si besoin)."""
    global _client
    if _client is None:
        url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
        if not url or not key:
            raise RuntimeError("SUPABASE_URL / SUPABASE_KEY manquants dans le fichier .env")
        _client = create_client(url, key)
    return _client


# ─────────────────────────── CATALOGUE ───────────────────────────
def get_films():
    """Tous les films, triés par titre. Liste vide en cas d'erreur."""
    try:
        return client().table("film").select("*").order("titre").execute().data
    except Exception as e:
        print("Erreur Supabase (film) :", e)
        return []


def get_games():
    """Tous les jeux, triés par nom. Liste vide en cas d'erreur."""
    try:
        return client().table("jeu_video").select("*").order("nom_jeu").execute().data
    except Exception as e:
        print("Erreur Supabase (jeu_video) :", e)
        return []


# ─────────────────────────── INSCRIPTION ───────────────────────────
def _email(pseudo):
    """Supabase Auth veut une adresse e-mail : on en fabrique une à partir du pseudo
    (ex. "Alex " -> "alex@gmail.com"). L'utilisateur ne la voit jamais."""
    return f"{pseudo.strip().lower()}@gmail.com"


def sign_up(pseudo, password, preference="Les deux"):
    """Crée un compte. Renvoie (True, None) ou (False, "message d'erreur")."""
    try:
        client().auth.sign_up({
            "email": _email(pseudo),
            "password": password,
            # "data" = informations supplémentaires stockées avec le compte
            "options": {"data": {"pseudo": pseudo, "preference": preference}},
        })
        return True, None
    except Exception as e:
        print("Erreur inscription :", e)
        return False, str(e)


# Noms des tables Supabase (regroupés ici pour les modifier en un seul endroit)
T_USERS = "utilisateurs"                                  # profils des utilisateurs
T_FAV = "mettre"                                          # favoris
T_NOTE = {"film": "critiquer_film", "jeu": "critiquer_jeu"}  # notes + commentaires
T_LATER = "a_voir_plus_tard"                              # liste "à voir / à jouer plus tard"
# Nom de la colonne identifiant selon le type (film ou jeu)
COL = {"film": "id_film", "jeu": "id_jeu"}

# table du catalogue et colonne du titre, pour retrouver le nom d'un film / jeu noté
T_CATALOG = {"film": ("film", "titre"), "jeu": ("jeu_video", "nom_jeu")}

# Informations de l'utilisateur connecté (remplies par sign_in).
# Ce sont des variables globales : None = personne n'est connecté (mode invité).
_user_id = None
_pseudo = None
_login_email = None
_created_at = None


# Petits "getters" pour lire ces variables depuis les autres fichiers
def current_user_id():
    return _user_id


def current_pseudo():
    return _pseudo


def current_email():
    return _login_email


def member_since():
    """Date d'inscription au format 'AAAA-MM-JJ' (None si inconnue)."""
    return _created_at


# ─────────────────────────── CONNEXION ───────────────────────────
def _login_email_for(pseudo):
    """Adresse de connexion mémorisée pour ce pseudo (après un changement de pseudo,
    elle n'est plus égale à pseudo@gmail.com). None si rien n'est mémorisé."""
    # 1) fonction SQL email_pour_pseudo (marche même si la table est protégée)
    try:
        res = client().rpc("email_pour_pseudo", {"p": pseudo}).execute()
        if isinstance(res.data, str) and "@" in res.data:
            return res.data
    except Exception:
        pass  # la fonction n'a pas (encore) été créée dans Supabase

    # 2) lecture directe de la table
    try:
        rows = (client().table(T_USERS).select("mot_de_passe")
                .eq("pseudo", pseudo).execute().data)
        for r in rows or []:
            # la colonne "mot_de_passe" sert à stocker l'adresse de connexion
            # (ce n'est PAS le vrai mot de passe, géré par Supabase Auth)
            stocke = str(r.get("mot_de_passe") or "")
            if "@" in stocke:
                return stocke
    except Exception as e:
        print("Erreur recherche identifiant :", e)
    return None


def _find_or_create_user(pseudo, email):
    """Retrouve la ligne de `utilisateurs` qui correspond à ce compte de connexion.

    La clé stable est l'adresse de connexion (colonne mot_de_passe) : elle ne change
    jamais, même quand le pseudo est modifié. Ça évite de recréer un utilisateur.
    """
    cols = "id_utilisateur, pseudo, mot_de_passe"

    # 1) par adresse de connexion (cas normal)
    rows = (client().table(T_USERS).select(cols)
            .eq("mot_de_passe", email).execute().data)
    if rows:
        return rows[0]

    # 2) ancien compte (créé avant) : on le retrouve par son pseudo et on le « marque »
    rows = (client().table(T_USERS).select(cols)
            .eq("pseudo", pseudo).execute().data)
    for r in rows or []:
        if "@" not in str(r.get("mot_de_passe") or ""):
            (client().table(T_USERS).update({"mot_de_passe": email})
             .eq("id_utilisateur", r["id_utilisateur"]).execute())
            r["mot_de_passe"] = email
            return r

    # 3) premier passage : on crée la ligne
    return client().table(T_USERS).insert(
        {"pseudo": pseudo, "mot_de_passe": email}
    ).execute().data[0]


def sign_in(pseudo, password):
    """Connecte l'utilisateur. Renvoie (True, None) ou (False, "message d'erreur")."""
    global _user_id, _pseudo, _login_email, _created_at
    pseudo = pseudo.strip()

    # adresses à essayer : celle mémorisée (si le pseudo a été changé), puis pseudo@gmail.com
    emails = []
    memorise = _login_email_for(pseudo)
    if memorise:
        emails.append(memorise)
    if _email(pseudo) not in emails:
        emails.append(_email(pseudo))

    # on essaie chaque adresse jusqu'à ce qu'une fonctionne
    res, email = None, None
    for candidat in emails:
        try:
            res = client().auth.sign_in_with_password({"email": candidat, "password": password})
            email = candidat
            break
        except Exception as e:
            print("Erreur connexion :", e)
    if res is None:
        # message volontairement vague : on ne dit pas si c'est le pseudo ou le mot de passe
        return False, "Pseudo ou mot de passe incorrect."

    try:
        # on mémorise les infos de l'utilisateur pour le reste de la session
        row = _find_or_create_user(pseudo, email)
        _user_id = row["id_utilisateur"]
        _pseudo = row.get("pseudo") or pseudo
        _login_email = email
        try:
            _created_at = str(res.user.created_at)[:10]   # garde "AAAA-MM-JJ"
        except Exception:
            _created_at = None
        return True, None
    except Exception as e:
        print("Erreur connexion :", e)
        return False, "Erreur de connexion à la base de données."


def sign_out():
    """Déconnecte l'utilisateur."""
    global _user_id, _pseudo, _login_email, _created_at
    try:
        client().auth.sign_out()
    except Exception as e:
        print("Erreur déconnexion :", e)
    # on efface les infos en mémoire : l'appli repasse en mode invité
    _user_id = _pseudo = _login_email = _created_at = None


# ─────────────────────────── PROFIL ───────────────────────────
def update_pseudo(nouveau):
    """Change le pseudo. Renvoie (True, "") ou (False, "message d'erreur").

    On ne touche PAS à l'adresse de connexion (Supabase refuse de la modifier
    sans vraie confirmation par mail) : on met à jour le pseudo dans la table
    utilisateurs et on y mémorise l'adresse de connexion, pour que le nouveau
    pseudo permette aussi de se connecter.
    """
    global _pseudo
    if _user_id is None:
        return False, "Tu n'es pas connecté."

    nouveau = (nouveau or "").strip()
    if not nouveau:
        return False, "Choisis un pseudo."

    try:
        # le pseudo doit être unique : on vérifie qu'un AUTRE utilisateur ne l'a pas
        pris = (client().table(T_USERS).select("id_utilisateur")
                .eq("pseudo", nouveau).execute().data)
        if any(r["id_utilisateur"] != _user_id for r in pris):
            return False, "Ce pseudo est déjà utilisé."

        (client().table(T_USERS)
         .update({"pseudo": nouveau, "mot_de_passe": _login_email})
         .eq("id_utilisateur", _user_id).execute())

        _pseudo = nouveau
        return True, ""
    except Exception as e:
        print("Erreur update_pseudo :", e)
        return False, f"Impossible de changer le pseudo : {e}"


def change_password(ancien, nouveau):
    """Change le mot de passe. Renvoie (True, "") ou (False, "message d'erreur")."""
    if _user_id is None or _login_email is None:
        return False, "Tu n'es pas connecté."

    # on vérifie l'ancien mot de passe en se reconnectant
    try:
        client().auth.sign_in_with_password({"email": _login_email, "password": ancien})
    except Exception:
        return False, "Mot de passe actuel incorrect."

    try:
        # "current_password" : exigé car « Require current password when updating »
        # est activé dans Supabase
        client().auth.update_user({"password": nouveau, "current_password": ancien})
        return True, ""
    except Exception as e:
        print("Erreur change_password :", e)
        return False, f"Impossible de changer le mot de passe : {e}"


def get_user_ratings():
    """Toutes les notes de l'utilisateur (films + jeux), les plus récentes d'abord.

    [{"kind": "film" | "jeu", "title": ..., "note": 4, "date": "2026-11-20",
      "comment": "..."}, ...]
    """
    if _user_id is None:
        return []

    result = []
    for kind in ("film", "jeu"):       # on traite les films, puis les jeux
        col = COL[kind]
        try:
            # 1) les notes de l'utilisateur (elles ne contiennent que l'id du film/jeu)
            rows = (client().table(T_NOTE[kind])
                    .select(f"{col}, note, commentaire, date_critique")
                    .eq("id_utilisateur", _user_id).execute().data)
            if not rows:
                continue

            # 2) une seule requête pour récupérer les titres de tous ces ids
            table, title_col = T_CATALOG[kind]
            ids = [r[col] for r in rows if r.get(col) is not None]
            titres = {
                t[col]: t[title_col]
                for t in (client().table(table).select(f"{col}, {title_col}")
                          .in_(col, ids).execute().data)
            }

            # 3) on assemble une liste uniforme pour les films et les jeux
            for r in rows:
                result.append({
                    "kind": kind,
                    "title": titres.get(r.get(col), "—"),
                    "note": r.get("note") or 0,
                    "date": str(r.get("date_critique") or "")[:10],
                    "comment": r.get("commentaire") or "",
                })
        except Exception as e:
            print("Erreur get_user_ratings :", e)

    # tri par date décroissante (le format AAAA-MM-JJ se trie comme du texte)
    result.sort(key=lambda r: r["date"], reverse=True)
    return result


# ─────────────────────────── FAVORIS / NOTES ───────────────────────────
def get_favorites(kind):
    """Ensemble des ids favoris de l'utilisateur pour ce type ("film" ou "jeu")."""
    col = COL[kind]
    if _user_id is None:      # pas connecté : aucun favori à chercher
        return set()
    try:
        rows = (client().table(T_FAV).select(col)
                .eq("id_utilisateur", _user_id).execute().data)
        return {r[col] for r in rows if r.get(col) is not None}
    except Exception as e:
        print("Erreur get_favorites :", e)
        return set()


def toggle_favorite(kind, item_id):
    """Ajoute le favori s'il n'existe pas, le retire sinon.
    Renvoie True (ajouté), False (retiré) ou None (erreur)."""
    col = COL[kind]
    try:
        q = client().table(T_FAV).select("id_favori").eq("id_utilisateur", _user_id).eq(col, item_id)
        existing = q.execute().data
        if existing:
            client().table(T_FAV).delete().eq("id_favori", existing[0]["id_favori"]).execute()
            return False
        client().table(T_FAV).insert(
            {"id_utilisateur": _user_id, col: item_id, "favoris": True}
        ).execute()
        return True
    except Exception as e:
        print("Erreur toggle_favorite :", e)
        return None


def save_rating(kind, item_id, note, commentaire=None):
    """Enregistre la note et le commentaire. Renvoie True si ça a marché."""
    col = COL[kind]
    try:
        # upsert = "insère, ou met à jour si la ligne existe déjà"
        # (une seule critique par utilisateur et par film/jeu)
        client().table(T_NOTE[kind]).upsert(
            {
                "id_utilisateur": _user_id,
                col: item_id,
                "note": note,
                "commentaire": commentaire,
            },
            on_conflict=f"id_utilisateur,{col}",
        ).execute()
        return True
    except Exception as e:
        print("Erreur save_rating :", e)
        return False


def get_rating(kind, item_id):
    """Note de l'utilisateur pour ce film/jeu (0 s'il n'a pas noté)."""
    col = COL[kind]
    try:
        rows = (
            client().table(T_NOTE[kind])
            .select("note")
            .eq("id_utilisateur", _user_id)
            .eq(col, item_id)
            .execute()
            .data
        )
        return rows[0]["note"] if rows else 0
    except Exception as e:
        print("Erreur get_rating :", e)
        return 0

def get_average(kind, item_id):
    """Renvoie (moyenne, nombre de notes) pour ce film / jeu, ou (0, 0) s'il n'y a aucune note."""
    col = COL[kind]
    try:
        rows = (client().table(T_NOTE[kind]).select("note")
                .eq(col, item_id).execute().data)
        notes = [r["note"] for r in rows if r.get("note")]
        if not notes:
            return 0, 0
        return sum(notes) / len(notes), len(notes)
    except Exception as e:
        print("Erreur get_average :", e)
        return 0, 0

def get_user_review(kind, item_id):
    """Critique (note + commentaire) de l'utilisateur, ou None s'il n'en a pas."""
    if _user_id is None:
        return None
    col = COL[kind]
    try:
        rows = (
            client()
            .table(T_NOTE[kind])
            .select("note, commentaire")
            .eq("id_utilisateur", _user_id)
            .eq(col, item_id)
            .limit(1)
            .execute()
            .data
        )
        return rows[0] if rows else None
    except Exception as e:
        print("Erreur get_user_review :", e)
        return None


def get_reviews(kind, item_id):
    """Toutes les critiques d'un film/jeu (de tous les utilisateurs), avec le pseudo."""
    col = COL[kind]

    try:
        rows = (
            client()
            .table(T_NOTE[kind])
            .select("id_utilisateur, note, commentaire, date_critique")
            .eq(col, item_id)
            .order("date_critique", desc=True)   # les plus récentes d'abord
            .execute()
            .data
        )

        if not rows:
            return []
        # Récupération des pseudos : les critiques ne contiennent que l'id de
        # l'utilisateur, on va chercher les pseudos en une seule requête
        user_ids = {
            row["id_utilisateur"]
            for row in rows
            if row.get("id_utilisateur") is not None
        }
        users = (
            client()
            .table(T_USERS)
            .select("id_utilisateur, pseudo")
            .in_("id_utilisateur", list(user_ids))
            .execute()
            .data
        )
        pseudos = {
            user["id_utilisateur"]: user["pseudo"]
            for user in users
        }
        # on ajoute le pseudo à chaque critique
        for row in rows:
            row["pseudo"] = pseudos.get(
                row.get("id_utilisateur"),
                "Utilisateur"
            )
        return rows
    except Exception as e:
        print("Erreur get_reviews :", e)
        return []


# ─────────────────────────── LISTE "À VOIR PLUS TARD" ───────────────────────────
def add_watchlist(kind, item_id):
    """Ajoute à la liste (sans doublon). Renvoie True si OK."""
    col = COL[kind]
    try:
        exists = (client().table(T_LATER).select(col)
                  .eq("id_utilisateur", _user_id).eq(col, item_id).execute().data)
        if not exists:
            client().table(T_LATER).insert({"id_utilisateur": _user_id, col: item_id}).execute()
        return True
    except Exception as e:
        print("Erreur add_watchlist :", e)
        return False


def get_watchlist(kind):
    """Ensemble des ids présents dans la liste "plus tard" de l'utilisateur."""
    col = COL[kind]
    if _user_id is None:
        return set()
    try:
        rows = (client().table(T_LATER).select(col)
                .eq("id_utilisateur", _user_id).execute().data)
        return {r[col] for r in rows if r.get(col) is not None}
    except Exception as e:
        print("Erreur get_watchlist :", e)
        return set()


def toggle_watchlist(kind, item_id):
    """Ajoute à la liste ou la retire. Renvoie True (ajouté), False (retiré), None (erreur)."""
    col = COL[kind]
    try:
        q = (client().table(T_LATER).select(col)
             .eq("id_utilisateur", _user_id).eq(col, item_id).execute().data)
        if q:
            (client().table(T_LATER).delete()
             .eq("id_utilisateur", _user_id).eq(col, item_id).execute())
            return False
        client().table(T_LATER).insert({"id_utilisateur": _user_id, col: item_id}).execute()
        return True
    except Exception as e:
        print("Erreur toggle_watchlist :", e)
        return None
