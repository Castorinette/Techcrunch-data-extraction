# TechCrunch data extraction

Ce projet récupère des articles récents de TechCrunch avec leurs attributs(titre, auteur, catégories, tags, date de publication, lien) et les stocke dans PostgreSQL pour les analyser en SQL.

## Fonctionnement

1. Le script interroge l'API WordPress de TechCrunch (20 articles sur les 30 derniers jours).
2. Contrôle et enregistrements des données.
3. Table de traces des extractions précédentes.

| Table | Contenu |
|---|---|
| `articles` | Titre, auteur, catégories, tags, date, lien |
| `dim_date` | Année, mois, jour de publication |
| `pipelines_runs` | Articles récupérés et insérés à chaque exécution |

![Schéma de la base](assets/TestCrunch.svg)

## Démarrage

Prérequis : Python 3.11+ et PostgreSQL, avec une base `techcrunch`.

```bash
createdb -U postgres techcrunch
pip install -r requirements.txt
export DATABASE_URL="postgresql://postgres:MOT_DE_PASSE@localhost:5432/techcrunch"
python src/scrape.py
```

## Analyser des données

1. Avec PostgreSQL
```bash
psql -U postgres -d techcrunch -f sql/demo.sql
```

2. Avec DBeaver
Le fichier peut aussi être exécuté dans DBeaver. Des exports CSV sont disponibles dans `data/`.


## Limites et pistes d'amélioration

- Collecter catégorie par catégorie.
- Mettre à jour les articles modifiés avec une nouvelle colonne `modified_at`.
- Planifier la collecte quotidienne et ajouter des tests.
- Gestion des erreurs lors des appels avec retries (backoff).
- Mise en place d'une API.