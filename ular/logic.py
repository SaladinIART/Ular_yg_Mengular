"""Game rules for Ular yang Mengular. Pure Python: no pygame, no clock, no screen.

The app calls ``Game.step(dt)`` once per snake move and draws whatever state results.
Everything runs on grid cells ``(col, row)``; the renderer turns cells into pixels.

Fixes against v1.3 (see PLAN.md, "v1.3 bugs"):
  1. Effects run on their own timer (``Game.effect``), separate from the power-up lying
     on the board (``Game.field_powerup``), so an effect can no longer get stuck on.
  2. Food and power-ups only spawn on free cells (never on obstacles).
  3. Random obstacles keep a safe zone clear in front of and around the start.
  4. Turns are queued and checked against the last queued direction, so two quick key
     presses in one tick can no longer reverse the snake into itself.
  5. Shrink is instant (no timer). Each power-up type is its own ``PowerUpType``.
  Timers count game time (``dt``), so they also stop while the game is paused.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterable

from ular.config import GameConfig

Cell = tuple[int, int]
Direction = tuple[int, int]

UP: Direction = (0, -1)
DOWN: Direction = (0, 1)
LEFT: Direction = (-1, 0)
RIGHT: Direction = (1, 0)


def _opposite(d: Direction) -> Direction:
    return (-d[0], -d[1])


class PowerUpType(Enum):
    SPEED = ("Speed Boost", "S")
    DOUBLE = ("Double Points", "D")
    SHIELD = ("Shield", "H")
    SLOW = ("Slow Motion", "M")
    SHRINK = ("Shrink Snake", "-")

    def __init__(self, label: str, letter: str) -> None:
        self.label = label
        self.letter = letter

    @property
    def is_instant(self) -> bool:
        return self is PowerUpType.SHRINK


class Event(Enum):
    """What happened during a step, for the app to react to (sounds, flashes, scores)."""

    ATE_FOOD = auto()
    POWERUP_SPAWNED = auto()
    POWERUP_COLLECTED = auto()
    EFFECT_ENDED = auto()
    SHIELD_USED = auto()
    DIED = auto()


class DeathCause(Enum):
    WALL = "wall"
    SELF = "self"
    OBSTACLE = "obstacle"


@dataclass
class FieldPowerUp:
    """A power-up lying on the board, waiting to be picked up."""

    cell: Cell
    kind: PowerUpType


@dataclass
class Effect:
    """The one power-up effect currently running on the snake."""

    kind: PowerUpType
    remaining: float  # seconds of game time left
    duration: float


class Snake:
    def __init__(self, start: Cell, direction: Direction = RIGHT, max_queued_turns: int = 2):
        self.body: deque[Cell] = deque([start])
        self.direction: Direction = direction
        self._turns: deque[Direction] = deque()
        self._max_turns = max_queued_turns

    @property
    def head(self) -> Cell:
        return self.body[0]

    def __len__(self) -> int:
        return len(self.body)

    def queue_turn(self, d: Direction) -> bool:
        """Queue a turn. Rejects reversing and repeats, judged against the last queued
        direction (not the current one), so fast taps can't fold the snake back."""
        last = self._turns[-1] if self._turns else self.direction
        if d == last or (d == _opposite(last) and len(self.body) > 1):
            return False
        if len(self._turns) >= self._max_turns:
            return False
        self._turns.append(d)
        return True

    def next_head(self) -> Cell:
        """Take the next queued turn, if any, and return where the head moves to."""
        if self._turns:
            self.direction = self._turns.popleft()
        return (self.head[0] + self.direction[0], self.head[1] + self.direction[1])

    def shrink(self, n: int) -> int:
        """Remove up to ``n`` tail segments, always keeping the head. Returns how many."""
        removed = 0
        while removed < n and len(self.body) > 1:
            self.body.pop()
            removed += 1
        return removed


