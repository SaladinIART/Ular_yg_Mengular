"""Drawing with pygame. Reads game state; never changes it."""

from __future__ import annotations

import time

import pygame

from ular.config import TITLE
from ular.logic import DeathCause, Game, PowerUpType

# ------------------------------------------------------------------ layout
WIDTH, HEIGHT = 1400, 900
CELL = 25
BOARD_X, BOARD_Y = 20, 60
PANEL_W = 240

# ------------------------------------------------------------------ colours
BG = (12, 14, 18)
BOARD_BG = (20, 24, 30)
GRID = (34, 40, 48)
PANEL = (30, 35, 44)
TEXT = (235, 238, 242)
MUTED = (140, 148, 160)
ACCENT = (90, 220, 120)
DANGER = (235, 80, 80)
FOOD = (235, 60, 60)
OBSTACLE = (105, 110, 122)
OBSTACLE_EDGE = (70, 74, 84)
SNAKE_HEAD = (110, 240, 130)
BUTTON = (44, 52, 64)
BUTTON_SELECTED = (60, 150, 90)

# One colour per power-up, none shared with food, snake or obstacles.
POWERUP_COLOURS: dict[PowerUpType, tuple[int, int, int]] = {
    PowerUpType.SPEED: (250, 210, 50),   # yellow
    PowerUpType.DOUBLE: (220, 90, 230),  # magenta
    PowerUpType.SHIELD: (70, 210, 235),  # cyan
    PowerUpType.SLOW: (90, 120, 250),    # blue
    PowerUpType.SHRINK: (250, 150, 60),  # orange
}

DEATH_TEXT = {
    DeathCause.WALL: "You hit the wall.",
    DeathCause.SELF: "You bit your own tail.",
    DeathCause.OBSTACLE: "You hit an obstacle.",
}

MENU_ITEMS = ("Start Game", "Difficulty", "High Scores", "Quit")


