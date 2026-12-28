"""Outils partagés : fichiers, dates, appels réseau."""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(os.environ.get("LACOTE_DOSSIER", Path(__file__).resolve().parent.parent))
DATA = RACINE / "data"
POSTS = RACINE / "posts"
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
AGENT = "LaCoteTCG/1.0 (page Instagram collection Pokemon)"


class Arret(Exception):
    """Le robot préfère ne rien publier plutôt que publier n'importe quoi."""


def maintenant():
    force = os.environ.get("LACOTE_DATE")
    if force:
        return datetime.fromisoformat(force).replace(tzinfo=ZoneInfo("Europe/Paris"))
    return datetime.now(ZoneInfo("Europe/Paris"))


def lire(chemin, defaut=None):
    chemin = Path(chemin)
    if not chemin.exists():
        return defaut
    return json.loads(chemin.read_text(encoding="utf-8"))


def ecrire(chemin, contenu):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_suffix(".tmp")
    provisoire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding="utf-8")
    provisoire.replace(chemin)


def config():
    return lire(RACINE / "config.json")


def telecharger(url, essais=3, delai=30):
    """Renvoie les octets, ou None si la page n'existe pas."""
    for essai in range(essais):
        try:
            demande = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(demande, timeout=delai) as reponse:
                return reponse.read()
        except urllib.error.HTTPError as erreur:
            if erreur.code == 404:
                return None
            if erreur.code not in (429, 500, 502, 503, 504) or essai == essais - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if essai == essais - 1:
                raise
        time.sleep(3 * (essai + 1))


def telecharger_json(url):
    brut = telecharger(url)
    return None if brut is None else json.loads(brut)


def euros(valeur):
    if valeur >= 100:
        return f"{round(valeur):,}".replace(",", "\u00a0") + "\u00a0€"
    return f"{valeur:.2f}".replace(".", ",") + "\u00a0€"


def pourcent(valeur):
    signe = "+" if valeur >= 0 else "−"
    return f"{signe}{abs(valeur):.0f}\u00a0%"
