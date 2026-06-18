# Dashboard Carburants

Une application Flask (lecture seule) pour visualiser et analyser des données de prix et de disponibilité des carburants.

Principales caractéristiques
- Tableau de bord interactif avec graphes et indicateurs.
- Recherche et détail des stations (carte + tableau paginé).
- Analyse des prix par carburant, région et période.
- Suivi des ruptures de stock par zone.
- Utilisation de requêtes SQL paramétrées côté Python pour des performances et une simplicité de lecture.

Prérequis
- Python 3.10+ (ou version compatible avec les dépendances listées)
- Virtualenv recommandé

Installation

1. Créez et activez un environnement virtuel :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Installez les dépendances :

```bash
python3 -m pip install -r requirements.txt
```

Configuration

Copiez le fichier d'exemple d'environnement et ajustez les variables selon votre déploiement :

```bash
cp .env.example .env
# puis éditez .env
```

Exemple de variables utiles dans `.env` :

```env
DATABASE_URL=postgresql+psycopg://user:password@host:5432/carburants
DB_SCHEMA=public
FLASK_SECRET_KEY=change-me
```

Note : si `DATABASE_URL` n'est pas défini, l'application bascule automatiquement sur le fichier SQLite local `carburants.db` (pratique pour le développement et les tests locaux).

Lancement

Mode développement (Flask) :

```bash
flask --app app run --debug
```

ou directement :

```bash
python3 app.py
```

Ensuite, ouvrez :

http://127.0.0.1:5000

Routes principales
- `/` : tableau de bord principal (indicateurs, graphiques par carburant et par région)
- `/prix` : visualisations et filtres des prix
- `/stations` : recherche et liste paginée des stations (avec carte)
- `/stations/<id>` : page de détail pour une station
- `/ruptures` : suivi des ruptures par carburant et par zone
- `/health` : endpoint de santé pour vérifier la connexion à la base

Structure du projet

Arborescence principale (fichiers/repères importants) :

- `app.py` : point d'entrée de l'application Flask
- `requirements.txt` : dépendances Python
- `carburants.db` : base SQLite locale (fichier de secours pour dev)
- `carburants_dashboard/` : package de l'application
  - `charts.py` : création des graphiques
  - `config.py` : gestion de la configuration
  - `filters.py` : utilitaires de filtrage
  - `db/` : connexion et requêtes SQL
- `static/` : JS et CSS
- `templates/` : templates Jinja2
- `tests/` : tests unitaires (pytest)

Tests

Exécuter la suite de tests :

```bash
pytest -q
```

Conseils de développement
- Utilisez l'environnement virtuel pour isoler les dépendances.
- Respectez les variables d'environnement pour la configuration (ne pas committer les secrets).

Contribuer
- Les contributions sont bienvenues : ouvrez une issue pour discuter d'un changement important, puis proposez une pull request.

Licence
- Ajoutez ici la licence du projet (ex : MIT) si applicable.

Contact
- Pour toute question : contactez l'auteur du projet ou ouvrez une issue.

Merci d'utiliser le Dashboard Carburants !