def menu_rects() -> list[pygame.Rect]:
    """Button rectangles for the main menu (shared with the app for mouse clicks)."""
    w, h, gap, top = 320, 56, 18, 300
    return [pygame.Rect(WIDTH // 2 - w // 2, top + i * (h + gap), w, h) for i in range(len(MENU_ITEMS))]


def back_rect() -> pygame.Rect:
    return pygame.Rect(WIDTH // 2 - 110, HEIGHT - 120, 220, 52)


class Renderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self._fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self._overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    # ----------------------------------------------------------- helpers

    def font(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (size, bold)
        if key not in self._fonts:  # v1.3 rebuilt fonts every frame
            f = pygame.font.Font(None, size)
            f.set_bold(bold)
            self._fonts[key] = f
        return self._fonts[key]

    def text(self, s: str, pos, size=32, colour=TEXT, center=False, bold=False) -> pygame.Rect:
        surf = self.font(size, bold).render(s, True, colour)
        rect = surf.get_rect(center=pos) if center else surf.get_rect(topleft=pos)
        self.screen.blit(surf, rect)
        return rect

    def cell_rect(self, cell, inset: int = 0) -> pygame.Rect:
        x, y = cell
        return pygame.Rect(BOARD_X + x * CELL + inset, BOARD_Y + y * CELL + inset,
                           CELL - 2 * inset, CELL - 2 * inset)

    def dim(self, alpha: int = 170) -> None:
        self._overlay.fill((0, 0, 0, alpha))
        self.screen.blit(self._overlay, (0, 0))

    def button(self, rect: pygame.Rect, label: str, selected: bool) -> None:
        pygame.draw.rect(self.screen, BUTTON_SELECTED if selected else BUTTON, rect, border_radius=8)
        if selected:
            pygame.draw.rect(self.screen, ACCENT, rect, width=2, border_radius=8)
        self.text(label, rect.center, 34, TEXT, center=True)

    # -------------------------------------------------------------- screens

    def draw_menu(self, selected: int, difficulty: str, best: int, notice: str = "") -> None:
        self.screen.fill(BG)
        self.text("ULAR YANG MENGULAR", (WIDTH // 2, 150), 84, ACCENT, center=True, bold=True)
        self.text("the snake that snakes", (WIDTH // 2, 210), 32, MUTED, center=True)
        for i, (rect, label) in enumerate(zip(menu_rects(), MENU_ITEMS)):
            if label == "Difficulty":
                label = f"<  {difficulty}  >"
            self.button(rect, label, i == selected)
        self.text(f"Best (Endless): {best}", (WIDTH // 2, 620), 30, MUTED, center=True)
        self.text("Up/Down choose  ·  Left/Right difficulty  ·  Enter or Space select",
                  (WIDTH // 2, 680), 28, MUTED, center=True)
        if notice:
            self.text(notice, (WIDTH // 2, 730), 28, POWERUP_COLOURS[PowerUpType.SPEED], center=True)
        self.text(TITLE, (20, HEIGHT - 36), 24, MUTED)

    def draw_game(self, game: Game, difficulty: str, session_best: int, toast: str = "") -> None:
        self.screen.fill(BG)
        cfg = game.config
        board = pygame.Rect(BOARD_X, BOARD_Y, cfg.cols * CELL, cfg.rows * CELL)
        pygame.draw.rect(self.screen, BOARD_BG, board)
        for x in range(cfg.cols + 1):
            px = BOARD_X + x * CELL
            pygame.draw.line(self.screen, GRID, (px, board.top), (px, board.bottom))
        for y in range(cfg.rows + 1):
            py = BOARD_Y + y * CELL
            pygame.draw.line(self.screen, GRID, (board.left, py), (board.right, py))

        for cell in game.obstacles:
            r = self.cell_rect(cell, 1)
            pygame.draw.rect(self.screen, OBSTACLE, r, border_radius=3)
            pygame.draw.rect(self.screen, OBSTACLE_EDGE, r, width=2, border_radius=3)

        if game.food is not None:
            pygame.draw.circle(self.screen, FOOD, self.cell_rect(game.food).center, CELL // 2 - 2)

        if game.field_powerup is not None:
            self.powerup_tile(game.field_powerup.kind, self.cell_rect(game.field_powerup.cell, 1))

        n = len(game.snake.body)
        for i, cell in enumerate(reversed(game.snake.body)):
            idx = n - 1 - i  # 0 = head
            if idx == 0:
                colour = SNAKE_HEAD
            else:
                g = max(90, 220 - idx * 4)
                colour = (30, g, 60)
            pygame.draw.rect(self.screen, colour, self.cell_rect(cell, 1), border_radius=6)
        if game.shielded:
            pygame.draw.rect(self.screen, POWERUP_COLOURS[PowerUpType.SHIELD],
                             self.cell_rect(game.snake.head, -2), width=3, border_radius=8)

        pygame.draw.rect(self.screen, MUTED, board, width=2)
        self.text(TITLE, (BOARD_X, 18), 34, ACCENT, bold=True)
        if toast:
            self.text(toast, (board.centerx, 30), 34, POWERUP_COLOURS[PowerUpType.SPEED], center=True)
        self.draw_panel(game, difficulty, session_best, board)

    def powerup_tile(self, kind: PowerUpType, rect: pygame.Rect) -> None:
        pygame.draw.rect(self.screen, POWERUP_COLOURS[kind], rect, border_radius=5)
        self.text(kind.letter, rect.center, 26, (15, 15, 20), center=True, bold=True)

    def draw_panel(self, game: Game, difficulty: str, session_best: int, board: pygame.Rect) -> None:
        x = board.right + 20
        panel = pygame.Rect(x, BOARD_Y, PANEL_W, board.height)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=8)
        px, y = x + 18, BOARD_Y + 18

        self.text(f"Score: {game.score}", (px, y), 40, TEXT, bold=True)
        self.text(f"Best this session: {max(session_best, game.score)}", (px, y + 44), 26, MUTED)
        self.text(f"Length: {len(game.snake)}", (px, y + 72), 26, MUTED)
        self.text(f"Difficulty: {difficulty}", (px, y + 100), 26, MUTED)

        y += 150
        self.text("Power-up", (px, y), 30, TEXT, bold=True)
        if game.effect is not None:
            colour = POWERUP_COLOURS[game.effect.kind]
            self.text(game.effect.kind.label, (px, y + 34), 30, colour)
            bar = pygame.Rect(px, y + 66, PANEL_W - 36, 12)
            pygame.draw.rect(self.screen, BUTTON, bar, border_radius=6)
            frac = max(0.0, game.effect.remaining / game.effect.duration)
            pygame.draw.rect(self.screen, colour, (bar.x, bar.y, int(bar.w * frac), bar.h), border_radius=6)
            self.text(f"{max(0.0, game.effect.remaining):.1f}s", (px, y + 84), 24, MUTED)
        else:
            self.text("none", (px, y + 34), 28, MUTED)

        y += 130
        self.text("Legend", (px, y), 30, TEXT, bold=True)
        y += 36
        pygame.draw.circle(self.screen, FOOD, (px + 11, y + 11), 9)
        self.text("Food", (px + 34, y + 2), 24, TEXT)
        y += 30
        pygame.draw.rect(self.screen, OBSTACLE, (px, y, 22, 22), border_radius=3)
        self.text("Obstacle", (px + 34, y + 2), 24, TEXT)
        for kind in PowerUpType:
            y += 30
            self.powerup_tile(kind, pygame.Rect(px, y, 22, 22))
            self.text(kind.label, (px + 34, y + 2), 24, TEXT)

        y += 50
        self.text("Controls", (px, y), 30, TEXT, bold=True)
        for line in ("Arrows / WASD  move", "Space / P / Esc  pause"):
            y += 30
            self.text(line, (px, y), 24, MUTED)

    def draw_pause(self) -> None:
        self.dim()
        self.text("Paused", (WIDTH // 2, HEIGHT // 2 - 70), 72, TEXT, center=True, bold=True)
        self.text("Space or C  continue", (WIDTH // 2, HEIGHT // 2 + 5), 36, TEXT, center=True)
        self.text("Q or Esc  quit to menu (score not saved)", (WIDTH // 2, HEIGHT // 2 + 50), 32,
                  MUTED, center=True)

    def draw_game_over(self, game: Game, rank: int | None) -> None:
        self.dim(200)
        cx, cy = WIDTH // 2, HEIGHT // 2
        self.text("GAME OVER", (cx, cy - 140), 96, DANGER, center=True, bold=True)
        if game.death_cause is not None:
            self.text(DEATH_TEXT[game.death_cause], (cx, cy - 70), 34, MUTED, center=True)
        self.text(f"Score: {game.score}", (cx, cy - 20), 48, TEXT, center=True)
        if rank is not None:
            self.text(f"New high score! #{rank}", (cx, cy + 30), 38,
                      POWERUP_COLOURS[PowerUpType.SPEED], center=True)
        else:
            self.text("Try again!", (cx, cy + 30), 38, MUTED, center=True)
        self.text("Space or Enter  play again", (cx, cy + 100), 34, TEXT, center=True)
        self.text("Esc  main menu", (cx, cy + 142), 34, TEXT, center=True)

    def draw_high_scores(self, entries: list[dict], heading: str = "High Scores — Endless") -> None:
        self.screen.fill(BG)
        self.text(heading, (WIDTH // 2, 110), 64, ACCENT, center=True, bold=True)
        y = 210
        if not entries:
            self.text("No high scores yet!", (WIDTH // 2, y + 40), 38, MUTED, center=True)
        for i, e in enumerate(entries):
            ts = e.get("timestamp")
            date = time.strftime("%Y-%m-%d", time.localtime(ts)) if ts else "—"
            diff = e.get("difficulty") or ""
            self.text(f"{i + 1}.", (WIDTH // 2 - 300, y), 40, TEXT)
            self.text(f"{e['score']}", (WIDTH // 2 - 230, y), 40, TEXT, bold=True)
            self.text(diff, (WIDTH // 2 - 90, y + 6), 30, MUTED)
            self.text(date, (WIDTH // 2 + 90, y + 6), 30, MUTED)
            y += 60
        self.button(back_rect(), "Back", True)
        self.text("Esc, Enter or click Back", (WIDTH // 2, HEIGHT - 40), 26, MUTED, center=True)
