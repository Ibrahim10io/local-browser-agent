# Local Browser Agent

Agent d'audit visuel léger pour analyser un site public et produire des captures d'écran et un rapport JSON.

## Fonctionnalités (MVP)
- Ouvre une URL publique avec Chromium via Playwright.
- Capture une image de la page en taille bureau et mobile.
- Extrait le titre, la description, le statut HTTP, les liens internes et quelques indicateurs techniques.
- Enregistre les résultats dans un dossier `reports/`.

## Lancer dans GitHub Codespaces

```bash
python -m pip install -r requirements.txt
python -m playwright install --with-deps chromium
python agent.py https://example.com
```

Les résultats sont enregistrés dans `reports/<nom-du-site>-<horodatage>/`.

## Limites et sécurité
- Utiliser uniquement sur des sites publics que vous êtes autorisés à consulter.
- L'outil ne contourne ni connexion, ni paywall, ni protection anti-bot.
- Ne pas utiliser pour collecter massivement des données personnelles.
- Les captures et rapports peuvent contenir des informations visibles sur le site : les traiter avec prudence.
- Cette première version n'envoie aucun message et ne publie rien.

## Évolutions prévues
1. Comparaison de plusieurs sites.
2. Détection plus fine des problèmes mobiles et d'accessibilité.
3. Génération d'un rapport HTML partageable.
