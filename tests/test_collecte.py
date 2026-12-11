from src.collecte import regularite_mensuelle, utils


class FausseReponse:
    def __init__(self, contenu: bytes):
        self.contenu = contenu

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, chunk_size):
        yield self.contenu


def test_telecharger_ecrit_le_fichier(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: FausseReponse(b"a;b\n1;2\n"))
    cible = tmp_path / "sous" / "f.csv"
    utils.telecharger("http://exemple", cible)
    assert cible.read_bytes() == b"a;b\n1;2\n"
    assert not (tmp_path / "sous" / "f.csv.part").exists()


def test_telecharger_est_idempotent(tmp_path, monkeypatch):
    appels = []

    def faux_get(*args, **kwargs):
        appels.append(1)
        return FausseReponse(b"x")

    monkeypatch.setattr(utils.requests, "get", faux_get)
    cible = tmp_path / "f.csv"
    utils.telecharger("http://exemple", cible)
    utils.telecharger("http://exemple", cible)
    assert len(appels) == 1
    utils.telecharger("http://exemple", cible, force=True)
    assert len(appels) == 2


def test_echec_ne_laisse_pas_de_fichier_partiel(tmp_path, monkeypatch):
    class Echec(FausseReponse):
        def iter_content(self, chunk_size):
            yield b"debut"
            raise OSError("coupure")

    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: Echec(b""))
    cible = tmp_path / "f.csv"
    try:
        utils.telecharger("http://exemple", cible)
    except OSError:
        pass
    assert not cible.exists()
    assert not (tmp_path / "f.csv.part").exists()


def test_collecter_cible_data_raw(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: FausseReponse(b"ok"))
    sortie = regularite_mensuelle.collecter(destination=tmp_path / "m.csv")
    assert sortie.read_bytes() == b"ok"
    assert regularite_mensuelle.FICHIER.parent.name == "raw"


def test_fichier_perime_est_retelecharge(tmp_path, monkeypatch):
    import os
    import time

    appels = []

    def faux_get(*args, **kwargs):
        appels.append(1)
        return FausseReponse(b"neuf")

    monkeypatch.setattr(utils.requests, "get", faux_get)
    cible = tmp_path / "f.csv"
    cible.write_bytes(b"vieux")
    utils.telecharger("http://exemple", cible, age_max_s=3600)
    assert appels == [] and cible.read_bytes() == b"vieux"  # récent : conservé
    os.utime(cible, (time.time() - 7200, time.time() - 7200))
    utils.telecharger("http://exemple", cible, age_max_s=3600)
    assert appels == [1] and cible.read_bytes() == b"neuf"  # périmé : remplacé


def test_meteo_telecharge_les_deux_fichiers(tmp_path, monkeypatch):
    from src.collecte import meteo

    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: FausseReponse(b"gz"))
    chemins = meteo.collecter(dossier=tmp_path)
    assert [c.name for c in chemins] == list(meteo.FICHIERS)
    assert all(c.read_bytes() == b"gz" for c in chemins)


def test_calendrier_vacances_et_un_ferie_par_annee(tmp_path, monkeypatch):
    from src.collecte import calendrier

    monkeypatch.setattr(utils.requests, "get", lambda *a, **k: FausseReponse(b"x"))
    chemins = calendrier.collecter(dossier=tmp_path, derniere_annee=2015)
    assert chemins[0].name == "vacances_scolaires_paris.csv"
    assert [c.name for c in chemins[1:]] == ["2013.json", "2014.json", "2015.json"]


def test_frequentation_un_zip_par_annee_et_le_referentiel(tmp_path, monkeypatch):
    from src.collecte import frequentation

    class Liste(FausseReponse):
        def json(self):
            return {
                "results": [
                    {"annee": "2016", "reseau_ferre": {"url": "http://x/2016"}},
                    {"annee": "2015", "reseau_ferre": {"url": "http://x/2015"}},
                    {"annee": "2014", "reseau_ferre": None},
                ]
            }

    def faux_get(url, *args, **kwargs):
        return Liste(b"") if "records" in url else FausseReponse(b"z")

    monkeypatch.setattr(utils.requests, "get", faux_get)
    chemins = frequentation.collecter(dossier=tmp_path)
    assert [c.name for c in chemins] == [
        "arrets_lignes.csv",
        "data-rf-2015.zip",
        "data-rf-2016.zip",
    ]
