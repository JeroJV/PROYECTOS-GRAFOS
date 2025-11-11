# src/main.py
from src.gui_menu import MenuGUI
from src.io import load_data
from src.graph import Graph
from src.simulator import Simulator
from src.planner import Planner
from src.gui_pygame import GameGUI

# Nuevo: configuración manual de estrellas
from src.config_stars import configure_stars

# Nuevo: visualización del grafo a escala
from src.graph_visualizer import show_graph


def main():
    # -------------------------------
    # MENU INICIAL
    # -------------------------------
    menu = MenuGUI()
    json_path = menu.run()  # espera hasta que elijas archivo

    print(f"[MAIN] Cargando JSON: {json_path}")

    # -------------------------------
    # CARGA DE DATOS
    # -------------------------------
    consts, donkey = load_data(json_path)

    # -------------------------------
    # OPCIÓN: CONFIGURAR ESTRELLAS MANUALMENTE
    # -------------------------------
    try:
        consts = configure_stars(consts)
    except Exception as e:
        print(f"[WARN] No se configuraron estrellas manualmente: {e}")

    # -------------------------------
    # CONSTRUIR GRAFO
    # -------------------------------
    graph = Graph().build_from_constellations(consts)

    # -------------------------------
    # VISUALIZAR GRAFO (200 µm x 200 µm)
    # -------------------------------
    try:
        show_graph(graph, scale=200)
    except Exception as e:
        print(f"[WARN] No se pudo mostrar el grafo: {e}")

    # -------------------------------
    # CREAR SIMULADOR
    # -------------------------------
    sim = Simulator(graph, donkey)

    # -------------------------------
    # CALCULAR RUTA
    # -------------------------------
    planner = Planner(graph, sim)
    best_route = planner.find_best_route(max_nodes_search=3000)

    print("[MAIN] Ruta encontrada:", best_route)

    # -------------------------------
    # INICIAR GUI DE JUEGO
    # -------------------------------
    gui = GameGUI(graph, sim, best_route)
    gui.run()


if __name__ == "__main__":
    main()
