"""
Accès aux données Supabase pour l'application Games & Films.

Prérequis :
    pip install supabase python-dotenv.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

# Lit le fichier db.env (ou .env) situé à côté de db.py
for _nom in ("db.env", ".env"):
    load_dotenv(Path(__file__).with_name(_nom))

_client = None


def client():
    global _client
    if _client is None:
        url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
        if not url or not key:
            raise RuntimeError("SUPABASE_URL / SUPABASE_KEY manquants dans le fichier .env")
        _client = create_client(url, key)
    return _client


def get_films():
    try:
        return client().table("film").select("*").order("titre").execute().data
    except Exception as e:
        print("Erreur Supabase (film) :", e)
        return []


def get_games():
    try:
        return client().table("jeu_video").select("*").order("nom_jeu").execute().data
    except Exception as e:
        print("Erreur Supabase (jeu_video) :", e)
        return []

def _email(pseudo):
    return f"{pseudo.strip().lower()}@gmail.com"

def sign_up(pseudo, password, preference="Les deux"):
    try:
        client().auth.sign_up({
            "email": _email(pseudo),
            "password": password,
            "options": {"data": {"pseudo": pseudo, "preference": preference}},
        })
        return True, None
    except Exception as e:
        print("Erreur inscription :", e)
        return False, str(e)


T_USERS = "utilisateurs"
T_FAV = "mettre"
T_NOTE = {"film": "critiquer_film", "jeu": "critiquer_jeu"}
T_LATER = "a_voir_plus_tard"
COL = {"film": "id_film", "jeu": "id_jeu"}

# table du catalogue et colonne du titre, pour retrouver le nom d'un film / jeu noté
T_CATALOG = {"film": ("film", "titre"), "jeu": ("jeu_video", "nom_jeu")}

# Informations de l'utilisateur connecté (remplies par sign_in)
_user_id = None
_pseudo = None
_login_email = None
_created_at = None


def current_user_id():
    return _user_id


def current_pseudo():
    return _pseudo


def current_email():
    return _login_email


def member_since():
    """Date d'inscription au format 'AAAA-MM-JJ' (None si inconnue)."""
    return _created_at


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
    global _user_id, _pseudo, _login_email, _created_at
    pseudo = pseudo.strip()

    # adresses à essayer : celle mémorisée (si le pseudo a été changé), puis pseudo@gmail.com
    emails = []
    memorise = _login_email_for(pseudo)
    if memorise:
        emails.append(memorise)
    if _email(pseudo) not in emails:
        emails.append(_email(pseudo))

    res, email = None, None
    for candidat in emails:
        try:
            res = client().auth.sign_in_with_password({"email": candidat, "password": password})
            email = candidat
            break
        except Exception as e:
            print("Erreur connexion :", e)
    if res is None:
        return False, "Pseudo ou mot de passe incorrect."

    try:
        row = _find_or_create_user(pseudo, email)
        _user_id = row["id_utilisateur"]
        _pseudo = row.get("pseudo") or pseudo
        _login_email = email
        try:
            _created_at = str(res.user.created_at)[:10]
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
    for kind in ("film", "jeu"):
        col = COL[kind]
        try:
            rows = (client().table(T_NOTE[kind])
                    .select(f"{col}, note, commentaire, date_critique")
                    .eq("id_utilisateur", _user_id).execute().data)
            if not rows:
                continue

            table, title_col = T_CATALOG[kind]
            ids = [r[col] for r in rows if r.get(col) is not None]
            titres = {
                t[col]: t[title_col]
                for t in (client().table(table).select(f"{col}, {title_col}")
                          .in_(col, ids).execute().data)
            }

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

    result.sort(key=lambda r: r["date"], reverse=True)
    return result


# ─────────────────────────── FAVORIS / NOTES ───────────────────────────
def get_favorites(kind):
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
    col = COL[kind]
    try:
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

def get_user_review(kind, item_id):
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
    col = COL[kind]

    try:
        rows = (
            client()
            .table(T_NOTE[kind])
            .select("id_utilisateur, note, commentaire, date_critique")
            .eq(col, item_id)
            .order("date_critique", desc=True)
            .execute()
            .data
        )

        if not rows:
            return []
        # Récupération des pseudos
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
        for row in rows:
            row["pseudo"] = pseudos.get(
                row.get("id_utilisateur"),
                "Utilisateur"
            )
        return rows
    except Exception as e:
        print("Erreur get_reviews :", e)
        return []

def add_watchlist(kind, item_id):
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