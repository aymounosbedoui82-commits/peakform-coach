import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from storage.database import Database  # noqa: E402


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "test.db")


# Answers given as option keys / numbers, per step id.
FOOTBALL = {
    "discipline": "football", "sexe": "homme", "taille": "178", "poids": "75", "age": "24",
    "lateralite": "droitier", "poste": "milieu", "style": "endurant", "niveau": "intermediaire",
    "objectif_cycle": "performance", "recuperation": "bonne", "ressenti": "frais",
    "blessure": "non", "club": "oui", "jours_club": "mardi, jeudi", "jours_match": "samedi",
    "jours_dispo": "lundi, mercredi, vendredi", "lieu": "salle", "activite": "moderee",
    "objectif_nutrition": "maintien", "repas": "4", "vegetarien": "non",
}
PADEL = {
    "discipline": "padel", "sexe": "femme", "taille": "1,65", "poids": "58 kg", "age": "31",
    "lateralite": "gaucher", "poste": "gauche", "style": "attaquant", "niveau": "avance",
    "objectif_cycle": "progression", "recuperation": "bonne", "ressenti": "frais",
    "blessure": "oui", "zone_blessure": "epaule", "club": "non",
    "jours_dispo": "mardi jeudi dimanche", "lieu": "cardio", "machine": "rameur",
    "activite": "sedentaire", "objectif_nutrition": "perte", "repas": "3", "vegetarien": "oui",
}
FITNESS = {
    "discipline": "fitness", "sexe": "homme", "taille": "182", "poids": "88", "age": "40",
    "style": "muscle", "niveau": "debutant", "objectif_cycle": "progression",
    "recuperation": "moyenne", "ressenti": "frais", "blessure": "non",
    "jours_dispo": "1, 3, 5, 6, 7", "lieu": "maison", "activite": "active",
    "objectif_nutrition": "prise", "repas": "5", "vegetarien": "non",
}
