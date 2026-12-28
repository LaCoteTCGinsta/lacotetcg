"""Publication par l'API officielle d'Instagram (connexion Instagram, compte professionnel)."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from commun import Arret, DATA, ecrire, lire, maintenant

HOTE = os.environ.get("INSTAGRAM_API", "https://graph.instagram.com")
PAUSE = float(os.environ.get("INSTAGRAM_PAUSE", "5"))


def appel(methode, chemin, **champs):
    champs["access_token"] = os.environ["INSTAGRAM_TOKEN"]
    corps = urllib.parse.urlencode(champs)
    if methode == "GET":
        demande = urllib.request.Request(f"{HOTE}/{chemin}?{corps}")
    else:
        demande = urllib.request.Request(f"{HOTE}/{chemin}", data=corps.encode(), method="POST")
    try:
        with urllib.request.urlopen(demande, timeout=60) as reponse:
            return json.loads(reponse.read())
    except urllib.error.HTTPError as erreur:
        # Le message d'Instagram, sans jamais afficher la clé.
        try:
            detail = json.loads(erreur.read())["error"]["message"]
        except Exception:
            detail = str(erreur.code)
        raise Arret(f"Instagram refuse ({chemin.split('/')[-1]}) : {detail}") from None


def attendre(conteneur):
    for _ in range(40):
        etat = appel("GET", conteneur, fields="status_code")["status_code"]
        if etat == "FINISHED":
            return
        if etat in ("ERROR", "EXPIRED"):
            raise Arret(f"Instagram n'a pas pu lire une image (état {etat}).")
        time.sleep(PAUSE)
    raise Arret("Instagram met trop de temps à préparer les images.")


def publier(post, adresses):
    compte = appel("GET", "me", fields="user_id,username")["user_id"]
    # Si un lancement précédent a publié puis planté, on ne poste pas deux fois.
    recents = appel("GET", f"{compte}/media", fields="id,caption,timestamp", limit=5).get("data", [])
    for media in recents:
        jour = datetime.strptime(media["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(maintenant().tzinfo).date()
        if jour == maintenant().date() and media.get("caption", "").strip() == post["legende"].strip():
            return media["id"]
    enfants = []
    for adresse in adresses:
        enfants.append(appel("POST", f"{compte}/media", image_url=adresse, is_carousel_item="true")["id"])
    for enfant in enfants:
        attendre(enfant)
    carrousel = appel("POST", f"{compte}/media", media_type="CAROUSEL", children=",".join(enfants), caption=post["legende"])["id"]
    attendre(carrousel)
    return appel("POST", f"{compte}/media_publish", creation_id=carrousel)["id"]


def relever_reactions():
    """Note les likes et commentaires (les commentaires comptent triple) pour repérer les formats qui marchent."""
    journal = lire(DATA / "journal.json", [])
    aujourd_hui = maintenant().date()
    for post in journal[-14:]:
        if post.get("media") and post["jour"] != aujourd_hui.isoformat():
            try:
                m = appel("GET", post["media"], fields="like_count,comments_count")
                post["reactions"] = m.get("like_count", 0) + 3 * m.get("comments_count", 0)
            except Arret:
                continue
    ecrire(DATA / "journal.json", journal)


def renouveler_cle():
    """La clé dure 60 jours. Renvoie la nouvelle, à ranger dans les secrets GitHub."""
    return appel("GET", "refresh_access_token", grant_type="ig_refresh_token")["access_token"]
