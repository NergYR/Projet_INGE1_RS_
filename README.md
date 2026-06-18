# Dashboard carburants

Application Flask en lecture seule pour analyser une base carburants PostgreSQL avec des requetes SQL parametrees cote Python.

## Installation

```bash
python3 -m pip install -r requirements.txt
```

## Configuration PostgreSQL

Copier `.env.example` vers `.env`, puis renseigner la connexion :

```env
DATABASE_URL=postgresql+psycopg://user:password@host:5432/carburants
DB_SCHEMA=public
FLASK_SECRET_KEY=change-me
```

Si `DATABASE_URL` n'est pas defini, l'application utilise le fichier local `carburants.db` pour faciliter les tests.

## Lancement

```bash
flask --app app run --debug
```

ou :

```bash
python3 app.py
```

Ouvrir ensuite `http://127.0.0.1:5000`.

## Pages

- `/` : indicateurs globaux, prix par carburant, stations par region.
- `/prix` : analyse des prix par carburant, region et periode.
- `/stations` : recherche de stations, carte et tableau pagine.
- `/stations/<id>` : detail d'une station.
- `/ruptures` : suivi des ruptures par carburant et zone.
- `/health` : verification rapide de la connexion SQL.

## Tests

```bash
pytest
```
