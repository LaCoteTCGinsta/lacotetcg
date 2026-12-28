"""Point d'entrée : python robot/lancer.py preparer | apercu | publier | renouveler"""
import os
import sys

import bio
import cartes
import idees
import instagram
import slides
from commun import Arret, DATA, POSTS, config, ecrire, lire, maintenant


def brouillon_pret(jour):
    return os.environ.get("PUBLIER") != "oui" and (lire(DATA / "a_publier.json") or {}).get("jour") == jour


def deja_publie(jour):
    return any(p["jour"] == jour for p in lire(DATA / "journal.json", []))


def preparer(format_voulu=None):
    jour = maintenant().date().isoformat()
    force = os.environ.get("FORCER") == "oui"
    if not force and (maintenant().hour < config()["heure_publication"] or deja_publie(jour) or brouillon_pret(jour)):
        print("Rien à faire maintenant.")
        return
    if os.environ.get("INSTAGRAM_TOKEN"):
        instagram.relever_reactions()
    releve = cartes.relever()
    post = idees.choisir(releve, format_voulu)
    post["jour"] = jour
    post["slides"] = slides.dessiner(post)
    bio.construire(post)
    ecrire(DATA / "a_publier.json", post)
    (POSTS / jour / "legende.txt").write_text(post["legende"], encoding="utf-8")
    print(f"Post prêt : {post['format']}, {len(post['slides'])} slides.")


def apercu():
    """Un exemple de chaque format, à regarder avant de se lancer. Rien n'est publié."""
    releve, resume = cartes.relever(), []
    for nom in idees.FORMATS:
        post = idees.choisir(releve, nom)
        if post["format"] != nom:
            print(f"{nom} : pas assez de cartes aujourd'hui.")
            continue
        post["slides"] = slides.dessiner(post, POSTS / "apercu" / nom)
        prises = {c["id"] for c in post["cartes"]}
        releve = [c for c in releve if c["id"] not in prises]
        resume.append(post)
        print(f"{nom} : {len(post['slides'])} slides")
    ecrire(POSTS / "apercu" / "posts.json", resume)


def publier():
    post = lire(DATA / "a_publier.json")
    if not post or post["jour"] != maintenant().date().isoformat() or deja_publie(post["jour"]):
        print("Rien à publier.")
        return
    if os.environ.get("PUBLIER") != "oui":
        print("Mode brouillon : le post est dans le dossier posts, rien n'est parti sur Instagram.")
        return
    media = instagram.publier(post, [f"{os.environ['ADRESSE_IMAGES']}/{s}" for s in post["slides"]])
    journal = lire(DATA / "journal.json", [])
    journal.append({"jour": post["jour"], "format": post["format"], "media": media, "cartes": [c["id"] for c in post["cartes"]], "reactions": None})
    ecrire(DATA / "journal.json", journal)
    print("Publié sur Instagram.")


if __name__ == "__main__":
    try:
        action = sys.argv[1]
        if action == "preparer":
            preparer(sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] in idees.FORMATS else None)
        elif action == "apercu":
            apercu()
        elif action == "publier":
            publier()
        elif action == "renouveler":
            print(instagram.renouveler_cle())
        else:
            sys.exit("Action inconnue")
    except Arret as arret:
        sys.exit(f"ARRÊT : {arret}")
