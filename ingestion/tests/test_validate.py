"""Tests unitaires des contrôles qualité (aucune base de données nécessaire)."""
from pathlib import Path

import pandas as pd
import pytest

from src.extract import construire_url, lire_fichier
from src.validate import valider

DEVISES = ["USD", "GBP", "CHF"]
EXEMPLE = Path(__file__).parent / "data" / "exemple_bce.csv"


def ligne(devise="USD", date="2025-01-02", taux="1.03"):
    return {"CURRENCY": devise, "TIME_PERIOD": date, "OBS_VALUE": taux}


def test_url_api():
    assert construire_url(["USD", "GBP"]).endswith("/EXR/D.USD+GBP.EUR.SP00.A")


def test_ligne_valide_est_gardee():
    valides, rejets = valider(pd.DataFrame([ligne()]), DEVISES)
    assert len(valides) == 1 and rejets.empty
    assert valides.loc[0, "taux"] == pytest.approx(1.03)


@pytest.mark.parametrize(
    "entree, motif",
    [
        (ligne(taux=None), "taux manquant ou non numérique"),
        (ligne(taux="abc"), "taux manquant ou non numérique"),
        (ligne(taux="-1.2"), "taux négatif ou nul"),
        (ligne(taux="0"), "taux négatif ou nul"),
        (ligne(date="02/01/2025"), "date invalide"),
        (ligne(devise="XXX"), "devise inattendue"),
    ],
)
def test_lignes_invalides_sont_rejetees(entree, motif):
    valides, rejets = valider(pd.DataFrame([entree]), DEVISES)
    assert valides.empty
    assert rejets.loc[0, "motif_rejet"] == motif


def test_doublon_rejete_premiere_occurrence_gardee():
    valides, rejets = valider(pd.DataFrame([ligne(), ligne()]), DEVISES)
    assert len(valides) == 1
    assert list(rejets["motif_rejet"]) == ["doublon devise/date"]


def test_devise_normalisee_en_majuscules():
    valides, _ = valider(pd.DataFrame([ligne(devise=" usd ")]), DEVISES)
    assert valides.loc[0, "devise"] == "USD"


def test_colonne_manquante_bloque_le_pipeline():
    with pytest.raises(ValueError, match="Colonnes manquantes"):
        valider(pd.DataFrame([{"CURRENCY": "USD"}]), DEVISES)


def test_fichier_exemple_complet():
    valides, rejets = valider(lire_fichier(EXEMPLE), DEVISES)
    assert len(rejets) == 5
    assert not valides.duplicated(subset=["devise", "date_taux"]).any()
    assert (valides["taux"] > 0).all()
