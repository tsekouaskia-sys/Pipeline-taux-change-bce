"""Contrôles qualité AVANT chargement : les lignes invalides sont mises de côté, pas perdues."""
import pandas as pd

COLONNES_REQUISES = ["CURRENCY", "TIME_PERIOD", "OBS_VALUE"]


def valider(df: pd.DataFrame, devises_attendues: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retourne (lignes valides, lignes rejetées avec le motif du rejet)."""
    manquantes = [c for c in COLONNES_REQUISES if c not in df.columns]
    if manquantes:
        # Le format de l'API a changé : on arrête tout plutôt que de charger des données fausses
        raise ValueError(f"Colonnes manquantes dans la source : {manquantes}")

    data = df[COLONNES_REQUISES].rename(
        columns={"CURRENCY": "devise", "TIME_PERIOD": "date_taux", "OBS_VALUE": "taux_brut"}
    ).copy()
    data["devise"] = data["devise"].str.strip().str.upper()
    data["date_taux"] = pd.to_datetime(data["date_taux"], format="%Y-%m-%d", errors="coerce").dt.date
    data["taux"] = pd.to_numeric(data["taux_brut"], errors="coerce")

    # Règles qualité, dans l'ordre : la première règle violée donne le motif
    data["motif_rejet"] = None
    regles = [
        (data["devise"].isna() | ~data["devise"].isin(devises_attendues), "devise inattendue"),
        (data["date_taux"].isna(), "date invalide"),
        (data["taux"].isna(), "taux manquant ou non numérique"),
        (data["taux"] <= 0, "taux négatif ou nul"),
        (data.duplicated(subset=["devise", "date_taux"], keep="first"), "doublon devise/date"),
    ]
    for masque, motif in regles:
        data.loc[masque & data["motif_rejet"].isna(), "motif_rejet"] = motif

    rejets = data[data["motif_rejet"].notna()].copy()
    valides = data[data["motif_rejet"].isna()][["devise", "date_taux", "taux"]].copy()
    return valides.reset_index(drop=True), rejets.reset_index(drop=True)
