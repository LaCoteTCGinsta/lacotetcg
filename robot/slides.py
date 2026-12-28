"""Dessine les slides (1080 x 1350, JPEG) avec les vraies cartes."""
import html
import os
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from commun import Arret, POSTS, RACINE, config, euros, maintenant, pourcent, telecharger
from idees import variation

FEU, NUIT, EAU, JUNGLE = "feu", "nuit", "eau", "jungle"
THEMES = {
    FEU: dict(a="#e32a10", b="#b30f07", c1="#ffb11a", c2="rgba(255,120,20,.7)", point="#5e0503", encre="#160503", vif="#ffd91a", autre="#fff"),
    NUIT: dict(a="#12406b", b="#0c2f54", c1="#8fd4ff", c2="rgba(60,130,190,.5)", point="#05182e", encre="#03101f", vif="#7fd4ff", autre="#fff"),
    EAU: dict(a="#00a6cc", b="#0088b3", c1="#d8fbff", c2="rgba(120,230,250,.6)", point="#00587a", encre="#021c2b", vif="#ffd91a", autre="#fff"),
    JUNGLE: dict(a="#128a4c", b="#0b6b39", c1="#e9ff9a", c2="rgba(150,230,90,.5)", point="#053a1e", encre="#03190d", vif="#ffd91a", autre="#fff"),
}
STYLE_DU_FORMAT = {"hausses": FEU, "baisses": NUIT, "devine": JUNGLE, "duel": FEU, "extension": EAU, "budget": JUNGLE}

FLAMMES = """<svg viewBox="0 0 1080 520" style="position:absolute;left:0;top:950px;width:1080px;height:520px">
<path fill="#ff4b0a" d="M0 520V240C60 290 90 240 80 150C150 210 160 300 210 280C265 250 230 170 300 100C310 190 390 220 375 310C430 300 440 260 430 210C500 250 500 330 560 325C620 310 590 220 650 170C665 240 730 260 720 325C780 315 790 260 780 200C850 240 850 310 900 290C960 265 930 170 1000 90C1010 180 1070 210 1080 260V520Z"/>
<path fill="#ffd21a" d="M0 520V350C50 370 80 340 75 280C130 320 150 380 200 365C245 345 225 290 280 240C290 305 350 330 340 385C400 385 410 350 405 320C460 350 480 400 540 395C590 385 580 330 625 295C640 345 695 355 690 400C745 390 760 350 755 310C810 340 830 385 880 370C930 350 915 290 975 230C985 300 1050 320 1080 350V520Z"/></svg>"""


def vagues():
    def rang(y, debut, haut, couleur, ecume):
        trace = f"M{debut} {y}" + "".join(
            f"c70 0 120 {-haut * .4:.0f} 110 {-haut}c70 {haut * .25:.0f} 60 {haut} 160 {haut}" for _ in range(6))
        return (f'<path d="{trace}V900H{debut}Z" fill="{couleur}"/>'
                f'<path d="{trace}" fill="none" stroke="{ecume}" stroke-width="12" stroke-linejoin="round"/>')
    return ('<svg viewBox="0 0 1080 480" style="position:absolute;left:0;top:1000px;width:1080px;height:480px">'
            + rang(170, -60, 120, "#0069a3", "#fff") + rang(270, -200, 110, "#003f73", "#bdf3ff") + "</svg>")


def lune():
    return """<svg viewBox="0 0 400 400" style="position:absolute;left:420px;top:560px;width:780px;height:780px"><circle cx="200" cy="200" r="198" fill="#ffe14a"/><path d="M200 2a198 198 0 0 1 0 396A230 230 0 0 0 200 2Z" fill="#f5b81f"/><g fill="#f5b81f"><circle cx="120" cy="120" r="34"/><circle cx="90" cy="230" r="20"/><circle cx="190" cy="290" r="42"/></g></svg>"""


