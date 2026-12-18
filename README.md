# Pipeline ELT – Taux de change BCE

![CI](https://github.com/tsekouaskia-sys/pipeline-taux-change-bce/actions/workflows/ci.yml/badge.svg)

Pipeline de données de bout en bout qui récupère chaque jour les **taux de change de référence de la Banque centrale européenne (BCE)**, contrôle leur qualité, les charge dans **PostgreSQL** puis les transforme avec **dbt** en tables prêtes pour un tableau de bord **Power BI**. Tout tourne dans **Docker** et est testé automatiquement par **GitHub Actions**.

## Architecture

```
 API BCE (CSV)                      PostgreSQL
 ─────────────┐                ┌──────────────────────────────────────────────┐
              │   Python       │  raw            staging          marts        │
              ├──────────────► │  taux_change ─► stg_taux_change ─► fct_taux_ │
              │  extract       │  rejets_ingestion   (dbt view)     change_    │
              │  validate      │  journal_executions                journalier│
              │  load (upsert) │                                    agg_taux_  │
              │                │                                    change_    │
              │                │                                    mensuel ───┼──► Power BI
 ─────────────┘                └──────────────────────────────────────────────┘
                 Docker Compose : postgres → ingestion → dbt build (modèles + tests)
```

| Étape | Outil | Ce qu'elle fait |
| --- | --- | --- |
| Extract | Python, requests | Appel de l'API publique de la BCE (sans clé), 3 tentatives en cas d'erreur réseau, chargement **incrémental** à partir de la dernière date connue |
| Validate | Python, pandas | Colonnes obligatoires, dates et montants valides, taux strictement positifs, devises attendues, doublons. Les lignes invalides sont **isolées avec leur motif** dans `raw.rejets_ingestion` |
| Load | PostgreSQL, psycopg2 | `INSERT … ON CONFLICT DO UPDATE` : relancer le pipeline ne crée jamais de doublon (**idempotence**). Chaque exécution est tracée dans `raw.journal_executions` |
| Transform | dbt | `staging` (nettoyage, typage) puis `marts` (variation quotidienne en %, agrégats mensuels et volatilité) |
| Test | pytest, dbt tests | 15 tests unitaires Python, 17 tests de données dbt (unicité, non-nullité, valeurs acceptées, taux positifs, pas de cotation le week-end, détection de variations anormales) et un contrôle de fraîcheur de la source |
| CI | GitHub Actions | Tests Python + `dbt build` sur une base PostgreSQL éphémère à chaque push |

## Lancer le projet

Prérequis : Docker Desktop et Git.

```bash
git clone https://github.com/tsekouaskia-sys/pipeline-taux-change-bce.git
cd pipeline-taux-change-bce
cp .env.example .env          # sous Windows PowerShell : copy .env.example .env
docker compose up --build
```

Le pipeline s'exécute dans l'ordre : PostgreSQL démarre, l'ingestion charge les taux, puis dbt construit les tables et lance les tests. La ligne `Done. PASS=... ERROR=0` indique que tout est bon.

Consulter les résultats :

```bash
docker compose exec postgres psql -U data -d finance -c "select * from marts.agg_taux_change_mensuel order by devise, mois desc limit 10;"
```

Relancer une mise à jour (incrémentale) :

```bash
docker compose run --rm ingestion
docker compose run --rm dbt
```

Lancer les tests unitaires :

```bash
docker compose run --rm ingestion python -m pytest -v
```

## Structure

```
ingestion/            Script Python : extract.py, validate.py, load.py, ingest.py
  tests/              Tests unitaires (pytest) et fichier d'exemple pour les tests
dbt_project/
  models/staging/     Sources et nettoyage
  models/marts/       Tables finales (journalier, mensuel)
  tests/              Tests de données personnalisés (week-end, variations anormales, rejets)
.github/workflows/    Intégration continue
docker-compose.yml    Orchestration locale
```

## Choix techniques

- **ELT plutôt qu'ETL** : les données brutes sont conservées dans `raw`, les transformations sont versionnées et testées dans dbt.
- **Qualité en deux temps** : un premier filtre bloquant en Python avant chargement, puis des tests dbt sur les tables produites.
- **Rejets traçables** : aucune ligne n'est supprimée silencieusement ; chaque rejet a un motif consultable.
- **Fenêtre de rechargement de 7 jours** : le chargement incrémental relit la dernière semaine pour intégrer d'éventuelles corrections de la source.

## Évolutions possibles

- Planifier l'exécution quotidienne avec Apache Airflow ou un cron.
- Déployer sur le cloud (Azure Database for PostgreSQL, Azure Data Factory).
- Ajouter un tableau de bord Power BI connecté au schéma `marts`.

Source des données : [ECB Data Portal](https://data.ecb.europa.eu/) – taux de change de référence de l'euro.
