# src/config_stars.py
import pygame
from typing import List

def configure_stars(constellations: List):
    """
    Interfaz Pygame para ajustar, por estrella, el 'amount_of_energy' (investigación)
    y 'life_effect' (vida ganada o perdida). Retorna la misma lista modificada.
    """
    pygame.init()
    screen = pygame.display.set_mode((960, 720))
    pygame.display.set_caption("🌌 Configuración de Estrellas - Labor Investigativa")
    clock = pygame.time.Clock()

    # === Colores y fuentes ===
    FONT = pygame.font.SysFont("Arial", 18)
    FONT_SMALL = pygame.font.SysFont("Arial", 16)
    FONT_TITLE = pygame.font.SysFont("Arial", 32, bold=True)
    COLOR_BG1 = (18, 20, 40)
    COLOR_BG2 = (28, 40, 70)
    COLOR_CARD = (40, 50, 90)
    COLOR_CARD_ALT = (30, 40, 70)
    COLOR_HIGHLIGHT = (90, 160, 255)
    COLOR_TEXT = (230, 230, 240)

    # === Crear lista de estrellas ===
    flat = []
    for const in constellations:
        for s in const.stars:
            if not hasattr(s, "life_effect"):
                s.life_effect = 0.0
            flat.append((const, s))

    if not flat:
        pygame.quit()
        return constellations

    selected = 0
    scroll = 0
    per_page = 12

    def draw_gradient(surface, color_top, color_bottom):
        """Fondo degradado."""
        for y in range(surface.get_height()):
            ratio = y / surface.get_height()
            r = int(color_top[0] * (1 - ratio) + color_bottom[0] * ratio)
            g = int(color_top[1] * (1 - ratio) + color_bottom[1] * ratio)
            b = int(color_top[2] * (1 - ratio) + color_bottom[2] * ratio)
            pygame.draw.line(surface, (r, g, b), (0, y), (surface.get_width(), y))

    running = True
    while running:
        # === Fondo degradado ===
        draw_gradient(screen, COLOR_BG1, COLOR_BG2)

        # === Título ===
        screen.blit(FONT_TITLE.render("Configuración de Estrellas", True, (255, 255, 255)), (40, 20))
        screen.blit(FONT_SMALL.render("↑/↓ mover • ←/→ energía • Shift+←/→ vida • Enter guardar • Esc cancelar", True, (200, 200, 200)), (40, 65))

        # === Mostrar estrellas ===
        start = scroll
        end = min(len(flat), scroll + per_page)
        y = 110
        for idx in range(start, end):
            const, star = flat[idx]
            is_sel = (idx == selected)
            rect = pygame.Rect(40, y - 8, 880, 46)
            color = COLOR_HIGHLIGHT if is_sel else (COLOR_CARD if idx % 2 == 0 else COLOR_CARD_ALT)
            pygame.draw.rect(screen, color, rect, border_radius=8)
            if is_sel:
                pygame.draw.rect(screen, (255, 255, 255), rect, 2, border_radius=8)

            # Texto (más corto)
            label = f"{const.name} → {star.label}"
            txt1 = FONT.render(label, True, COLOR_TEXT)
            screen.blit(txt1, (55, y))

            # Datos
            ae = getattr(star, "amount_of_energy", 0)
            le = getattr(star, "life_effect", 0.0)
            info = f"Investigación: {ae:.1f}   Vida: {le:+.1f}"
            txt2 = FONT_SMALL.render(info, True, (210, 210, 210))
            screen.blit(txt2, (500, y))
            y += 52

        # Footer
        page_text = FONT_SMALL.render(f"Mostrando {start+1}-{end} de {len(flat)} estrellas", True, (180, 180, 200))
        screen.blit(page_text, (40, 680))

        pygame.display.flip()

        # === Eventos ===
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                return None
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return None
                if ev.key == pygame.K_UP:
                    selected = max(0, selected - 1)
                    if selected < scroll:
                        scroll = max(0, scroll - 1)
                elif ev.key == pygame.K_DOWN:
                    selected = min(len(flat) - 1, selected + 1)
                    if selected >= scroll + per_page:
                        scroll += 1
                elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    _, star = flat[selected]
                    mods = pygame.key.get_mods()
                    step = 0.5
                    delta = step if ev.key == pygame.K_RIGHT else -step

                    if mods & pygame.KMOD_SHIFT:
                        star.life_effect = round(star.life_effect + delta, 2)
                    else:
                        curr = getattr(star, "amount_of_energy", 0.0)
                        star.amount_of_energy = max(0.0, round(curr + delta, 2))
                elif ev.key == pygame.K_RETURN:
                    pygame.quit()
                    return constellations

        clock.tick(30)

    pygame.quit()
    return constellations
