"""Étape EXTRACT : récupération des taux de change depuis l'API de la BCE."""
import io
import logging
import time

import pandas as pd
import requests

from src.config import URL_API_BCE

log = logging.getLogger(__name__)


def construire_url(devises: list[str]) -> str:
    """Ex. : .../EXR/D.USD+GBP.EUR.SP00.A = taux quotidiens (D), contre EUR, taux spot moyen (A)."""
    return f"{URL_API_BCE}/D.{'+'.join(devises)}.EUR.SP00.A"


def extraire(devises: list[str], date_debut: str, tentatives: int = 3) -> pd.DataFrame:
    """Appelle l'API (format CSV) avec plusieurs tentatives en cas d'erreur réseau."""
    url = construire_url(devises)
    params = {"format": "csvdata", "startPeriod": date_debut}
    for essai in range(1, tentatives + 1):
        try:
            log.info("Appel API BCE (essai %s) : %s %s", essai, url, params)
            reponse = requests.get(url, params=params, timeout=30)
            if reponse.status_code == 404:
                # La BCE renvoie 404 quand il n'y a aucune donnée nouvelle sur la période
                log.info("Aucune donnée nouvelle depuis %s", date_debut)
                return pd.DataFrame()
            reponse.raise_for_status()
            return lire_csv(reponse.text)
        except requests.RequestException as erreur:
            log.warning("Échec de l'appel : %s", erreur)
            if essai == tentatives:
                raise
            time.sleep(2 * essai)  # attente croissante avant de réessayer
    return pd.DataFrame()


def lire_csv(texte: str) -> pd.DataFrame:
    """Transforme la réponse CSV en DataFrame (tout en texte : le typage se fait à la validation)."""
    return pd.read_csv(io.StringIO(texte), dtype=str)


def lire_fichier(chemin: str) -> pd.DataFrame:
    """Mode hors-ligne : charge un fichier CSV au même format que l'API."""
    with open(chemin, encoding="utf-8") as f:
        return lire_csv(f.read())