class Game:
    """One game of snake on a ``cols x rows`` board.

    ``walls`` are fixed obstacles (from a level map, v2.1). When ``walls`` is None,
    ``config.obstacle_count`` random obstacles are placed (Endless mode).
    """

    def __init__(
        self,
        config: GameConfig | None = None,
        rng: random.Random | None = None,
        walls: Iterable[Cell] | None = None,
        start: Cell | None = None,
        start_direction: Direction = RIGHT,
    ) -> None:
        self.config = config or GameConfig()
        self.rng = rng or random.Random()
        self._fixed_walls = None if walls is None else frozenset(walls)
        self._start = start or (self.config.cols // 2, self.config.rows // 2)
        self._start_direction = start_direction
        self.reset()

    # ----------------------------------------------------------------- setup

    def reset(self) -> None:
        c = self.config
        self.snake = Snake(self._start, self._start_direction, c.max_queued_turns)
        self.score = 0
        self.alive = True
        self.death_cause: DeathCause | None = None
        self.effect: Effect | None = None
        self.field_powerup: FieldPowerUp | None = None
        self.food: Cell | None = None
        self.obstacles: set[Cell] = set()
        if self._fixed_walls is not None:
            self.obstacles = set(self._fixed_walls)
        else:
            self.obstacles = self._random_obstacles(c.obstacle_count)
        self.food = self._random_free_cell()

    def in_bounds(self, cell: Cell) -> bool:
        return 0 <= cell[0] < self.config.cols and 0 <= cell[1] < self.config.rows

    def safe_zone(self) -> set[Cell]:
        """Cells kept clear of random obstacles: around the head and a strip ahead of it."""
        c = self.config
        hx, hy = self._start
        dx, dy = self._start_direction
        px, py = dy, dx  # perpendicular to the start direction
        zone = {
            (hx + i, hy + j)
            for i in range(-c.safe_zone_radius, c.safe_zone_radius + 1)
            for j in range(-c.safe_zone_radius, c.safe_zone_radius + 1)
        }
        for k in range(1, c.safe_zone_ahead + 1):
            for side in (-1, 0, 1):
                zone.add((hx + dx * k + px * side, hy + dy * k + py * side))
        return zone

    def occupied(self) -> set[Cell]:
        cells = set(self.snake.body) | self.obstacles
        if self.food is not None:
            cells.add(self.food)
        if self.field_powerup is not None:
            cells.add(self.field_powerup.cell)
        return cells

    def _free_cells(self, extra_blocked: set[Cell] | None = None) -> list[Cell]:
        blocked = self.occupied() | (extra_blocked or set())
        return [
            (x, y)
            for y in range(self.config.rows)
            for x in range(self.config.cols)
            if (x, y) not in blocked
        ]

    def _random_free_cell(self, extra_blocked: set[Cell] | None = None) -> Cell | None:
        free = self._free_cells(extra_blocked)
        return self.rng.choice(free) if free else None

    def _random_obstacles(self, count: int) -> set[Cell]:
        free = self._free_cells(extra_blocked=self.safe_zone())
        count = min(count, len(free))
        return set(self.rng.sample(free, count))

    # ----------------------------------------------------------------- input

    def turn(self, d: Direction) -> bool:
        return self.alive and self.snake.queue_turn(d)

    # ------------------------------------------------------------- read-outs

    @property
    def speed_multiplier(self) -> float:
        if self.effect is None:
            return 1.0
        if self.effect.kind is PowerUpType.SPEED:
            return self.config.speed_boost
        if self.effect.kind is PowerUpType.SLOW:
            return self.config.slow_motion
        return 1.0

    @property
    def points_per_food(self) -> int:
        if self.effect is not None and self.effect.kind is PowerUpType.DOUBLE:
            return self.config.double_points
        return 1

    @property
    def shielded(self) -> bool:
        return self.effect is not None and self.effect.kind is PowerUpType.SHIELD

    # ------------------------------------------------------------------ step

    def step(self, dt: float) -> list[Event]:
        """Advance effect timers by ``dt`` seconds of game time, then move once."""
        if not self.alive:
            return []
        events: list[Event] = []

        if self.effect is not None:
            self.effect.remaining -= dt
            if self.effect.remaining <= 0:
                self.effect = None
                events.append(Event.EFFECT_ENDED)

        head = self.snake.next_head()

        if not self.in_bounds(head):
            if not self._use_shield(events):
                return self._die(DeathCause.WALL, events)
            head = (head[0] % self.config.cols, head[1] % self.config.rows)

        grow = head == self.food
        # The tail moves out of the way this step unless the snake grows.
        body = list(self.snake.body)
        blocking_body = body if grow else body[:-1]
        if head in blocking_body:
            if not self._use_shield(events):
                return self._die(DeathCause.SELF, events)
        elif head in self.obstacles:
            if not self._use_shield(events):
                return self._die(DeathCause.OBSTACLE, events)

        self.snake.body.appendleft(head)
        if grow:
            self.score += self.points_per_food
            events.append(Event.ATE_FOOD)
            self.food = None
            self.food = self._random_free_cell()
            if self.field_powerup is None and self.rng.random() < self.config.powerup_chance:
                self._spawn_powerup(events)
        else:
            self.snake.body.pop()

        if self.field_powerup is not None and head == self.field_powerup.cell:
            kind = self.field_powerup.kind
            self.field_powerup = None
            self._apply_powerup(kind)
            events.append(Event.POWERUP_COLLECTED)

        return events

    # ------------------------------------------------------------- power-ups

    def _spawn_powerup(self, events: list[Event]) -> None:
        cell = self._random_free_cell()
        if cell is None:
            return
        self.field_powerup = FieldPowerUp(cell, self.rng.choice(list(PowerUpType)))
        events.append(Event.POWERUP_SPAWNED)

    def _apply_powerup(self, kind: PowerUpType) -> None:
        """Start ``kind``. A new pick-up always ends the old effect first."""
        self.effect = None
        if kind is PowerUpType.SHRINK:
            self.snake.shrink(self.config.shrink_segments)
            return
        seconds = (
            self.config.shield_seconds
            if kind is PowerUpType.SHIELD
            else self.config.timed_effect_seconds
        )
        self.effect = Effect(kind, seconds, seconds)

    def _use_shield(self, events: list[Event]) -> bool:
        """If shielded, spend the shield to survive this hit."""
        if not self.shielded:
            return False
        self.effect = None
        events.append(Event.SHIELD_USED)
        return True

    def _die(self, cause: DeathCause, events: list[Event]) -> list[Event]:
        self.alive = False
        self.death_cause = cause
        events.append(Event.DIED)
        return events