def feuilles():
    f = "M0 0C60 -90 60 -230 0 -330C-60 -230 -60 -90 0 0Z"
    brins = "".join(f'<g transform="translate({x} 520) rotate({a}) scale({s})"><path d="{f}" fill="{c}"/><path d="M0 0V-300" stroke="#03190d" stroke-width="6"/></g>'
                    for x, a, s, c in [(-10, 24, 1.1, "#0a5a2f"), (120, -14, .9, "#1fae5e"), (230, 20, .75, "#0a5a2f"), (420, -18, .6, "#1fae5e"),
                                       (560, 12, .7, "#0a5a2f"), (700, -20, .65, "#1fae5e"), (860, 16, .85, "#0a5a2f"), (980, -10, 1, "#1fae5e"), (1090, -26, 1.1, "#0a5a2f")])
    return f'<svg viewBox="0 0 1080 520" style="position:absolute;left:0;top:850px;width:1080px;height:520px">{brins}</svg>'


class Slides:
    def __init__(self, theme, total, images):
        self.t, self.theme, self.total, self.images, self.pages = THEMES[theme], theme, total, images, []

    def ajouter(self, *morceaux, suite="Glisse", decor=True, derriere=""):
        t, n = self.t, len(self.pages) + 1
        bas = {FEU: FLAMMES, EAU: vagues(), JUNGLE: feuilles(), NUIT: ""}[self.theme] if decor else ""
        fleche = (f'<div class="suite">{suite}<svg width="58" height="34" viewBox="0 0 58 34" fill="none" stroke="{t["vif"]}" stroke-width="7">'
                  '<path d="M0 17H50M34 3l16 14-16 14"/></svg></div>') if suite else ""
        self.pages.append(f"""<!doctype html><html lang="fr"><meta charset="utf-8"><style>
@font-face{{font-family:Anton;src:url(anton-latin-400-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:600;src:url(barlow-condensed-latin-600-normal.woff2)}}
@font-face{{font-family:Barlow;font-weight:800;src:url(barlow-condensed-latin-800-normal.woff2)}}
*{{box-sizing:border-box}}body{{margin:0}}
#p{{position:relative;width:1080px;height:1350px;overflow:hidden;color:#fff;font-family:Barlow,sans-serif;background:{t['b']}}}
.fond{{position:absolute;inset:0}}
.titre{{position:absolute;left:60px;transform:rotate(-6deg) skewX(-6deg);transform-origin:0 50%;font-family:Anton;white-space:nowrap}}
.titre div,.gros{{line-height:1.14;paint-order:stroke fill;-webkit-text-stroke-color:{t['encre']}}}
.boite{{position:absolute;background:{t['encre']};padding:20px 28px;font-weight:800;line-height:1.06}}
.haut{{position:absolute;left:60px;right:60px;top:54px;display:flex;justify-content:space-between;font-weight:800;font-size:36px}}
.haut span{{background:{t['encre']};padding:8px 20px}}
.suite{{position:absolute;right:60px;bottom:52px;display:flex;align-items:center;gap:18px;background:{t['encre']};color:{t['vif']};padding:14px 28px;font-weight:800;font-size:44px}}
.source{{position:absolute;left:60px;bottom:52px;width:960px;background:{t['encre']};padding:12px 20px;font-weight:600;font-size:28px;line-height:1.2}}
.carte{{position:absolute;border-radius:4.6%/3.3%;overflow:hidden;background:{t['encre']}}}
.carte img{{width:100%;height:100%;display:block}}
.pastille{{position:absolute;font-family:Anton;line-height:1.3;color:{t['encre']};background:{t['vif']};border:8px solid {t['encre']};padding:0 18px}}
.nom{{font-family:Anton;white-space:nowrap;display:inline-block}}
</style><div id="p"><div class="fond" style="background:repeating-conic-gradient(from 3deg at 60% 62%,{t['a']} 0deg 5deg,{t['b']} 5deg 11deg)"></div>
<div class="fond" style="background:radial-gradient(circle at 60% 62%,{t['c1']} 0%,{t['c2']} 24%,transparent 52%)"></div>
<div class="fond" style="height:520px;background:radial-gradient(circle,{t['point']} 32%,transparent 34%) 0 0/22px 22px;opacity:.5;clip-path:polygon(0 0,100% 0,100% 34%,0 100%)"></div>
{derriere}{bas}{''.join(morceaux)}
<div class="haut"><span style="color:{t['vif']}">{html.escape(config()['nom_page'])}</span><span>{n}/{self.total}</span></div>{fleche}</div>
<script>
// Un nom trop long rétrécit jusqu'à tenir dans sa place.
document.fonts.ready.then(()=>{{for(const e of document.querySelectorAll('[data-max]')){{let s=parseFloat(getComputedStyle(e).fontSize);while(e.scrollWidth>+e.dataset.max&&s>30)e.style.fontSize=--s+'px'}}document.body.dataset.pret=1}})
</script></html>""")

    def titre(self, lignes, haut=140):
        corps = "".join(f'<div data-max="850" style="width:max-content;font-size:{s}px;color:{self.t["vif"] if i % 2 == 0 else self.t["autre"]};-webkit-text-stroke-width:{round(s * .11) + 4}px">{html.escape(x)}</div>'
                        for i, (x, s) in enumerate(lignes))
        return f'<div class="titre" style="top:{haut}px">{corps}</div>'

    def boite(self, texte, gauche, haut, large, taille=52, angle=-3):
        return f'<div class="boite" style="left:{gauche}px;top:{haut}px;width:{large}px;font-size:{taille}px;transform:rotate({angle}deg)">{texte}</div>'

    def carte(self, carte, x, y, large, sens=1, flou=False):
        haut = round(large * 1.375)
        ombre = "".join(f"{sens * k}px {k}px 0 #d8d8d8," for k in range(1, 9)) + f"{sens * 12}px 12px 0 {self.t['encre']},{sens * 40}px 54px 0 rgba(0,0,0,.33)"
        filtre = "filter:blur(17px) saturate(1.3);transform:scale(1.15);" if flou else ""
        mystere = f'<div class="gros" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:Anton;font-size:{round(large * .75)}px;-webkit-text-stroke-width:26px">?</div>' if flou else ""
        return (f'<div class="carte" style="left:{x}px;top:{y}px;width:{large}px;height:{haut}px;box-shadow:{ombre};'
                f'transform:perspective(1500px) rotateY({-18 * sens}deg) rotateX(7deg) rotateZ({7 * sens}deg)">'
                f'<img src="{self.images[carte["id"]]}" style="{filtre}">{mystere}</div>')

    def rang(self, haut, carte, numero, gros, petit, a_droite=False):
        x_carte, x_texte = (690, 60) if a_droite else (80, 440)
        pastille = f'<div class="pastille" style="left:{x_carte - 24 if not a_droite else x_carte + 215}px;top:{haut - 14}px;font-size:58px;transform:rotate(-6deg)">#{numero}</div>' if numero else ""
        return self.carte(carte, x_carte, haut, 300, 1 if a_droite else -1) + pastille + f"""<div style="position:absolute;left:{x_texte}px;top:{haut + 8}px;width:590px">
<div class="nom gros" data-max="{580}" style="font-size:78px;-webkit-text-stroke-width:13px">{html.escape(carte['nom'].upper())}</div><br>
<div data-max="580" style="display:inline-block;white-space:nowrap;background:{self.t['encre']};padding:6px 16px;font-weight:600;font-size:33px">{html.escape(carte['extension'])}, {carte['numero']}/{carte['officiel']}</div>
<div class="nom gros" data-max="580" style="display:block;width:max-content;font-size:150px;color:{self.t['vif']};-webkit-text-stroke-width:20px;transform:rotate(-3deg) skewX(-6deg);transform-origin:0 50%">{gros}</div>
{f'<div style="display:inline-block;background:{self.t["encre"]};padding:6px 16px;font-weight:800;font-size:46px;white-space:nowrap">{petit}</div>' if petit else ''}</div>"""

    def fin(self, lignes, texte, carte):
        jour = maintenant().strftime("%d/%m/%Y")
        self.ajouter(self.carte(carte, 610, 640, 340), self.titre(lignes), self.boite(texte, 60, 830, 470, 54),
                     f'<div class="source">Prix Cardmarket via TCGdex, toutes langues confondues, moyenne des 7 derniers jours comparée aux 30 derniers. Relevé du {jour}. Pour info, pas un conseil d\'achat.</div>', suite="")


