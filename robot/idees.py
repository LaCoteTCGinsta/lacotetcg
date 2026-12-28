"""Choisit le sujet du jour, les cartes et la légende."""
import random
from datetime import date

from commun import Arret, DATA, JOURS, config, lire, maintenant, pourcent


def variation(carte):
    return (carte["p7"] / carte["p30"] - 1) * 100


def deja_vues(jours):
    aujourd_hui = maintenant().date()
    vues = set()
    for post in lire(DATA / "journal.json", []):
        if 0 < (aujourd_hui - date.fromisoformat(post["jour"])).days < jours:
            vues.update(post["cartes"])
    return vues


def format_du_jour():
    reglages = config()
    jour = JOURS[maintenant().weekday()]
    if jour == reglages["jour_joker"]:
        gagnant = meilleur_format()
        if gagnant:
            return gagnant
    return reglages["planning"][jour]


def meilleur_format():
    """Après un mois, le jour joker reprend le format qui fait le plus réagir."""
    notes = {}
    for post in lire(DATA / "journal.json", []):
        if post.get("reactions") is not None:
            notes.setdefault(post["format"], []).append(post["reactions"])
    if sum(map(len, notes.values())) < 20:
        return None
    moyennes = {f: sum(n) / len(n) for f, n in notes.items() if len(n) >= 3}
    return max(moyennes, key=moyennes.get) if moyennes else None


def choisir(cartes, format_voulu=None):
    r = config()["cartes"]
    hasard = random.Random(maintenant().date().isoformat())
    vues = deja_vues(r["jours_sans_repeter_une_carte"])
    # Moyenne 7 jours et tendance Cardmarket doivent se rejoindre : un gros écart, c'est une ou deux ventes bizarres.
    libres = [c for c in cartes if c["id"] not in vues and abs(c["p7"] / c["tendance"] - 1) * 100 <= r["ecart_maxi_avec_la_tendance"]]
    solides = [
        c for c in libres
        if c["p30"] >= r["prix_mini"] and r["variation_mini"] <= abs(variation(c)) <= r["variation_maxi"]
        # La tendance Cardmarket doit confirmer le mouvement, sinon c'est une vente isolée.
        and (c["tendance"] > c["p30"]) == (c["p7"] > c["p30"])
    ]
    voulu = format_voulu or format_du_jour()
    for nom in [voulu, "devine", "extension", "budget"]:
        post = FORMATS[nom](libres, solides, hasard, r)
        if post:
            post["format"] = nom
            return post
    raise Arret("Pas assez de cartes fiables aujourd'hui : on ne publie pas.")


def hausses(libres, solides, hasard, r):
    top = sorted((c for c in solides if variation(c) > 0), key=variation, reverse=True)[:5]
    if len(top) < 5:
        return None
    return {"cartes": top, "legende": legende(hasard, [
        f"{pourcent(variation(top[0]))} pour la première. Et tu l'as peut-être dans ton classeur 👀",
        f"5 cartes qui grimpent en ce moment, et la numéro 1 prend {pourcent(variation(top[0]))} 🔥",
    ], "T'en as une dans ton classeur ? Dis-moi laquelle 👇")}


def baisses(libres, solides, hasard, r):
    top = sorted((c for c in solides if variation(c) < 0), key=variation)[:5]
    if len(top) < 5:
        return None
    return {"cartes": top, "legende": legende(hasard, [
        f"{top[0]['nom']} : {pourcent(variation(top[0]))}. Aïe 🥶",
        f"5 cartes qui dégringolent, et {top[0]['nom']} en tête 📉",
    ], "Tu gardes ou tu lâches ? 👇")}


