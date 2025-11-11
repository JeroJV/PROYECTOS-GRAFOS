# src/graph_visualizer.py
import matplotlib.pyplot as plt

def show_graph(graph, scale=200):
    """
    Dibuja el grafo en un tablero de coordenadas a escala 200x200 µm.
    Las estrellas compartidas entre constelaciones se resaltan en rojo.
    """
    plt.figure(figsize=(8, 8))
    ax = plt.gca()

    # --- Configurar plano de coordenadas ---
    ax.set_xlim(0, scale)
    ax.set_ylim(0, scale)
    ax.set_aspect('equal', adjustable='box')
    ax.set_facecolor("#0d0d1a")

    ax.set_title("Mapa de Constelaciones (200 µm x 200 µm)", color="white", fontsize=12)
    ax.set_xlabel("X (µm)", color="white")
    ax.set_ylabel("Y (µm)", color="white")

    ax.tick_params(axis='x', colors='gray')
    ax.tick_params(axis='y', colors='gray')
    ax.grid(color="#444", linestyle="--", linewidth=0.4, alpha=0.5)

    # --- Dibujar aristas ---
    for node in graph.nodes.values():
        for link in node.links:
            if link["blocked"]:
                continue  # no dibujar caminos bloqueados
            if link["starId"] in graph.nodes:
                other = graph.nodes[link["starId"]]
                x1, y1 = node.pos
                x2, y2 = other.pos
                plt.plot([x1, x2], [y1, y2], color=(0.5, 0.5, 0.5), linewidth=0.8, alpha=0.6)

    # --- Dibujar nodos ---
    for node in graph.nodes.values():
        x, y = node.pos
        color = tuple(c / 255 for c in node.color)  # convertir a 0-1
        edge = "white" if node.multi_constellation else "black"

        plt.scatter(
            x, y,
            s=50,
            c=[color],
            edgecolors=edge,
            linewidths=0.4,
            zorder=3
        )
        plt.text(x + 1.5, y + 1.5, node.label, color="white", fontsize=8)

    plt.tight_layout()
    plt.show()
