"""Lecture et nettoyage des validations sur le réseau ferré d'Île-de-France (2015-2024).

Les fichiers annuels n'ont pas tous le même format : séparateur tabulation ou point-virgule,
UTF-8 ou UTF-16, trois formats de date, nombres précédés d'espaces. Ce module les ramène à une
table (jour, nom_arret, nb_vald) où nb_vald additionne tous les titres de transport.
"""

from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.nettoyage.regularite import Etape

NOM_FICHIER = re.compile(r"(?P<annee>20\d\d)[_ ]?(?:S|T)\d.*NB_FER\s*\.(?:txt|csv)$", re.IGNORECASE)
FORMATS_DATE = (
    (re.compile(r"^\d{4}-\d{2}-\d{2}"), "%Y-%m-%d"),
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
    (re.compile(r"^\d{2}/\d{2}/\d{2}$"), "%d/%m/%y"),
)
COLONNES = {"JOUR": "jour", "LIBELLE_ARRET": "nom_arret", "NB_VALD": "nb_vald"}


@dataclass
class Lecture:
    """Résultat de la lecture d'un fichier : table et nombres de lignes touchées."""

    table: pd.DataFrame
    lignes_lues: int
    non_numeriques: int


def normaliser_nom(nom: object) -> str:
    """Majuscules sans accents ni ponctuation : « Achères-Ville » -> « ACHERES VILLE »."""
    texte = unicodedata.normalize("NFKD", str(nom)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", " ", texte).strip()


def _decoder(contenu: bytes) -> str:
    if contenu[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return contenu.decode("utf-16")
    try:
        return contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenu.decode("cp1252")


def lire_texte(texte: str) -> Lecture:
    """Lit le contenu d'un fichier de validations quel que soit son format."""
    separateur = "\t" if "\t" in texte.split("\n", 1)[0] else ";"
    brut = pd.read_csv(
        io.StringIO(texte),
        sep=separateur,
        dtype=str,
        usecols=lambda c: c.strip().upper() in COLONNES,
    )
    brut.columns = [COLONNES[c.strip().upper()] for c in brut.columns]
    manquantes = set(COLONNES.values()) - set(brut.columns)
    if manquantes:
        raise ValueError(f"colonnes absentes : {sorted(manquantes)}")

    jours = brut["jour"].str.strip()
    exemple = jours.dropna().iloc[0]
    format_date = next((f for motif, f in FORMATS_DATE if motif.match(exemple)), None)
    if format_date is None:
        raise ValueError(f"format de date inconnu : {exemple!r}")
    brut["jour"] = pd.to_datetime(jours.str[:10], format=format_date, errors="raise")
    nombres = pd.to_numeric(brut["nb_vald"].str.strip(), errors="coerce")
    non_numeriques = int(nombres.isna().sum())
    brut["nb_vald"] = nombres
    brut["nom_arret"] = brut["nom_arret"].map(normaliser_nom)
    quotidien = (
        brut.dropna(subset=["nb_vald"])
        .groupby(["jour", "nom_arret"], as_index=False)["nb_vald"]
        .sum()
    )
    return Lecture(quotidien, len(brut), non_numeriques)


def membres_utiles(archive: zipfile.ZipFile, annee: int) -> list[zipfile.ZipInfo]:
    """Fichiers de nombre de validations de l'année (ni profils, ni xlsx, ni zip imbriqué)."""
    retenus = []
    for info in archive.infolist():
        trouve = NOM_FICHIER.search(info.filename)
        if trouve and int(trouve["annee"]) == annee:
            retenus.append(info)
    return retenus


def lire_archives(dossier: Path, annees: range) -> tuple[pd.DataFrame, list[Etape]]:
    """Lit les zips annuels et retourne les validations quotidiennes par arrêt."""
    tables, lues, non_num = [], 0, 0
    for annee in annees:
        with zipfile.ZipFile(dossier / f"data-rf-{annee}.zip") as archive:
            for info in membres_utiles(archive, annee):
                lecture = lire_texte(_decoder(archive.read(info)))
                tables.append(lecture.table)
                lues += lecture.lignes_lues
                non_num += lecture.non_numeriques
    toutes = pd.concat(tables, ignore_index=True)
    avant = len(toutes)
    toutes = toutes.drop_duplicates(["jour", "nom_arret"], keep="first")
    etapes = [
        Etape("lignes de validations lues", lues),
        Etape("valeurs non numériques ignorées", non_num),
        Etape(
            "jours d'arrêt en double (fichiers qui se chevauchent) supprimés", avant - len(toutes)
        ),
    ]
    return toutes.sort_values(["jour", "nom_arret"]).reset_index(drop=True), etapes


def preparer_referentiel(brut: pd.DataFrame) -> pd.DataFrame:
    """Arrêts ferrés et lignes qui les desservent : (nom_arret, mode, ligne), sans doublon."""
    ferres = brut[
        brut["mode"].isin(["RapidTransit", "LocalTrain", "Metro", "Tramway", "regionalRail"])
    ]
    out = pd.DataFrame(
        {
            "nom_arret": ferres["stop_name"].map(normaliser_nom),
            "mode": ferres["mode"],
            "ligne": ferres["shortName"],
        }
    )
    return out.drop_duplicates().reset_index(drop=True)
