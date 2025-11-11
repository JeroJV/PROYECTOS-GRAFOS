# src/models.py

class Star:
    def __init__(self, 
                 id, label, radius,
                 time_to_eat, amount_of_energy,
                 x, y,
                 hypergiant,
                 linked_to):

        self.id = id
        self.label = label
        self.radius = radius
        self.time_to_eat = time_to_eat
        self.amount_of_energy = amount_of_energy
        self.pos = (x, y)
        self.hypergiant = hypergiant
        self.links = linked_to


class Constellation:
    def __init__(self, name, stars):
        self.name = name
        self.stars = stars


class DonkeyInfo:
    def __init__(self, energia_inicial, estado_salud, pasto, start_age, death_age):
        self.energia_inicial = energia_inicial
        self.estado_salud = estado_salud
        self.pasto = pasto
        self.start_age = start_age
        self.death_age = death_age