def evolution(carte):
    return f'{euros(carte["p30"])} <span style="color:#ffd91a">→ {euros(carte["p7"])}</span>'


def composer(post, images):
    c, f = post["cartes"], post["format"]
    s = Slides(STYLE_DU_FORMAT[f], {"hausses": 5, "baisses": 5, "extension": 5, "devine": 4, "duel": 3, "budget": 4}[f], images)
    if f in ("hausses", "baisses"):
        monte = f == "hausses"
        astre = "" if monte else lune()
        s.ajouter(s.carte(c[0], 490, 575, 430, flou=monte), s.titre([(pourcent(variation(c[0])), 290), ("CETTE SEMAINE" if monte else "ÇA PIQUE", 126)]),
                  s.boite("Tu l'as peut-être dans ton classeur." if monte else f"{html.escape(c[0]['nom'])} et 4 autres qui plongent.", 60, 730, 370, 54), derriere=astre)
        gros = lambda k: pourcent(variation(k))
        s.ajouter(s.rang(165, c[4], 5, gros(c[4]), evolution(c[4])), s.rang(670, c[3], 4, gros(c[3]), evolution(c[3]), True))
        s.ajouter(s.rang(165, c[2], 3, gros(c[2]), evolution(c[2])), s.rang(670, c[1], 2, gros(c[1]), evolution(c[1]), True), suite="Et le n°\u00a01\u00a0?")
        s.ajouter(s.carte(c[0], 555, 560, 400), s.titre([(c[0]["nom"].upper(), 180), (gros(c[0]), 215)]),
                  s.boite(f"{html.escape(c[0]['extension'])}, {c[0]['numero']}/{c[0]['officiel']}", 60, 700, 420, 44), s.boite(evolution(c[0]), 60, 870, 455, 56), derriere=astre)
        s.fin([("T'EN AS UNE", 180), ("DANS TON", 140), ("CLASSEUR\u00a0?", 180)] if monte else [("TU GARDES", 190), ("OU TU", 140), ("LÂCHES\u00a0?", 190)], "Dis-moi laquelle en commentaire.", c[1])
    elif f == "extension":
        nom = c[0]["extension"].upper()
        s.ajouter(s.carte(c[0], 490, 590, 420, flou=True), s.titre([("TOP 5", 270), (nom, 120)]), s.boite("Les plus chères de l'extension.", 60, 740, 360, 54))
        s.ajouter(s.rang(165, c[4], 5, euros(c[4]["p7"]), ""), s.rang(670, c[3], 4, euros(c[3]["p7"]), "", True))
        s.ajouter(s.rang(165, c[2], 3, euros(c[2]["p7"]), ""), s.rang(670, c[1], 2, euros(c[1]["p7"]), "", True), suite="Et la n°\u00a01\u00a0?")
        s.ajouter(s.carte(c[0], 530, 560, 420), s.titre([(euros(c[0]["p7"]), 270), (c[0]["nom"].upper(), 140)]), s.boite("La carte à chercher.", 60, 760, 380, 56))
        s.fin([("LAQUELLE", 200), ("TU VEUX", 140), ("TIRER\u00a0?", 200)], "Réponds en commentaire.", c[1])
    elif f == "devine":
        k = c[0]
        lettres = "".join(f'<div style="background:{s.t["encre"]};padding:14px 30px;font-family:Anton;font-size:84px;line-height:1.25;display:flex;gap:34px"><span style="color:{s.t["vif"]}">{a}</span><span>{p}\u00a0€</span></div>' for a, p in zip("ABCD", post["choix"]))
        s.ajouter(s.carte(k, 500, 560, 430), s.titre([("DEVINE", 260), ("LE PRIX", 170)]), s.boite("Sans tricher.", 60, 800, 330, 60))
        s.ajouter(s.carte(k, 560, 470, 410), s.titre([(k["nom"].upper(), 170)], 150), f'<div style="position:absolute;left:60px;top:425px;width:420px;display:flex;flex-direction:column;gap:18px">{lettres}</div>',
                  s.boite(f"{html.escape(k['extension'])}, {k['numero']}/{k['officiel']}", 60, 1050, 470, 36, 0), suite="La réponse")
        s.ajouter(s.carte(k, 520, 590, 420), s.titre([(euros(k["p7"]), 270)], 150), s.boite(f"Réponse {post['bonne']}", 60, 620, 380, 84), s.boite("T'avais bon\u00a0?", 60, 830, 340, 56, 2))
        s.fin([("T'AS VISÉ", 200), ("JUSTE\u00a0?", 200)], "Dis-moi ton score. Abonne-toi pour la prochaine.", k)
    elif f == "duel":
        a, b = c
        gagne = 0 if a["p7"] > b["p7"] else 1
        s.ajouter(s.carte(a, 70, 560, 400, -1), s.carte(b, 590, 560, 400), s.titre([("LAQUELLE VAUT", 170), ("LE PLUS\u00a0?", 200)]),
                  f'<div class="pastille" style="left:455px;top:760px;font-size:110px;transform:rotate(-8deg)">VS</div>', suite="Réponse")
        etiquette = lambda k, x, ok: f'<div class="boite" style="left:{x}px;top:1010px;width:440px;text-align:center;font-family:Anton;font-size:84px;line-height:1.2;color:{s.t["vif"] if ok else "#fff"}"><div data-max="384" style="white-space:nowrap">{euros(k["p7"])}</div><div data-max="384" style="white-space:nowrap;font-family:Barlow;font-size:38px;color:#fff">{html.escape(k["nom"])}</div></div>'
        s.ajouter(s.carte(a, 95, 420, 370, -1), s.carte(b, 600, 420, 370), s.titre([("C'EST LA " + ("GAUCHE" if gagne == 0 else "DROITE"), 180)], 150), etiquette(a, 60, gagne == 0), etiquette(b, 575, gagne == 1))
        s.fin([("T'AVAIS", 200), ("BON\u00a0?", 230)], "Et toi, tu prends laquelle\u00a0?", c[gagne])
    elif f == "budget":
        maxi = config()["cartes"]["prix_budget_maxi"]
        s.ajouter(s.carte(c[1], 420, 660, 330, -1), s.carte(c[0], 640, 580, 360), s.titre([("MOINS DE", 170), (f"{maxi}\u00a0€", 270)]), s.boite("Et elles claquent.", 60, 800, 300, 58))
        s.ajouter(s.rang(165, c[0], 0, euros(c[0]["p7"]), ""), s.rang(670, c[1], 0, euros(c[1]["p7"]), "", True))
        s.ajouter(s.rang(165, c[2], 0, euros(c[2]["p7"]), ""), s.rang(670, c[3], 0, euros(c[3]["p7"]), "", True))
        s.fin([("LAQUELLE", 200), ("DANS TON", 140), ("CLASSEUR\u00a0?", 180)], "Dis-le en commentaire.", c[2])
    return s.pages


