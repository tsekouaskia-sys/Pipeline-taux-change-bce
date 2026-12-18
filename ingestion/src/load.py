"""Étape LOAD : chargement idempotent dans PostgreSQL (schéma raw)."""
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DDL = """
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.taux_change (
    devise       TEXT        NOT NULL,
    date_taux    DATE        NOT NULL,
    taux         NUMERIC     NOT NULL,
    ingere_le    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (devise, date_taux)
);

CREATE TABLE IF NOT EXISTS raw.rejets_ingestion (
    id           SERIAL PRIMARY KEY,
    execution_id INTEGER,
    devise       TEXT,
    date_taux    TEXT,
    taux_brut    TEXT,
    motif_rejet  TEXT,
    rejete_le    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.journal_executions (
    execution_id    SERIAL PRIMARY KEY,
    debut           TIMESTAMPTZ NOT NULL DEFAULT now(),
    fin             TIMESTAMPTZ,
    statut          TEXT,
    lignes_recues   INTEGER,
    lignes_chargees INTEGER,
    lignes_rejetees INTEGER,
    message         TEXT
);
"""


def connexion(pg: dict):
    return psycopg2.connect(**pg)


def initialiser(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(DDL)
    conn.commit()


def derniere_date(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT max(date_taux) FROM raw.taux_change")
        return cur.fetchone()[0]


def ouvrir_execution(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO raw.journal_executions (statut) VALUES ('en cours') RETURNING execution_id")
        execution_id = cur.fetchone()[0]
    conn.commit()
    return execution_id


def fermer_execution(conn, execution_id, statut, recues=0, chargees=0, rejetees=0, message=None):
    with conn.cursor() as cur:
        cur.execute(
            """UPDATE raw.journal_executions
               SET fin = now(), statut = %s, lignes_recues = %s, lignes_chargees = %s,
                   lignes_rejetees = %s, message = %s
               WHERE execution_id = %s""",
            (statut, recues, chargees, rejetees, message, execution_id),
        )
    conn.commit()


def charger(conn, valides: pd.DataFrame, rejets: pd.DataFrame, execution_id: int) -> None:
    """UPSERT : relancer le pipeline ne crée jamais de doublon (idempotence)."""
    with conn.cursor() as cur:
        if not valides.empty:
            execute_values(
                cur,
                """INSERT INTO raw.taux_change (devise, date_taux, taux) VALUES %s
                   ON CONFLICT (devise, date_taux)
                   DO UPDATE SET taux = EXCLUDED.taux, ingere_le = now()""",
                [(r.devise, r.date_taux, float(r.taux)) for r in valides.itertuples()],
            )
        if not rejets.empty:
            execute_values(
                cur,
                """INSERT INTO raw.rejets_ingestion
                   (execution_id, devise, date_taux, taux_brut, motif_rejet) VALUES %s""",
                [
                    (execution_id, r.devise, str(r.date_taux), r.taux_brut, r.motif_rejet)
                    for r in rejets.itertuples()
                ],
            )
    conn.commit()
