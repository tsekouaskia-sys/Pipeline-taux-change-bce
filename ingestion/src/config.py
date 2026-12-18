"""Paramètres du pipeline, lus depuis les variables d'environnement (.env)."""
import os

# Devises suivies, cotées contre l'euro par la Banque centrale européenne (BCE)
DEVISES = os.getenv("DEVISES", "USD,GBP,CHF,JPY,CNY").split(",")

# Date de début du premier chargement (les suivants sont incrémentaux)
DATE_DEBUT = os.getenv("DATE_DEBUT", "2024-01-01")

# API publique de la BCE (sans clé) : taux de référence quotidiens
URL_API_BCE = "https://data-api.ecb.europa.eu/service/data/EXR"

# Connexion PostgreSQL
PG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "dbname": os.getenv("POSTGRES_DB", "finance"),
    "user": os.getenv("POSTGRES_USER", "data"),
    "password": os.getenv("POSTGRES_PASSWORD", "data"),
}