def devine(libres, solides, hasard, r):
    possibles = [c for c in libres if 15 <= c["p7"] <= 1500 and abs(variation(c)) <= 40]
    if not possibles:
        return None
    carte = hasard.choice(sorted(possibles, key=lambda c: c["p7"], reverse=True)[:60])
    vrai = carte["p7"]
    place = hasard.randrange(4)
    choix = [arrondi(vrai * 1.75 ** (i - place)) for i in range(4)]
    choix[place] = arrondi(vrai)
    return {"cartes": [carte], "choix": choix, "bonne": "ABCD"[place], "legende": legende(hasard, [
        f"{carte['nom']} de {carte['extension']} : tu dis combien ? 🤔",
        "Réponds AVANT de swiper. Pas de triche 👀",
    ], "A, B, C ou D ? Mets ta réponse en commentaire 👇")}


def duel(libres, solides, hasard, r):
    possibles = sorted((c for c in libres if c["p7"] >= 20), key=lambda c: c["p7"])
    paires = [(a, b) for a, b in zip(possibles, possibles[3:]) if 1.12 <= b["p7"] / a["p7"] <= 1.8 and a["nom"] != b["nom"] and b["tendance"] > a["tendance"]]
    if not paires:
        return None
    paire = list(hasard.choice(paires))
    hasard.shuffle(paire)
    return {"cartes": paire, "legende": legende(hasard, [
        f"{paire[0]['nom']} ou {paire[1]['nom']} : laquelle vaut le plus ? ⚔️",
        "Une seule des deux vaut plus cher. Tu mises sur laquelle ? ⚔️",
    ], "Gauche ou droite ? Réponds avant de swiper 👇")}


def extension(libres, solides, hasard, r):
    groupes = {}
    for carte in libres:
        groupes.setdefault(carte["extension_id"], []).append(carte)
    groupes = [sorted(g, key=lambda c: c["p7"], reverse=True)[:5] for _, g in sorted(groupes.items()) if len(g) >= 5]
    groupes = [g for g in groupes if g[0]["p7"] >= 30]
    if not groupes:
        return None
    top = hasard.choice(groupes)
    return {"cartes": top, "legende": legende(hasard, [
        f"Les 5 cartes à chercher dans {top[0]['extension']} 💎",
        f"T'as ouvert du {top[0]['extension']} ? Vérifie que t'as pas raté ça 👀",
    ], "Laquelle tu veux tirer ? 👇")}


def budget(libres, solides, hasard, r):
    possibles = [c for c in libres if r["prix_budget_mini"] <= c["p7"] <= r["prix_budget_maxi"]]
    if len(possibles) < 4:
        return None
    top = sorted(hasard.sample(sorted(possibles, key=lambda c: c["id"]), 4), key=lambda c: c["p7"], reverse=True)
    return {"cartes": top, "legende": legende(hasard, [
        f"4 cartes stylées à moins de {r['prix_budget_maxi']} € 💸",
        f"Pas besoin de vendre un rein : 4 pépites sous les {r['prix_budget_maxi']} € 💸",
    ], "Laquelle irait dans ton classeur ? 👇")}


FORMATS = {"hausses": hausses, "baisses": baisses, "devine": devine, "duel": duel, "extension": extension, "budget": budget}


def arrondi(valeur):
    pas = 1 if valeur < 50 else 5 if valeur < 200 else 10 if valeur < 1000 else 50
    return max(pas, round(valeur / pas) * pas)


def legende(hasard, accroches, question):
    reglages = config()
    boutique = reglages["boutique"]
    lignes = [hasard.choice(accroches), question]
    if JOURS[maintenant().weekday()] in boutique["jours_de_pub"]:
        lignes.append(f"Publicité : je tiens aussi la boutique {boutique['nom']}, cartes et displays scellés. Lien en bio 🔗")
    else:
        affilies = " (liens affiliés)" if str(reglages["affiliation_ebay"]["campagne"]).strip() else ""
        lignes.append(f"Les cartes du jour sont en bio{affilies} 🔗")
    lignes.append("Prix : moyenne Cardmarket sur 7 jours, toutes langues. Pour info, pas un conseil d'achat.")
    lignes.append(" ".join(reglages["hashtags"][:5]))
    return "\n\n".join(lignes)
