"""The game app: screens, input and timing. Game rules live in ``ular.logic``.

The window always runs at a fixed 60 frames per second, so menus and keys stay
responsive. The snake moves on its own timer, ``1 / (moves per second x speed effect)``,
so power-ups change only the snake's speed, never the menu's (v1.3 bug).
"""

from __future__ import annotations

import random
from enum import Enum, auto

import pygame

from ular.config import DIFFICULTIES, TITLE, GameConfig
from ular.logic import DOWN, LEFT, RIGHT, UP, Event, Game
from ular.render import HEIGHT, MENU_ITEMS, WIDTH, Renderer, back_rect, menu_rects
from ular.scores import ScoreBoard

FPS = 60
MAX_MOVES_PER_FRAME = 3  # catch-up limit after a slow frame
MODE = "endless"  # Campaign arrives in v2.1

KEY_DIRECTIONS = {
    pygame.K_UP: UP, pygame.K_w: UP,
    pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT, pygame.K_a: LEFT,
    pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
}

TOASTS = {
    Event.SHIELD_USED: "Shield saved you!",
    Event.EFFECT_ENDED: "Power-up ended",
}


class Screen(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    HIGH_SCORES = auto()


class App:
    def __init__(self, screen: pygame.Surface | None = None, scores: ScoreBoard | None = None,
                 config: GameConfig | None = None, rng: random.Random | None = None):
        if screen is None:
            screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.renderer = Renderer(screen)
        self.scores = scores or ScoreBoard()
        self.config = config or GameConfig()
        self.rng = rng or random.Random()
        self.screen = Screen.MENU
        self.difficulty = "Medium"
        self.menu_index = 0
        self.game: Game | None = None
        self.session_best = 0
        self.last_rank: int | None = None
        self.move_timer = 0.0
        self.toast = ""
        self.toast_time = 0.0
        self.running = True
        self.notice = (f"Imported {self.scores.imported} old v1 high score(s)."
                       if self.scores.imported else "")

    # ----------------------------------------------------------------- main loop

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            dt = clock.tick(FPS) / 1000
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
            pygame.display.flip()

    # ---------------------------------------------------------------- game flow

    def new_game(self) -> None:
        self.game = Game(self.config, self.rng)
        self.move_timer = 0.0
        self.toast = ""
        self.last_rank = None
        self.screen = Screen.PLAYING

    def move_interval(self) -> float:
        assert self.game is not None
        return 1.0 / (self.config.ticks_per_second(self.difficulty) * self.game.speed_multiplier)

    def update(self, dt: float) -> None:
        if self.toast_time > 0:
            self.toast_time -= dt
            if self.toast_time <= 0:
                self.toast = ""
        if self.screen is not Screen.PLAYING or self.game is None:
            return
        self.move_timer += dt
        moves = 0
        while self.move_timer >= self.move_interval() and moves < MAX_MOVES_PER_FRAME:
            interval = self.move_interval()
            self.move_timer -= interval
            moves += 1
            events = self.game.step(interval)
            self.session_best = max(self.session_best, self.game.score)
            for ev in events:
                if ev in TOASTS:
                    self.show_toast(TOASTS[ev])
            if Event.POWERUP_COLLECTED in events:
                eff = self.game.effect
                self.show_toast(f"{eff.kind.label}!" if eff else "Shrink!")
            if Event.DIED in events:
                self.finish_game()
                return
        if moves == MAX_MOVES_PER_FRAME:
            self.move_timer = 0.0  # drop the backlog rather than lurch forward

    def finish_game(self) -> None:
        assert self.game is not None
        self.last_rank = self.scores.add(MODE, self.game.score, difficulty=self.difficulty)
        self.screen = Screen.GAME_OVER

    def show_toast(self, text: str, seconds: float = 1.5) -> None:
        self.toast, self.toast_time = text, seconds

    def change_difficulty(self, step: int) -> None:
        i = DIFFICULTIES.index(self.difficulty)
        self.difficulty = DIFFICULTIES[(i + step) % len(DIFFICULTIES)]

    # -------------------------------------------------------------------- input

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        handler = {
            Screen.MENU: self._menu_input,
            Screen.PLAYING: self._play_input,
            Screen.PAUSED: self._pause_input,
            Screen.GAME_OVER: self._game_over_input,
            Screen.HIGH_SCORES: self._scores_input,
        }[self.screen]
        handler(event)

    def _activate_menu(self, index: int) -> None:
        item = MENU_ITEMS[index]
        if item == "Start Game":
            self.new_game()
        elif item == "Difficulty":
            self.change_difficulty(1)
        elif item == "High Scores":
            self.screen = Screen.HIGH_SCORES
        elif item == "Quit":
            self.running = False

    def _menu_input(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.menu_index = (self.menu_index - 1) % len(MENU_ITEMS)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.menu_index = (self.menu_index + 1) % len(MENU_ITEMS)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.change_difficulty(-1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.change_difficulty(1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self._activate_menu(self.menu_index)
            elif event.key == pygame.K_ESCAPE:
                self.running = False
        elif event.type == pygame.MOUSEMOTION:
            for i, rect in enumerate(menu_rects()):
                if rect.collidepoint(event.pos):
                    self.menu_index = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(menu_rects()):
                if rect.collidepoint(event.pos):
                    self.menu_index = i
                    self._activate_menu(i)

    def _play_input(self, event) -> None:
        if event.type != pygame.KEYDOWN or self.game is None:
            return
        if event.key in KEY_DIRECTIONS:
            self.game.turn(KEY_DIRECTIONS[event.key])
        elif event.key in (pygame.K_SPACE, pygame.K_p, pygame.K_ESCAPE):
            self.screen = Screen.PAUSED

    def _pause_input(self, event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_SPACE, pygame.K_c, pygame.K_p):
            self.screen = Screen.PLAYING
        elif event.key in (pygame.K_q, pygame.K_ESCAPE):
            self.screen = Screen.MENU

    def _game_over_input(self, event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            self.new_game()
        elif event.key == pygame.K_ESCAPE:
            self.screen = Screen.MENU

    def _scores_input(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.screen = Screen.MENU
        elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
              and back_rect().collidepoint(event.pos)):
            self.screen = Screen.MENU

    # --------------------------------------------------------------------- draw

    def draw(self) -> None:
        r = self.renderer
        if self.screen is Screen.MENU:
            r.draw_menu(self.menu_index, self.difficulty, self.scores.best(MODE), self.notice)
        elif self.screen is Screen.HIGH_SCORES:
            r.draw_high_scores(self.scores.top(MODE))
        elif self.game is not None:
            r.draw_game(self.game, self.difficulty, self.session_best, self.toast)
            if self.screen is Screen.PAUSED:
                r.draw_pause()
            elif self.screen is Screen.GAME_OVER:
                r.draw_game_over(self.game, self.last_rank)
