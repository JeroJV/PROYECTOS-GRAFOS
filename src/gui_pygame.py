import pygame
import sys
import os
from pygame.locals import *
from src.planner import Planner

WINDOW_WIDTH = 900
WINDOW_HEIGHT = 600
MAP_SCALE = 3


class GameGUI:
    def __init__(self, graph, simulator, best_route):
        pygame.init()
        self.graph = graph
        self.sim = simulator
        self.route = best_route
        self.route_index = 0

        self.selected_edge = None
        self.selected_start_node = None

        self.win = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Proyecto Grafos - NASA Burro Mission")

        self.font = pygame.font.SysFont("Arial", 18)
        self.burro_pos = self.to_screen(simulator.current_node.pos)

        # Imagen del burro
        burro_path = os.path.join(os.path.dirname(__file__), "assets", "images", "burro.png")
        try:
            self.burro_img = pygame.image.load(burro_path).convert_alpha()
            self.burro_img = pygame.transform.scale(self.burro_img, (40, 40))
        except Exception as e:
            print(f"[ERROR] No se pudo cargar la imagen del burro: {e}")
            self.burro_img = None

        # Sonido de muerte
        death_sound_path = os.path.join(os.path.dirname(__file__), "assets", "sounds", "burro_death.wav")
        try:
            if os.path.exists(death_sound_path):
                pygame.mixer.init()
                self.death_sound = pygame.mixer.Sound(death_sound_path)
            else:
                self.death_sound = None
        except Exception as e:
            print(f"[WARN] No se pudo inicializar el sonido: {e}")
            self.death_sound = None

        self.burro_dead = False

    def to_screen(self, pos):
        x = int(pos[0] * MAP_SCALE) + 50
        y = int(pos[1] * MAP_SCALE) + 50
        return (x, y)

    # -----------------------------------------------------------
    # GRAFO
    # -----------------------------------------------------------
    def draw_graph(self):
        for node in self.graph.nodes.values():
            for link in node.links:
                target_id = link["starId"]
                if target_id not in self.graph.nodes:
                    continue
                target = self.graph.nodes[target_id]
                color = (200, 0, 0) if link.get("blocked", False) else (140, 140, 140)
                pygame.draw.line(
                    self.win, color,
                    self.to_screen(node.pos),
                    self.to_screen(target.pos),
                    2
                )

        for node in self.graph.nodes.values():
            c = node.color
            radius = 8 if getattr(node, "hypergiant", False) else 6
            if self.selected_start_node == node.id:
                pygame.draw.circle(self.win, (255, 255, 0), self.to_screen(node.pos), radius + 3)
            pygame.draw.circle(self.win, c, self.to_screen(node.pos), radius)
            txt = self.font.render(node.label, True, (255, 255, 100))
            px, py = self.to_screen(node.pos)
            self.win.blit(txt, (px + 8, py))

    def get_clicked_node(self, mouse_pos):
        mx, my = mouse_pos
        for node in self.graph.nodes.values():
            nx, ny = self.to_screen(node.pos)
            if ((mx - nx) ** 2 + (my - ny) ** 2) ** 0.5 < 10:
                return node.id
        return None

    def select_start_star(self):
        print("[GUI] Selecciona la estrella de inicio (clic).")
        selecting = True
        while selecting:
            self.win.fill((0, 0, 30))
            self.draw_graph()
            tip = self.font.render("Haz clic en una estrella para comenzar", True, (255, 255, 0))
            self.win.blit(tip, (80, 20))
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == MOUSEBUTTONDOWN and event.button == 1:
                    node_id = self.get_clicked_node(event.pos)
                    if node_id:
                        self.selected_start_node = node_id
                        selecting = False
                        print(f"[GUI] Estrella inicial seleccionada: {self.graph.nodes[node_id].label}")
                        break
                if event.type == KEYDOWN and event.key == K_RETURN:
                    selecting = False
                    print("[GUI] No se seleccionó ninguna, se usa la primera por defecto.")
                    break

        if self.selected_start_node:
            self.sim.current_node = self.graph.nodes[self.selected_start_node]
            self.burro_pos = self.to_screen(self.sim.current_node.pos)
            planner = Planner(self.graph, self.sim)
            self.route = planner.find_best_route(max_nodes_search=3000)
            self.route_index = 0

    def click_toggle_edge(self, mouse_pos):
        mx, my = mouse_pos
        nearest_edge = None
        nearest_dist = 15
        for node in self.graph.nodes.values():
            x1, y1 = self.to_screen(node.pos)
            for link in node.links:
                t = self.graph.nodes.get(link["starId"])
                if not t:
                    continue
                x2, y2 = self.to_screen(t.pos)
                px, py = mx - x1, my - y1
                dx, dy = x2 - x1, y2 - y1
                if dx == 0 and dy == 0:
                    continue
                u = (px * dx + py * dy) / float(dx * dx + dy * dy)
                if not (0 <= u <= 1):
                    continue
                ix = x1 + u * dx
                iy = y1 + u * dy
                dist = ((mx - ix) ** 2 + (my - iy) ** 2) ** 0.5
                if dist < nearest_dist:
                    nearest_dist = dist
                    nearest_edge = (node.id, link)

        if nearest_edge:
            node_id, link = nearest_edge
            link["blocked"] = not link.get("blocked", False)
            print(f"[GUI] Camino {node_id} -> {link['starId']} bloqueado={link['blocked']}")
            target = self.graph.nodes.get(link["starId"])
            if target:
                for back_link in target.links:
                    if back_link["starId"] == node_id:
                        back_link["blocked"] = link["blocked"]
            self.recompute_route()

    def recompute_route(self):
        print("\n[GUI] Recalculando ruta…")
        planner = Planner(self.graph, self.sim)
        new_route = planner.find_best_route(max_nodes_search=3000)
        if len(new_route) <= 1:
            print("[GUI] No existe ruta válida.")
            self.route = [self.sim.current_node.id]
            self.route_index = 0
            return
        self.route = new_route
        self.route_index = 0
        first = self.route[0]
        node = self.graph.nodes[first]
        self.burro_pos = self.to_screen(node.pos)
        print(f"[GUI] Nueva ruta: {self.route}")

    def draw_burro(self):
        if self.burro_img:
            burro_rect = self.burro_img.get_rect(center=self.burro_pos)
            self.win.blit(self.burro_img, burro_rect)
        else:
            pygame.draw.circle(self.win, (0, 255, 0), self.burro_pos, 10)
            pygame.draw.circle(self.win, (255, 255, 255), self.burro_pos, 10, 2)
        if self.burro_dead:
            big_font = pygame.font.SysFont("Arial", 32, bold=True)
            text = big_font.render("EL BURRO HA MUERTO 💀", True, (255, 60, 60))
            tx = (WINDOW_WIDTH - text.get_width()) // 2
            ty = (WINDOW_HEIGHT - text.get_height()) // 2
            overlay = pygame.Surface((text.get_width() + 24, text.get_height() + 18), pygame.SRCALPHA)
            overlay.fill((10, 10, 10, 180))
            self.win.blit(overlay, (tx - 12, ty - 9))
            self.win.blit(text, (tx, ty))

    # NUEVO MENÚ DE MUERTE
    def show_death_menu(self):
        big_font = pygame.font.SysFont("Arial", 36, bold=True)
        small_font = pygame.font.SysFont("Arial", 24)
        title = big_font.render("💀 EL BURRO HA MUERTO 💀", True, (255, 80, 80))
        opt1 = small_font.render("[R] Reintentar", True, (255, 255, 255))
        opt2 = small_font.render("[Q] Salir", True, (255, 255, 255))
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.win.blit(overlay, (0, 0))
        self.win.blit(title, ((WINDOW_WIDTH - title.get_width()) // 2, 230))
        self.win.blit(opt1, ((WINDOW_WIDTH - opt1.get_width()) // 2, 320))
        self.win.blit(opt2, ((WINDOW_WIDTH - opt2.get_width()) // 2, 360))

    def draw_panel(self):
        pygame.draw.rect(self.win, (35, 35, 35), (650, 0, 250, WINDOW_HEIGHT))
        lines = [
            f"Energía: {self.sim.state.energia:.1f}",
            f"Salud: {self.sim.state.salud}",
            f"Pasto: {self.sim.state.pasto}",
            f"Edad: {self.sim.state.edad_actual:.1f}",
            f"Vida restante: {self.sim.state.tiempo_vida_restante:.1f}",
        ]
        y = 15
        for t in lines:
            tx = self.font.render(t, True, (255, 255, 255))
            self.win.blit(tx, (660, y))
            y += 28
        tip = self.font.render("CLICK = bloquear camino", True, (255, 180, 0))
        self.win.blit(tip, (660, WINDOW_HEIGHT - 40))
        tip2 = self.font.render("SPACE = avanzar", True, (255, 180, 0))
        self.win.blit(tip2, (660, WINDOW_HEIGHT - 65))

    def move_one_step(self):
        if self.burro_dead:
            print("[GUI] El burro ya ha muerto. No se puede avanzar.")
            return
        if self.route_index >= len(self.route) - 1:
            print("Ruta finalizada.")
            return

        current_id = self.route[self.route_index]
        next_id = self.route[self.route_index + 1]
        status = self.sim.move_to_node_by_link(next_id)
        start_node = self.graph.nodes[current_id]
        end_node = self.graph.nodes[next_id]
        start_pos = self.to_screen(start_node.pos)
        end_pos = self.to_screen(end_node.pos)

        steps = 40
        for i in range(steps + 1):
            t = i / steps
            x = start_pos[0] + (end_pos[0] - start_pos[0]) * t
            y = start_pos[1] + (end_pos[1] - start_pos[1]) * t
            self.burro_pos = (int(x), int(y))
            self.update_screen()
            pygame.time.delay(30)

        self.route_index += 1
        print(f"[GUI] Avance a {end_node.label} | Estado simulador: {status}")

        if status in ("MUERTO", "FINALIZADO"):
            self.burro_dead = True
            try:
                if self.death_sound:
                    self.death_sound.play()
            except Exception as e:
                print(f"[WARN] Error al reproducir sonido de muerte: {e}")
            print("[GUI] El burro ha muerto. Se generará el reporte y se mostrará resumen (si aplica).")

    def update_screen(self):
        self.win.fill((0, 0, 30))
        self.draw_graph()
        self.draw_burro()
        self.draw_panel()
        pygame.display.update()

    # LOOP PRINCIPAL con menú de muerte
    def run(self):
        self.select_start_star()
        self.update_screen()

        running = True
        while running:
            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()

                if self.burro_dead:
                    if event.type == KEYDOWN:
                        if event.key == K_r:
                            print("[GUI] Reiniciando simulación...")
                            from src.simulator import Simulator
                            self.sim = Simulator(self.graph)
                            planner = Planner(self.graph, self.sim)
                            self.route = planner.find_best_route(max_nodes_search=3000)
                            self.route_index = 0
                            self.burro_dead = False
                            self.selected_start_node = None
                            self.select_start_star()
                            self.update_screen()
                        elif event.key == K_q:
                            print("[GUI] Saliendo del juego...")
                            pygame.quit()
                            sys.exit()
                    continue

                if event.type == KEYDOWN and event.key == K_SPACE:
                    if not self.burro_dead:
                        self.move_one_step()
                        self.update_screen()
                elif event.type == MOUSEBUTTONDOWN and event.button == 1:
                    self.click_toggle_edge(event.pos)
                    self.update_screen()

            if self.burro_dead:
                self.show_death_menu()
            pygame.display.update()
