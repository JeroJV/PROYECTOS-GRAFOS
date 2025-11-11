# src/graph.py
from src.models import Star, Constellation

class Graph:
    def __init__(self):
        self.nodes = {}

    # Colores asignados por constelación
    CONST_COLORS = [
        (0, 180, 255),  # azul
        (255, 200, 0),  # amarillo
        (0, 255, 120),  # verde
        (255, 100, 0),  # naranja
        (180, 0, 255),  # morado
        (255, 0, 120),  # fucsia
        (120, 255, 0),  # verde claro
        (255, 0, 0),    # rojo (solo para multi-constelación, pero se reserva)
    ]

    class GraphNode:
        def __init__(self, star: Star):
            self.id = star.id
            self.label = star.label
            self.pos = star.pos
            self.radius = star.radius
            self.time_to_eat = star.time_to_eat
            self.amount_of_energy = star.amount_of_energy
            self.hypergiant = star.hypergiant

            # Para después asignar colores
            self.constellations = []
            self.color = (255, 255, 255)
            self.multi_constellation = False

            # Links con campo blocked (se actualizarán/mapean después)
            self.links = []
            for l in getattr(star, "links", []):
                if "blocked" not in l:
                    l["blocked"] = False
                # guardamos tal cual; más tarde remapeamos ids si hace falta
                self.links.append(dict(l))

    def build_from_constellations(self, constellations):
        """
        Crea nodos respetando fusiones: si dos entradas representan la misma estrella
        (mismo label y misma coordenada x,y) se unifican en un único nodo canónico.
        Devuelve self.
        """

        # --- 1) Primer barrido: construir firma (label.lower(), x, y) -> primer id visto
        signature_to_canonical_id = {}
        oldid_to_canonical = {}

        # Los constellations que vienen pueden usar objetos Constellation/Star o dicts.
        # Normalizamos lectura de campos según el tipo.
        def star_signature_and_prep(st):
            # st puede ser instancia Star (con .pos) o dict con "coordenates"
            if hasattr(st, "pos"):
                x, y = st.pos
                label = getattr(st, "label", "").strip().lower()
                sid = getattr(st, "id", None)
            else:
                # dict-case
                coord = st.get("coordenates", {})
                x = coord.get("x", 0)
                y = coord.get("y", 0)
                label = st.get("label", "").strip().lower()
                sid = st.get("id", None)
            # redondea coordenadas a una precisión para evitar float tiny diffs
            return (label, round(float(x), 4), round(float(y), 4)), sid

        # Recorremos entradas de constelaciones para crear el mapeo
        for const in constellations:
            # const puede ser Constellation obj o dict
            stars_list = getattr(const, "stars", None) or const.get("starts", [])
            for st in stars_list:
                sig, sid = star_signature_and_prep(st)
                if sig in signature_to_canonical_id:
                    canonical = signature_to_canonical_id[sig]
                    oldid_to_canonical[sid] = canonical
                else:
                    signature_to_canonical_id[sig] = sid
                    oldid_to_canonical[sid] = sid

        # --- 2) Crear nodos canónicos usando la primera aparición ---
        # Para reconstruir un GraphNode necesitamos un objeto similar a Star; 
        # vamos a crear una pequeña estructura temporal con los atributos que usamos.
        class TmpStar:
            def __init__(self, sid, label, x,y, radius, time_to_eat, amount_of_energy, hypergiant, links):
                self.id = sid
                self.label = label
                self.pos = (float(x), float(y))
                self.radius = radius
                self.time_to_eat = time_to_eat
                self.amount_of_energy = amount_of_energy
                self.hypergiant = hypergiant
                self.links = links

        # Para saber si ya creamos un canónico, guardamos set
        created = set()

        for const in constellations:
            stars_list = getattr(const, "stars", None) or const.get("starts", [])
            for st in stars_list:
                # extraer campos
                if hasattr(st, "pos"):
                    sid = st.id
                    label = st.label
                    x,y = st.pos
                    radius = st.radius
                    time_to_eat = st.time_to_eat
                    amount_of_energy = st.amount_of_energy
                    hypergiant = st.hypergiant
                    links = getattr(st, "links", []) or []
                else:
                    sid = st.get("id")
                    label = st.get("label")
                    coord = st.get("coordenates", {})
                    x = coord.get("x", 0)
                    y = coord.get("y", 0)
                    radius = st.get("radius", 0)
                    time_to_eat = st.get("timeToEat", st.get("time_to_eat", 1))
                    amount_of_energy = st.get("amountOfEnergy", st.get("amount_of_energy", 0))
                    hypergiant = st.get("hypergiant", False)
                    links = st.get("linkedTo", st.get("links", [])) or []

                canonical_id = oldid_to_canonical.get(sid, sid)

                if canonical_id in created:
                    # ya creado, solo agregamos constelación después
                    continue

                # crear TmpStar y GraphNode
                tmp = TmpStar(canonical_id, label, x, y, radius, time_to_eat, amount_of_energy, hypergiant, [])
                node = Graph.GraphNode(tmp)
                self.nodes[canonical_id] = node
                created.add(canonical_id)

        # --- 3) Reconstruir enlaces: remapear starId usando oldid_to_canonical ---
        # Primero, limpiar links en cada nodo
        for node in self.nodes.values():
            node.links = []

        # Rellenar links a partir del JSON original (de nuevo)
        for const in constellations:
            stars_list = getattr(const, "stars", None) or const.get("starts", [])
            for st in stars_list:
                if hasattr(st, "pos"):
                    sid = st.id
                    raw_links = getattr(st, "links", []) or []
                else:
                    sid = st.get("id")
                    raw_links = st.get("linkedTo", []) or st.get("links", []) or []

                canon_from = oldid_to_canonical.get(sid, sid)
                if canon_from not in self.nodes:
                    continue

                for l in raw_links:
                    raw_to = l.get("starId") if isinstance(l, dict) else getattr(l, "starId", None)
                    if raw_to is None:
                        continue
                    canon_to = oldid_to_canonical.get(raw_to, raw_to)

                    # evitar enlaces a nodos inexistentes o enlaces reflexivos
                    if canon_to not in self.nodes or canon_to == canon_from:
                        continue

                    # crear link con distance y blocked (si existía)
                    distance = l.get("distance", l.get("dist", None)) if isinstance(l, dict) else None
                    blocked = l.get("blocked", False) if isinstance(l, dict) else False

                    # evitar duplicados: verificar si ya existe un enlace al mismo destino
                    exists = any(x["starId"] == canon_to for x in self.nodes[canon_from].links)
                    if not exists:
                        self.nodes[canon_from].links.append({
                            "starId": canon_to,
                            "distance": distance,
                            "blocked": blocked
                        })

        # --- 4) Asignar constelaciones y detectar multi-constelación ---
        # Reiniciar const lists
        for node in self.nodes.values():
            node.constellations = []

        for const in constellations:
            cname = getattr(const, "name", None) or const.get("name")
            stars_list = getattr(const, "stars", None) or const.get("starts", [])
            for st in stars_list:
                sid = st.id if hasattr(st, "id") else st.get("id")
                canon = oldid_to_canonical.get(sid, sid)
                if canon in self.nodes:
                    if cname not in self.nodes[canon].constellations:
                        self.nodes[canon].constellations.append(cname)

        # --- 5) Asignar color final a cada nodo ---
        const_color_map = {}
        for i, const in enumerate(constellations):
            name = getattr(const, "name", None) or const.get("name")
            const_color_map[name] = Graph.CONST_COLORS[i % len(Graph.CONST_COLORS)]

        for node in self.nodes.values():
            if len(node.constellations) == 1:
                cname = node.constellations[0]
                node.color = const_color_map.get(cname, (255,255,255))
                node.multi_constellation = False
            elif len(node.constellations) > 1:
                node.color = (255, 0, 0)  # rojo para multi-constelación
                node.multi_constellation = True
            else:
                node.color = (200, 200, 200)
                node.multi_constellation = False

        # --- 6) Validar enlaces (quitar enlaces a nodos que no existen tras el map) ---
        for node in self.nodes.values():
            new_links = []
            seen = set()
            for link in node.links:
                to = link.get("starId")
                if to in self.nodes and (to not in seen):
                    new_links.append(link)
                    seen.add(to)
            node.links = new_links

        return self