def dessiner(post, dossier=None):
    """Télécharge les cartes, dessine les slides, vérifie qu'aucun texte ne dépasse."""
    dossier = dossier or POSTS / maintenant().date().isoformat()
    if dossier.exists():
        shutil.rmtree(dossier)
    dossier.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as atelier:
        atelier = Path(atelier)
        for police in (RACINE / "polices").glob("*.woff2"):
            shutil.copy(police, atelier)
        images = {}
        for carte in post["cartes"]:
            brut = telecharger(carte["image"])
            if not brut or len(brut) < 3000:
                raise Arret(f"Image introuvable pour {carte['nom']} ({carte['id']}).")
            images[carte["id"]] = f"{carte['id'].replace('.', '_')}.webp"
            (atelier / images[carte["id"]]).write_bytes(brut)
        fichiers = []
        with sync_playwright() as p:
            navigateur = p.chromium.launch(channel=os.environ.get("NAVIGATEUR") or None)
            page = navigateur.new_page(viewport={"width": 1080, "height": 1350})
            for n, contenu in enumerate(composer(post, images), 1):
                (atelier / "slide.html").write_text(contenu, encoding="utf-8")
                page.goto((atelier / "slide.html").as_uri())
                page.wait_for_selector("body[data-pret]")
                souci = page.evaluate("""()=>{for(const i of document.images)if(!i.complete||!i.naturalWidth)return 'image de carte illisible';
for(const e of document.querySelectorAll('[data-max]'))if(e.scrollWidth>+e.dataset.max+2)return 'texte trop long : '+e.textContent;return ''}""")
                if souci:
                    raise Arret(f"Slide {n} : {souci}")
                sortie = dossier / f"{n}.jpg"
                page.screenshot(path=str(sortie), type="jpeg", quality=92)
                fichiers.append(sortie.relative_to(RACINE).as_posix())
            navigateur.close()
    return fichiers
