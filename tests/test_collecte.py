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
