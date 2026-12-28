"""Page « lien en bio » : tes produits en stock d'abord, puis les cartes du jour sur eBay."""
import html
import json
from urllib.parse import quote_plus, urlencode

from commun import RACINE, config, maintenant, telecharger


def lien_ebay(carte):
    recherche = f"{carte['nom']} {carte['numero']}/{carte['officiel']}"
    campagne = str(config()["affiliation_ebay"]["campagne"]).strip()
    url = f"https://www.ebay.fr/sch/i.html?_nkw={quote_plus(recherche)}"
    if campagne:
        url += "&" + urlencode({"mkcid": 1, "mkrid": "709-53476-19255-0", "siteid": 71, "campid": campagne,
                                "customid": "bio", "toolid": 10001, "mkevt": 1})
    return url


def produits_en_stock():
    b = config()["boutique"]
    try:
        catalogue = json.loads(telecharger(f"{b['url']}/products.json?limit=100") or b"{}").get("products", [])
    except Exception:
        return []
    dispo = [p for p in catalogue if p.get("images") and any(v.get("available") for v in p.get("variants", []))]
    return dispo[:b["produits_affiches"]]


def construire(post):
    r, b, e = config(), config()["boutique"], html.escape
    suivi = "utm_source=instagram&utm_medium=bio&utm_campaign=lacotetcg"
    produits = "".join(
        f'<li><a href="{e(b["url"])}/products/{e(p["handle"])}?{suivi}"><img src="{e(p["images"][0]["src"])}" alt="" loading="lazy"><span>{e(p["title"])}</span></a></li>'
        for p in produits_en_stock())
    cartes = "".join(
        f'<li><a href="{e(lien_ebay(c))}" rel="sponsored nofollow">{e(c["nom"])}<small>{e(c["extension"])}, {c["numero"]}/{c["officiel"]}</small></a></li>' for c in post["cartes"])
    affiliation = "<p>Liens affiliés : si tu achètes sur eBay en passant par ici, je touche une petite commission. Tu ne paies pas plus cher.</p>" \
        if str(r["affiliation_ebay"]["campagne"]).strip() else ""
    page = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{e(r['nom_page'])}</title><style>
@font-face{{font-family:Anton;src:url(polices/anton-latin-400-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:600;src:url(polices/barlow-condensed-latin-600-normal.woff2)}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:#b30f07;color:#fff;font:600 20px/1.35 Barlow,sans-serif}}
main{{max-width:620px;margin:auto;padding:28px 18px 48px}}h1,h2{{font-family:Anton;font-weight:400;line-height:1.15;margin:0}}
h1{{font-size:64px;color:#ffd91a;-webkit-text-stroke:12px #160503;paint-order:stroke fill;transform:rotate(-3deg)}}h2{{font-size:32px;margin:36px 0 14px}}
ul{{list-style:none;margin:0;padding:0;display:grid;gap:12px}}.shop{{grid-template-columns:1fr 1fr}}a{{color:inherit;text-decoration:none;display:block;background:#160503;padding:14px 16px}}
a:focus-visible{{outline:4px solid #ffd91a}}.shop img{{width:100%;aspect-ratio:1;object-fit:contain;background:#fff;display:block;margin-bottom:10px}}
small{{display:block;font-size:17px;color:#ffd9b0}}.tout{{background:#ffd91a;color:#160503;font-family:Anton;font-weight:400;font-size:26px;text-align:center;margin-top:14px}}p{{font-size:17px;margin:16px 0 0}}
</style><main><h1>{e(r['nom_page'])}</h1>
<h2>En stock dans ma boutique</h2><ul class="shop">{produits}</ul>
<a class="tout" href="{e(b['url'])}/?{suivi}">Voir tout {e(b['nom'])}</a>
<h2>Les cartes du post du jour</h2><ul>{cartes}</ul>{affiliation}
<p>{e(b['nom'])} est ma boutique. Mis à jour le {maintenant().strftime('%d/%m/%Y')}.</p></main></html>"""
    (RACINE / "index.html").write_text(page, encoding="utf-8")
