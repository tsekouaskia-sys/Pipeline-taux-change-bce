"""Tests de l'extraction : l'API est simulée, aucun appel réseau réel."""
import pandas as pd
import requests

from src import extract


class FausseReponse:
    def __init__(self, status_code, text=""):
        self.status_code, self.text = status_code, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def test_csv_api_est_lu(monkeypatch):
    csv = "CURRENCY,TIME_PERIOD,OBS_VALUE\nUSD,2025-01-02,1.0350\n"
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: FausseReponse(200, csv))
    df = extract.extraire(["USD"], "2025-01-01")
    assert list(df["CURRENCY"]) == ["USD"]


def test_404_signifie_aucune_donnee(monkeypatch):
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: FausseReponse(404))
    assert extract.extraire(["USD"], "2030-01-01").empty


def test_reessaie_puis_reussit(monkeypatch):
    appels = []

    def get(*a, **k):
        appels.append(1)
        if len(appels) < 3:
            raise requests.ConnectionError("réseau indisponible")
        return FausseReponse(200, "CURRENCY,TIME_PERIOD,OBS_VALUE\nGBP,2025-01-02,0.83\n")

    monkeypatch.setattr(extract.requests, "get", get)
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)
    assert isinstance(extract.extraire(["GBP"], "2025-01-01"), pd.DataFrame)
    assert len(appels) == 3
