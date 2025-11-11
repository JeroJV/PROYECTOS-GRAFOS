# src/io.py
import json
from src.models import Star, Constellation, DonkeyInfo

def load_data(path):
    with open(path, "r") as f:
        data = json.load(f)

    constellations = []

    for const in data["constellations"]:
        stars = []

        for st in const["starts"]:
            star = Star(
                id=st["id"],
                label=st["label"],
                radius=st["radius"],
                time_to_eat=st["timeToEat"],
                amount_of_energy=st["amountOfEnergy"],
                x=st["coordenates"]["x"],
                y=st["coordenates"]["y"],
                hypergiant=st["hypergiant"],
                linked_to=st["linkedTo"]
            )
            stars.append(star)

        constellations.append(Constellation(const["name"], stars))

    donkey = DonkeyInfo(
        energia_inicial=data["burroenergiaInicial"],
        estado_salud=data["estadoSalud"],
        pasto=data["pasto"],
        start_age=data["startAge"],
        death_age=data["deathAge"]
    )

    return constellations, donkey
