"""Off-screen smoke test: drive the real app through every screen with scripted keys.

Uses SDL's dummy video driver, so it runs without a display (CI included).
"""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import random  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from ular.app import App, Screen  # noqa: E402
from ular.logic import FieldPowerUp, PowerUpType  # noqa: E402
from ular.render import HEIGHT, WIDTH, menu_rects  # noqa: E402
from ular.scores import ScoreBoard  # noqa: E402

FRAME = 1 / 60


@pytest.fixture
def app(tmp_path):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    a = App(screen=screen, scores=ScoreBoard(home=tmp_path, legacy_dirs=[]), rng=random.Random(4))
    yield a
    pygame.quit()


def key(app: App, k: int) -> None:
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0))


def frames(app: App, n: int) -> None:
    for _ in range(n):
        app.update(FRAME)
        app.draw()


def test_menu_navigation_and_high_scores(app):
    frames(app, 2)
    key(app, pygame.K_RIGHT)
    assert app.difficulty == "Hard"
    key(app, pygame.K_LEFT)
    assert app.difficulty == "Medium"
    key(app, pygame.K_DOWN)
    key(app, pygame.K_DOWN)
    key(app, pygame.K_RETURN)
    assert app.screen is Screen.HIGH_SCORES
    frames(app, 1)
    key(app, pygame.K_ESCAPE)
    assert app.screen is Screen.MENU


def test_mouse_click_starts_game(app):
    pos = menu_rects()[0].center
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert app.screen is Screen.PLAYING


def test_full_game_cycle_saves_score(app):
    key(app, pygame.K_RETURN)
    assert app.screen is Screen.PLAYING
    game = app.game
    game.food = (game.snake.head[0] + 2, game.snake.head[1])
    h = game.snake.head
    game.field_powerup = FieldPowerUp((h[0] + 1, h[1]), PowerUpType.SPEED)
    frames(app, 30)  # 0.5 s at Medium = 6 moves
    assert game.score == 1
    assert app.session_best == 1
    assert app.toast  # power-up message shown

    # Pause freezes the snake and the effect timer.
    key(app, pygame.K_SPACE)
    assert app.screen is Screen.PAUSED
    head, remaining = game.snake.head, game.effect.remaining
    frames(app, 120)
    assert game.snake.head == head and game.effect.remaining == remaining
    key(app, pygame.K_c)
    assert app.screen is Screen.PLAYING

    # Run until the snake hits the right wall.
    frames(app, 60 * 10)
    assert app.screen is Screen.GAME_OVER
    assert app.last_rank == 1
    assert app.scores.best("endless") == 1

    key(app, pygame.K_SPACE)
    assert app.screen is Screen.PLAYING and app.game.score == 0
    key(app, pygame.K_ESCAPE)
    key(app, pygame.K_q)
    assert app.screen is Screen.MENU


def test_quit_event_stops_app(app):
    app.handle_event(pygame.event.Event(pygame.QUIT))
    assert not app.running
