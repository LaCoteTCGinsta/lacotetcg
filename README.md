# LA COTE TCG : le robot Instagram

Chaque soir à 18 h, il relève les prix, choisit un sujet, dessine le carrousel avec les vraies cartes françaises, écrit la légende, publie, puis met à jour la page « lien en bio ».

| Jour | Post |
|---|---|
| Lundi | Les 5 plus fortes hausses |
| Mardi | Devine le prix |
| Mercredi | Les 5 plus fortes baisses |
| Jeudi | Duel : laquelle vaut le plus ? |
| Vendredi | Top 5 d'une extension + pub SinyaTCG |
| Samedi | Le format qui fait le plus réagir (après environ 3 semaines) |
| Dimanche | 4 cartes à moins de 10 € + pub SinyaTCG |

## Installation (une seule fois)

1. **Instagram** : crée la page, puis passe-la en compte professionnel (Créateur ou Entreprise).
2. **GitHub** : crée un compte gratuit, puis un dépôt **public** nommé `lacotetcg`. Il doit être public, car Instagram vient y chercher les images. Mets-y tous les fichiers, y compris le dossier caché `.github`.
3. **Meta** : sur developers.facebook.com, crée une application, ajoute Instagram, puis « API setup with Instagram login ». Ajoute ton compte et clique sur « Generate token ». Autorisations : `instagram_business_basic` et `instagram_business_content_publish`.
4. **Clé Instagram** : dans GitHub, Settings > Secrets and variables > Actions > New repository secret. Nom : `INSTAGRAM_TOKEN`. Ne la mets jamais dans un fichier.
5. **Renouvellement** : la clé Instagram dure 60 jours. Pour que le robot la renouvelle seul, crée sur GitHub un « fine-grained token » limité à ce dépôt, avec le droit Secrets en écriture, et range-le dans un secret nommé `CLE_GITHUB`. Donne-lui un an et note la date : c'est la seule chose à refaire chaque année.
6. **Page en bio** : Settings > Pages > Deploy from a branch > `main`. Colle l'adresse obtenue dans ta bio.
7. **Essai** : onglet Actions > Publier le post du jour > Run workflow (choisis `apercu` pour voir tous les formats d'un coup). Le post arrive dans la branche `images`, rien ne part sur Instagram.
8. **Mise en route** : Settings > Secrets and variables > Actions > Variables > New variable. Nom : `PUBLIER`, valeur : `oui`.

Pour tout arrêter : passe `PUBLIER` à `non`.

## Réglages

Tout est dans `config.json` : nom de la page, heure, planning, prix minimum, hashtags, jours de pub. Pour l'affiliation eBay, colle ton numéro de campagne eBay Partner Network dans `campagne`, puis vérifie un lien avec leur outil de test.

## Quand le robot refuse de publier

Il préfère sauter un jour si les prix ont plus de 4 jours, s'il a trop peu de cartes, si une image manque, si un texte dépasse ou si Instagram refuse. GitHub t'envoie alors un e-mail. Une carte n'est pas reprise pendant 21 jours, et une hausse n'est retenue que si la tendance Cardmarket la confirme.

## Tests

`pip install -r requirements.txt pillow && playwright install chromium && python tests/simulation.py`
