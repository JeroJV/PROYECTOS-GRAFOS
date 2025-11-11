# src/gui_menu.py
import pygame
import sys
from pygame.locals import *
from pathlib import Path
import json
from src.io import load_data

WINDOW_WIDTH = 900
WINDOW_HEIGHT = 600
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LIST_X = 80
LIST_Y = 180
ITEM_H = 42
VISIBLE_ITEMS = 8

class MenuGUI:
    def __init__(self):
        pygame.init()
        self.win = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Proyecto Grafos - Selección JSON")
        self.font_title = pygame.font.SysFont("Arial", 36, bold=True)
        self.font_item = pygame.font.SysFont("Arial", 20)
        self.font_small = pygame.font.SysFont("Arial", 16)

        self.files = self.scan_data_folder()
        self.selected_index = 0 if self.files else None
        self.scroll = 0

        # Botones
        self.btn_start = pygame.Rect(640, 480, 200, 50)
        self.btn_refresh = pygame.Rect(640, 410, 200, 50)

    def scan_data_folder(self):
        files = []
        if not DATA_DIR.exists():
            return files

        for p in sorted(DATA_DIR.glob("*.json")):
            preview = self.preview_file(p)
            files.append({"path": p, "name": p.name, "preview": preview})
        return files

    def preview_file(self, path: Path):
        """
        Intenta cargar con load_data para obtener (n_constelaciones, n_estrellas).
        Si falla, intenta parsear JSON y obtener estructura mínima.
        """
        try:
            consts, _ = load_data(str(path))
            n_const = len(consts)
            n_stars = sum(len(c.stars) for c in consts)
            return (n_const, n_stars)
        except Exception:
            # Fallback: try read crude counts
            try:
                with open(path, "r", encoding="utf-8") as f:
                    j = json.load(f)
                consts = j.get("constellations") or j.get("constelaciones") or []
                n_const = len(consts)
                n_stars = 0
                for c in consts:
                    starts = c.get("starts") or c.get("stars") or []
                    n_stars += len(starts)
                return (n_const, n_stars)
            except Exception:
                return (0, 0)

    def draw_title(self):
        title = self.font_title.render("Proyecto Grafos — Seleccione JSON", True, (255, 255, 210))
        self.win.blit(title, (WINDOW_WIDTH//2 - title.get_width()//2, 30))

        info = self.font_small.render(f"Carpeta: {DATA_DIR}", True, (200,200,200))
        self.win.blit(info, (LIST_X, 85))

        hint = self.font_small.render("Click archivo → luego 'Iniciar Simulación'. Use rueda o PgUp/PgDn para desplazarse.", True, (160,160,160))
        self.win.blit(hint, (LIST_X, 110))

    def draw_list(self):
        # background panel
        pygame.draw.rect(self.win, (18, 18, 28), (LIST_X-10, LIST_Y-10, 460, VISIBLE_ITEMS*ITEM_H + 20), border_radius=6)
        # items
        for i in range(VISIBLE_ITEMS):
            idx = self.scroll + i
            y = LIST_Y + i * ITEM_H
            if idx >= len(self.files):
                break
            itm = self.files[idx]
            rect = pygame.Rect(LIST_X, y, 440, ITEM_H-6)

            # highlight selected
            if idx == self.selected_index:
                pygame.draw.rect(self.win, (70, 80, 120), rect, border_radius=6)
            else:
                pygame.draw.rect(self.win, (28, 30, 40), rect, border_radius=6)

            # filename
            name_surf = self.font_item.render(itm["name"], True, (240,240,240))
            self.win.blit(name_surf, (rect.x + 8, rect.y + 6))

            # preview counts
            n_const, n_stars = itm["preview"]
            preview_txt = f"{n_const} constelaciones, {n_stars} estrellas"
            pr_surf = self.font_small.render(preview_txt, True, (180, 200, 180))
            self.win.blit(pr_surf, (rect.x + 260, rect.y + 10))

    def draw_buttons(self):
        # Refresh
        mx, my = pygame.mouse.get_pos()
        for rect, text in [(self.btn_refresh, "Refrescar lista"), (self.btn_start, "Iniciar Simulación")]:
            hover = rect.collidepoint(mx, my)
            bg = (85, 90, 140) if hover else (60, 65, 110)
            pygame.draw.rect(self.win, bg, rect, border_radius=8)
            pygame.draw.rect(self.win, (200,200,200), rect, 2, border_radius=8)
            txt = self.font_item.render(text, True, (255,255,255))
            self.win.blit(txt, (rect.x + (rect.width - txt.get_width())//2, rect.y + (rect.height - txt.get_height())//2))

        # show selected file name
        if self.selected_index is not None and self.selected_index < len(self.files):
            sel = self.files[self.selected_index]
            sel_txt = self.font_small.render("Seleccionado: " + sel["name"], True, (200,255,200))
            self.win.blit(sel_txt, (LIST_X, LIST_Y + VISIBLE_ITEMS*ITEM_H + 30))
        else:
            none_txt = self.font_small.render("Seleccionado: (ninguno)", True, (180,180,180))
            self.win.blit(none_txt, (LIST_X, LIST_Y + VISIBLE_ITEMS*ITEM_H + 30))

    def handle_mouse(self, pos):
        x, y = pos
        # click on list
        if LIST_X <= x <= LIST_X + 440 and LIST_Y <= y <= LIST_Y + VISIBLE_ITEMS*ITEM_H:
            rel = y - LIST_Y
            idx = self.scroll + (rel // ITEM_H)
            if 0 <= idx < len(self.files):
                self.selected_index = idx

        # buttons
        if self.btn_refresh.collidepoint(pos):
            self.files = self.scan_data_folder()
            if self.files and (self.selected_index is None or self.selected_index >= len(self.files)):
                self.selected_index = 0
            self.scroll = 0

        if self.btn_start.collidepoint(pos):
            if self.selected_index is None:
                print("[MENU] Debes seleccionar un archivo JSON antes de iniciar.")
            else:
                return True
        return False

    def run(self):
        clock = pygame.time.Clock()

        while True:
            self.win.fill((10,10,18))
            self.draw_title()
            self.draw_list()
            self.draw_buttons()

            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == MOUSEBUTTONDOWN and event.button == 1:
                    got = self.handle_mouse(event.pos)
                    if got:
                        # return absolute path string
                        return str(self.files[self.selected_index]["path"])

                if event.type == MOUSEBUTTONDOWN and event.button == 4:  # wheel up
                    self.scroll = max(0, self.scroll - 1)
                if event.type == MOUSEBUTTONDOWN and event.button == 5:  # wheel down
                    if self.scroll + VISIBLE_ITEMS < len(self.files):
                        self.scroll += 1

                if event.type == KEYDOWN:
                    if event.key == K_DOWN:
                        if self.selected_index is None:
                            self.selected_index = 0
                        elif self.selected_index + 1 < len(self.files):
                            self.selected_index += 1
                            if self.selected_index >= self.scroll + VISIBLE_ITEMS:
                                self.scroll += 1
                    if event.key == K_UP:
                        if self.selected_index is not None and self.selected_index > 0:
                            self.selected_index -= 1
                            if self.selected_index < self.scroll:
                                self.scroll = max(0, self.scroll - 1)
                    if event.key == K_PAGEUP:
                        self.scroll = max(0, self.scroll - VISIBLE_ITEMS)
                    if event.key == K_PAGEDOWN:
                        if self.scroll + VISIBLE_ITEMS < len(self.files):
                            self.scroll = min(len(self.files)-VISIBLE_ITEMS, self.scroll + VISIBLE_ITEMS)

            pygame.display.update()
            clock.tick(30)
