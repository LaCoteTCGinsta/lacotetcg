"""Relève chaque jour les cartes françaises et leurs prix Cardmarket via TCGdex."""
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from commun import Arret, DATA, config, ecrire, lire, maintenant, telecharger_json

API = os.environ.get("TCGDEX_API", "https://api.tcgdex.net/v2/fr")


def extensions_recentes(nombre):
    """Les dernières extensions sorties, sans celles du jeu mobile Pocket."""
    connues = lire(DATA / "extensions.json", {})
    liste = telecharger_json(f"{API}/sets") or []
    nouvelles = [e["id"] for e in liste if e["id"] not in connues]
    with ThreadPoolExecutor(5) as groupe:
        details = list(groupe.map(lambda cle: telecharger_json(f"{API}/sets/{cle}"), nouvelles))
    for cle, detail in zip(nouvelles, details):
        if detail:
            connues[cle] = {
                "nom": detail["name"],
                "date": detail.get("releaseDate") or "",
                "serie": (detail.get("serie") or {}).get("id", ""),
                "officiel": (detail.get("cardCount") or {}).get("official", 0),
                "total": (detail.get("cardCount") or {}).get("total", 0),
            }
    ecrire(DATA / "extensions.json", connues)
    jour = maintenant().date().isoformat()
    retenues = [
        (cle, e) for cle, e in connues.items()
        if e["serie"] != "tcgp" and e["date"] and e["date"] <= jour and e["total"] > e["officiel"] > 0
    ]
    retenues.sort(key=lambda paire: paire[1]["date"], reverse=True)
    return retenues[:nombre]


def prix(carte):
    """Moyennes 7 et 30 jours en euros. Les cartes uniquement brillantes ont leurs prix dans les champs « holo »."""
    releve = ((carte.get("pricing") or {}).get("cardmarket")) or {}
    if releve.get("unit") not in (None, "EUR"):
        return None
    for suffixe in ("", "-holo"):
        p7, p30, tendance = (releve.get(cle + suffixe) for cle in ("avg7", "avg30", "trend"))
        if p7 and p30 and tendance:
            return {"p7": p7, "p30": p30, "tendance": tendance, "maj": releve.get("updated", "")}
    return None


def relever():
    reglages = config()["cartes"]
    a_lire = []
    for cle, extension in extensions_recentes(reglages["nombre_extensions"]):
        detail = telecharger_json(f"{API}/sets/{cle}") or {}
        for carte in detail.get("cards", []):
            chiffres = re.fullmatch(r"\d+", carte["localId"])
            # Les cartes au-dessus du numéro officiel : illustrations rares, celles que tout le monde cherche.
            if chiffres and int(carte["localId"]) > extension["officiel"] and carte.get("image"):
                a_lire.append((carte["id"], cle, extension))

    def lire_carte(element):
        identifiant, cle, extension = element
        try:
            carte = telecharger_json(f"{API}/cards/{identifiant}")
        except Exception:
            return None
        valeurs = prix(carte) if carte else None
        if not valeurs or not carte.get("image"):
            return None
        return {
            "id": identifiant, "nom": carte["name"], "numero": carte["localId"], "extension": extension["nom"],
            "extension_id": cle, "officiel": extension["officiel"], "image": carte["image"] + "/high.webp", **valeurs,
        }

    with ThreadPoolExecutor(5) as groupe:
        cartes = [c for c in groupe.map(lire_carte, a_lire) if c]
    if len(cartes) < 30:
        raise Arret(f"Seulement {len(cartes)} cartes avec un prix : la source a un souci, on ne publie pas.")
    verifier_fraicheur(cartes, reglages["age_maxi_des_prix_en_jours"])

    jour = maintenant().date().isoformat()
    ecrire(DATA / "cartes.json", {"jour": jour, "cartes": cartes})
    if maintenant().weekday() == 0:
        # Un relevé par semaine : dans quelques mois, il permettra les posts « il y a un an, aujourd'hui ».
        historique = lire(DATA / "historique.json", {})
        for carte in cartes:
            historique.setdefault(carte["id"], {})[jour] = round(carte["p7"], 2)
        ecrire(DATA / "historique.json", historique)
    return cartes


def verifier_fraicheur(cartes, jours):
    dates = []
    for carte in cartes:
        try:
            date = datetime.fromisoformat(carte["maj"].replace("Z", "+00:00"))
            dates.append(date if date.tzinfo else date.replace(tzinfo=timezone.utc))
        except ValueError:
            continue
    if dates and (maintenant() - max(dates)).days > jours:
        raise Arret("Les prix n'ont pas été mis à jour récemment : on ne publie pas de vieux chiffres.")
