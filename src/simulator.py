# src/simulator.py
from dataclasses import dataclass
from copy import deepcopy
import random
import os
import pygame
import threading
import time

@dataclass
class BurroState:
    energia: float
    salud: str
    pasto: float
    edad_actual: float
    vida_maxima: float
    tiempo_vida_restante: float
    estrellas_visitadas: list
    consumo_por_estrella: dict
    investigacion_por_estrella: dict
    viajes_galacticos: list


class Simulator:
    def __init__(self, graph, info):
        self.graph = graph
        self._is_clone = False        # marcado para clones
        self.simulacion_finalizada = False

        # Ajustar salud inicial según energía
        salud = self._determinar_salud(info.energia_inicial)

        self.state = BurroState(
            energia=info.energia_inicial,
            salud=salud,
            pasto=info.pasto,
            edad_actual=info.start_age,
            vida_maxima=info.death_age,
            tiempo_vida_restante=info.death_age - info.start_age,
            estrellas_visitadas=[],
            consumo_por_estrella={},
            investigacion_por_estrella={},
            viajes_galacticos=[],
        )

        # Nodo actual: primer nodo del grafo
        self.current_node = list(graph.nodes.values())[0]

    # ==========================================================
    # ⚕️ ACTUALIZAR SALUD SEGÚN ENERGÍA
    # ==========================================================
    def _determinar_salud(self, energia):
        if energia > 75:
            return "Excelente"
        elif energia > 50:
            return "Buena"
        elif energia > 25:
            return "Mala"
        elif energia > 0:
            return "Moribundo"
        else:
            return "Muerto"

    def _actualizar_salud(self):
        nueva_salud = self._determinar_salud(self.state.energia)
        if nueva_salud != self.state.salud:
            print(f"[SALUD] Cambio: {self.state.salud} → {nueva_salud}")
        self.state.salud = nueva_salud

    # ==========================================================
    # 🔁 CLONAR SIMULADOR
    # ==========================================================
    def clone(self):
        temp = type("Temp", (), {})()
        temp.energia_inicial = self.state.energia
        temp.estado_salud = self.state.salud
        temp.pasto = self.state.pasto
        temp.start_age = self.state.edad_actual
        temp.death_age = self.state.vida_maxima

        new = Simulator(self.graph, temp)
        new.state = deepcopy(self.state)
        new.current_node = self.graph.nodes[self.current_node.id]
        # marcar que es un clon (para evitar efectos secundarios como abrir ventanas)
        new._is_clone = True
        return new

    # ==========================================================
    # ⚙️ ENERGÍA SEGÚN SALUD
    # ==========================================================
    def energia_por_kg(self):
        match self.state.salud:
            case "Excelente": return 5
            case "Buena": return 3
            case "Mala": return 2
            case "Moribundo": return 1
        return 0

    # ==========================================================
    # 🚀 EFECTO DE VISITA A UNA ESTRELLA
    # ==========================================================
    def _apply_visit(self, node, distancia):
        """
        Aplica efectos de llegar a `node` (consumo de tiempo, comer, investigación, hipergigante).
        Devuelve "OK" o "MUERTO".
        """
        # El viaje consume "distancia" en edad/tiempo de vida
        self.state.edad_actual += distancia
        self.state.tiempo_vida_restante = self.state.vida_maxima - self.state.edad_actual

        if self.state.tiempo_vida_restante <= 0:
            # no disparar finalización visual si es clon
            if not getattr(self, "_is_clone", False):
                self._finalizar_simulacion("Fin de vida del burro (edad máxima alcanzada)")
            return "MUERTO"

        self.state.estrellas_visitadas.append(node.label)

        # --- Alimentación si energía < 50% ---
        consumo = 0
        if self.state.energia < 50 and self.state.pasto > 0:
            # regla conservadora: comer hasta int(node.time_to_eat) kg o 1 kg mínimo
            try:
                max_kg = max(1, int(node.time_to_eat))
            except Exception:
                max_kg = 1
            kg = min(self.state.pasto, max_kg)

            consumo = kg
            self.state.pasto -= kg
            self.state.energia += kg * self.energia_por_kg()
            self.state.energia = min(100, self.state.energia)

        self.state.consumo_por_estrella[node.label] = consumo

        # --- Investigación (consume energía) ---
        inv = getattr(node, "amount_of_energy", 0)
        self.state.energia -= inv
        self.state.energia = max(0, self.state.energia)
        self.state.investigacion_por_estrella[node.label] = inv

        # Recalcular salud
        self._actualizar_salud()
        if self.state.salud == "Muerto":
            if not getattr(self, "_is_clone", False):
                self._finalizar_simulacion("El burro ha muerto por falta de energía")
            return "MUERTO"

        # --- Efectos por hipergigante ---
        if getattr(node, "hypergiant", False):
            # recargar 50% de la energía actual
            self.state.energia = min(100, self.state.energia * 1.5)
            # duplicar pasto en bodega
            self.state.pasto *= 2
            # teletransporte: change_galaxy modifica self.current_node internamente
            nuevo_nodo = self.change_galaxy(node.label)
            self.state.viajes_galacticos.append({
                "desde": node.label,
                "hacia": nuevo_nodo.label if nuevo_nodo else "N/A"
            })

        # OK si sigue con vida
        return "OK"

    # ==========================================================
    # 🌌 CAMBIO DE GALAXIA
    # ==========================================================
    def change_galaxy(self, current_label):
        """Simula un salto a otra constelación aleatoria."""
        otras_estrellas = [n for n in self.graph.nodes.values() if n.label != current_label]
        if not otras_estrellas:
            return None
        nuevo = random.choice(otras_estrellas)
        self.current_node = nuevo
        return nuevo

    # ==========================================================
    # 🧭 MOVIMIENTO AUTOMÁTICO (existente)
    # ==========================================================
    def move_to_next(self):
        caminos_disponibles = [
            l for l in self.current_node.links if not l.get("blocked", False)
        ]
        if not caminos_disponibles:
            # si es clon, no escribimos reporte; si no, finalizamos
            if not getattr(self, "_is_clone", False):
                self._finalizar_simulacion("Sin caminos disponibles")
            return "SIN_CAMINOS"

        link = random.choice(caminos_disponibles)
        next_id = link["starId"]
        dist = float(link["distance"])
        node = self.graph.nodes[next_id]

        status = self._apply_visit(node, dist)

        # Si el nodo no fue hipergigante, actualizamos current_node (hipergigante ya hace change_galaxy)
        if not getattr(node, "hypergiant", False):
            self.current_node = node

        if status == "MUERTO":
            return "FINALIZADO"

        caminos_restantes = [
            l for l in self.current_node.links if not l.get("blocked", False)
        ]
        if not caminos_restantes:
            if not getattr(self, "_is_clone", False):
                self._finalizar_simulacion("Fin del recorrido (sin caminos)")
            return "FINALIZADO"

        return "OK"

    # ==========================================================
    # ✅ METODO REQUERIDO POR PLANNER (compatibilidad)
    # ==========================================================
    def move_to_node_by_link(self, next_id=None):
        """
        Compatibilidad con Planner:
        - Si next_id es None => actúa como move_to_next()
        - Si next_id dado => intenta mover al nodo destino si existe enlace no bloqueado.
        Retorna strings: "NO_PATH", "MUERTO", "OK", "SIN_CAMINOS", "FINALIZADO"
        """
        if next_id is None:
            return self.move_to_next()

        # Buscar enlace concreto desde current_node hacia next_id
        link = next((l for l in self.current_node.links if l.get("starId") == next_id), None)
        if link is None or link.get("blocked", False):
            # No hay enlace directo (o está bloqueado)
            # No finalizar aquí — planner espera "NO_PATH"
            return "NO_PATH"

        dist = float(link.get("distance", 0.0))
        node = self.graph.nodes[next_id]

        status = self._apply_visit(node, dist)

        # Si el nodo no fue hipergigante, actualizamos current_node
        if not getattr(node, "hypergiant", False):
            self.current_node = node

        if status == "MUERTO":
            # Si NO es clon, realizamos finalización visible; si es clon, solo devolvemos MUERTO
            if not getattr(self, "_is_clone", False):
                self._finalizar_simulacion("Muerte del burro")
                return "FINALIZADO"
            return "MUERTO"

        # Si no hay caminos desde la nueva posición
        caminos_restantes = [l for l in self.current_node.links if not l.get("blocked", False)]
        if not caminos_restantes:
            if not getattr(self, "_is_clone", False):
                self._finalizar_simulacion("Fin del recorrido (sin caminos)")
                return "FINALIZADO"
            return "SIN_CAMINOS"

        return "OK"

    # ==========================================================
    # 🧾 REPORTE Y FINALIZACIÓN (con manejo de clones)
    # ==========================================================
    def _finalizar_simulacion(self, motivo="Fin del recorrido"):
        # Evitar múltiples finales
        if getattr(self, "simulacion_finalizada", False):
            return
        self.simulacion_finalizada = True

        # Si es clon, no abrir ventana ni escribir reporte; solo marcar y regresar
        if getattr(self, "_is_clone", False):
            # guardamos estado mínimo para análisis por planner
            self._final_motivo = motivo
            return

        print(f"\n🚨 Simulación finalizada: {motivo}")
        try:
            filename = self.end(motivo)
            print(f"📄 Reporte guardado en {filename}")
        except Exception as e:
            print("[SIM ERROR] error al guardar reporte:", e)

        # Mostrar resumen en pygame en hilo separado (no bloquear)
        try:
            t = threading.Thread(target=self._mostrar_resumen_pygame, args=(motivo,), daemon=True)
            t.start()
        except Exception as e:
            print("[SIM ERROR] No se pudo lanzar ventana resumen:", e)

    def end(self, motivo="Fin del recorrido"):
        """Genera un archivo de reporte con los resultados del viaje y devuelve la ruta absoluta."""
        os.makedirs("reports", exist_ok=True)
        filename = f"reports/reporte_viaje.txt"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write("=== REPORTE FINAL DEL VIAJE ===\n\n")
                f.write(f"Motivo de finalización: {motivo}\n\n")
                f.write(f"Salud final: {self.state.salud}\n")
                f.write(f"Energía final: {self.state.energia:.2f}%\n")
                f.write(f"Pasto restante: {self.state.pasto:.2f} kg\n")
                f.write(f"Edad final: {self.state.edad_actual:.2f}\n")
                f.write(f"Tiempo vida restante: {self.state.tiempo_vida_restante:.2f}\n\n")
                f.write("--- Estrellas visitadas ---\n")
                for e in self.state.estrellas_visitadas:
                    f.write(f"⭐ {e}\n")
                f.write("\n--- Consumo por estrella ---\n")
                for k, v in self.state.consumo_por_estrella.items():
                    f.write(f"{k}: {v}\n")
                f.write("\n--- Investigación ---\n")
                for k, v in self.state.investigacion_por_estrella.items():
                    f.write(f"{k}: {v}\n")
                if getattr(self.state, "viajes_galacticos", None):
                    f.write("\n--- Viajes galácticos ---\n")
                    for v in self.state.viajes_galacticos:
                        f.write(f"{v['desde']} → {v['hacia']}\n")
            return os.path.abspath(filename)
        except Exception as e:
            print("[SIM ERROR] Excepción al escribir reporte:", e)
            raise

    # ==========================================================
    # 🪟 MOSTRAR RESUMEN EN PANTALLA (POCO INVASIVO)
    # ==========================================================
    def _mostrar_resumen_pygame(self, motivo):
        try:
            pygame.init()
            ancho, alto = 700, 420
            screen = pygame.display.set_mode((ancho, alto))
            pygame.display.set_caption("Reporte Final del Viaje 🧾")

            font = pygame.font.SysFont("Arial", 20)
            clock = pygame.time.Clock()

            resumen = [
                "=== REPORTE FINAL ===",
                f"Motivo: {motivo}",
                f"Energía final: {self.state.energia:.2f}%",
                f"Pasto restante: {self.state.pasto:.2f} kg",
                f"Edad final: {self.state.edad_actual:.2f}",
                f"Tiempo vida restante: {self.state.tiempo_vida_restante:.2f}",
                "",
                f"Estrellas visitadas ({len(self.state.estrellas_visitadas)}):"
            ] + self.state.estrellas_visitadas[:10]

            running = True
            while running:
                screen.fill((18, 18, 30))
                y = 20
                for line in resumen:
                    text = font.render(line, True, (230, 230, 230))
                    screen.blit(text, (20, y))
                    y += 28

                info = font.render("Presiona cualquier tecla para cerrar este resumen...", True, (170, 170, 180))
                screen.blit(info, (20, alto - 40))

                pygame.display.flip()
                for event in pygame.event.get():
                    if event.type == pygame.QUIT or event.type == pygame.KEYDOWN:
                        running = False

                clock.tick(30)

            pygame.quit()
        except Exception as e:
            print("[SIM ERROR] error en ventana resumen:", e)
