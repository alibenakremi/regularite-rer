from src import main, stockage


def test_executer_enchaine_les_etapes(tmp_path, monkeypatch):
    appels = []
    monkeypatch.setattr(
        main.regularite_mensuelle, "collecter", lambda force=False: appels.append(force)
    )
    monkeypatch.setattr(stockage, "connecter", lambda: _Connexion(appels))
    for nom in ("creer_schema", "charger_regularite_mensuelle", "construire_regularite_propre"):
        monkeypatch.setattr(stockage, nom, lambda con, n=nom: appels.append(n))
    main.executer(force=True)
    assert appels == [
        True,
        "creer_schema",
        "charger_regularite_mensuelle",
        "construire_regularite_propre",
        "fermeture",
    ]


class _Connexion:
    def __init__(self, appels):
        self.appels = appels

    def close(self):
        self.appels.append("fermeture")
