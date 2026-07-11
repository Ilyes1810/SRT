# 🛡️ Dashboard de Triage Automatisé des Alertes SOC

Prototype de démonstration : un outil qui centralise des alertes de sécurité (EDR, pare-feu, sauvegarde), les fait analyser par une IA (Gemini) pour les classer par criticité, les expliquer en langage clair et proposer une action, puis les affiche dans un mini tableau de bord web local.

> **Statut : prototype de démonstration.** Fonctionne uniquement sur des données fictives. Voir [Limites](#limites--avant-un-usage-réel) avant tout usage avec de vraies données.

---

## Fonctionnalités

- Centralisation d'alertes multi-sources (EDR, firewall, sauvegarde) depuis un fichier CSV
- Classification automatique par IA en 3 niveaux : `Critique` / `À surveiller` / `Sans suite`
- Explication vulgarisée + action recommandée générées pour chaque alerte
- Tableau de bord web local (recherche, filtres par criticité, filtres par date)
- Export du rapport en Excel, Markdown et HTML
- Mise en cache des alertes déjà analysées (pas de ré-analyse inutile à chaque lancement)

## Prérequis

- Python 3.9+
- Une connexion internet (appel à l'API Gemini)
- Une clé API Google Gemini ([Google AI Studio](https://aistudio.google.com/))

## Installation

```bash
pip install google-genai openpyxl
```

## Configuration

⚠️ **La clé API doit être définie via une variable d'environnement, jamais écrite en clair dans le code.**

```bash
# Linux / macOS
export GEMINI_API_KEY="votre_clé_ici"

# Windows (PowerShell)
setx GEMINI_API_KEY "votre_clé_ici"
```

Le script doit lire la clé avec :

```python
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
```

> Si vous récupérez une version antérieure de `SOC.py` où la clé est écrite en dur dans le code, considérez cette clé comme compromise : régénérez-la dans Google AI Studio et corrigez le script avant toute utilisation ou tout partage du code (dépôt Git, envoi par email, upload sur un outil tiers, etc.).

## Utilisation

```bash
python SOC.py
```

Le serveur démarre sur `http://localhost:8000` et ouvre automatiquement le tableau de bord dans le navigateur. Cliquer sur **Lancer l'analyse** déclenche le traitement des nouvelles alertes par l'IA.

Pour un guide pas-à-pas destiné à un utilisateur non-technique, voir `manuel_utilisation_dashboard_soc.pdf`.

## Structure du projet

```
.
├── SOC.py                       # Script principal (serveur + logique d'analyse)
├── alertes_fictives.csv         # Jeu de données d'entrée (alertes fictives)
├── alertes_analysees.csv        # Historique/cache des alertes déjà analysées (généré)
├── rapport_triage_soc.md        # Rapport texte généré
├── rapport_triage_soc.html      # Rapport HTML généré
└── rapport_triage_soc.xlsx      # Dernier export Excel généré
```

## Format du CSV d'entrée

`alertes_fictives.csv` attend les colonnes suivantes :

| Colonne | Description |
|---|---|
| `timestamp` | Date/heure de l'alerte |
| `source` | Origine (EDR, Firewall, Backup…) |
| `type_alerte` | Type d'événement détecté |
| `description_brute` | Log technique brut |
| `equipement` | Nom générique de l'équipement concerné |

## Limites & avant un usage réel

Ce prototype n'est pas prêt pour un usage en production sur de vraies données clients. À traiter avant toute mise en réel :

- **Anonymisation / minimisation** des données envoyées à l'IA (pas d'IP publique réelle, pas de nom de personne réel, pas d'identifiant réel)
- **Conformité RGPD** : base légale du traitement, information des personnes concernées, durée de conservation des logs
- **Contrat de sous-traitance** avec le fournisseur du LLM (DPA) si des données à caractère personnel venaient à transiter
- **Hébergement sécurisé** des fichiers générés (rapports, historique)
- **Gestion des secrets** : clé API en variable d'environnement ou coffre-fort de secrets, jamais en clair dans le code
- **Supervision humaine** : les classifications de l'IA doivent rester vérifiées par un analyste, en particulier pour les alertes `Critique` avant toute action irréversible

## Licence

Projet de démonstration à usage pédagogique.
