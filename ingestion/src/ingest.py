"""Point d'entrée du pipeline d'ingestion : EXTRACT -> VALIDATE -> LOAD.

Usage :
    python -m src.ingest                       # appelle l'API BCE (incrémental)
    python -m src.ingest --fichier mon.csv     # mode hors-ligne, depuis un fichier CSV
"""
import argparse
import logging
from datetime import timedelta

from src import config, extract, load, validate

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("ingestion")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fichier", help="CSV local au format BCE (mode hors-ligne)")
    args = parser.parse_args()

    conn = load.connexion(config.PG)
    load.initialiser(conn)
    execution_id = load.ouvrir_execution(conn)
    try:
        if args.fichier:
            brut = extract.lire_fichier(args.fichier)
        else:
            # Incrémental : on repart de la dernière date connue (moins 7 jours, pour
            # récupérer d'éventuelles corrections publiées par la BCE)
            derniere = load.derniere_date(conn)
            debut = (derniere - timedelta(days=7)).isoformat() if derniere else config.DATE_DEBUT
            brut = extract.extraire(config.DEVISES, debut)

        if brut.empty:
            load.fermer_execution(conn, execution_id, "succès", message="aucune donnée nouvelle")
            return

        valides, rejets = validate.valider(brut, config.DEVISES)
        load.charger(conn, valides, rejets, execution_id)
        load.fermer_execution(conn, execution_id, "succès", len(brut), len(valides), len(rejets))
        log.info("Reçues : %s | chargées : %s | rejetées : %s", len(brut), len(valides), len(rejets))
    except Exception as erreur:
        conn.rollback()
        load.fermer_execution(conn, execution_id, "échec", message=str(erreur)[:500])
        log.exception("Échec de l'ingestion")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
