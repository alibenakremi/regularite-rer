from src import main, stockage


def test_executer_enchaine_les_etapes(tmp_path, monkeypatch):
    appels = []
    monkeypatch.setattr(
        main.regularite_mensuelle, "collecter", lambda force=False: appels.append(force)
    )
    monkeypatch.setattr(stockage, "connecter", lambda: _Connexion(appels))
    for source in (main.meteo, main.calendrier, main.frequentation):
        monkeypatch.setattr(
            source, "collecter", lambda force=False, n=source.__name__: appels.append(n)
        )
    for nom in (
        "creer_schema",
        "charger_regularite_mensuelle",
        "construire_regularite_propre",
        "charger_meteo",
        "charger_calendrier",
        "charger_frequentation",
    ):
        monkeypatch.setattr(stockage, nom, lambda con, n=nom: appels.append(n))
    monkeypatch.setattr(main.descriptif, "charger_mensuel", lambda con: None)
    monkeypatch.setattr(main.figures, "generer", lambda df: appels.append("figures"))
    main.executer(force=True)
    assert appels == [
        True,
        "src.collecte.meteo",
        "src.collecte.calendrier",
        "src.collecte.frequentation",
        "creer_schema",
        "charger_regularite_mensuelle",
        "construire_regularite_propre",
        "charger_meteo",
        "charger_calendrier",
        "charger_frequentation",
        "figures",
        "fermeture",
    ]


class _Connexion:
    def __init__(self, appels):
        self.appels = appels

    def close(self):
        self.appels.append("fermeture")
