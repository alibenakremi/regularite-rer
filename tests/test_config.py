from src import config


def test_racine_contient_pyproject():
    assert (config.RACINE / "pyproject.toml").exists()


def test_donnees_brutes_sous_data():
    assert config.RAW_DIR.parent == config.DATA_DIR


def test_lignes_etudiees():
    assert config.LIGNES == ("A", "E")
