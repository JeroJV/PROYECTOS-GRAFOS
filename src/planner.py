from copy import deepcopy
from typing import List, Tuple

class Planner:
    def __init__(self, graph, simulator):
        self.graph = graph
        self.simulator = simulator
        self.best_route = []
        self.best_count = 0
        self.best_distance = float("inf")

    def _neighbors(self, node_id):
        node = self.graph.nodes[node_id]
        for link in getattr(node, "links", []):
            if link.get("blocked", False):
                continue
            yield link.get("starId"), link.get("distance")

    def find_best_route(self, max_nodes_search: int = 1000) -> List[int]:
        start = self.simulator.current_node.id

        visited_from_sim = set()
        visited_labels = getattr(self.simulator.state, "estrellas_visitadas", []) or []
        if visited_labels:
            label_to_id = {n.label: nid for nid, n in self.graph.nodes.items()}
            for lab in visited_labels:
                if lab in label_to_id:
                    visited_from_sim.add(label_to_id[lab])

        visited_from_sim.add(start)
        visited = set([start]) | visited_from_sim
        route = [start]

        self.best_route = route.copy()
        self.best_count = len(visited_from_sim) if visited_from_sim else 1
        self.best_distance = 0.0

        stack = []
        stack.append((self.simulator.clone(), start, route.copy(), visited.copy(), 0.0))

        iterations = 0
        while stack and iterations < max_nodes_search:
            sim_clone, current_id, route_cur, visited_cur, dist_cur = stack.pop()
            iterations += 1

            neighs = list(self._neighbors(current_id))
            neighs.sort(key=lambda x: x[1] if x[1] is not None else float("inf"))

            for nid, d in neighs:
                if nid in visited_cur:
                    continue

                sim_next = sim_clone.clone()
                status = sim_next.move_to_node_by_link(nid)

                if status == "NO_PATH":
                    continue

                if status == "MUERTO":
                    new_count = len(sim_next.state.estrellas_visitadas)
                    new_dist = dist_cur + (d if d else 0)
                    if (new_count > self.best_count) or (new_count == self.best_count and new_dist < self.best_distance):
                        self.best_count = new_count
                        self.best_route = route_cur + [nid]
                        self.best_distance = new_dist
                    continue

                new_route = route_cur + [nid]
                new_visited = visited_cur.union({nid})
                new_dist = dist_cur + (d if d else 0)

                new_count = len(sim_next.state.estrellas_visitadas)
                if (new_count > self.best_count) or (new_count == self.best_count and new_dist < self.best_distance):
                    self.best_count = new_count
                    self.best_route = new_route.copy()
                    self.best_distance = new_dist

                stack.append((sim_next, nid, new_route, new_visited, new_dist))

        return self.best_route
