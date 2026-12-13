"""Game settings. Plain data only: no pygame here, so the logic can be tested headless."""

from __future__ import annotations

from dataclasses import dataclass, field

from ular import __version__

TITLE = f"Ular yang Mengular v{__version__.rsplit('.', 1)[0]}"

# Snake moves per second for each difficulty (same values as v1.3).
DIFFICULTY_TICKS: dict[str, int] = {"Easy": 8, "Medium": 12, "Hard": 16}
DIFFICULTIES: tuple[str, ...] = tuple(DIFFICULTY_TICKS)


@dataclass(frozen=True)
class GameConfig:
    # Board size in cells. v1.3 used 1100 x 800 px with 25 px cells = 44 x 32 cells.
    cols: int = 44
    rows: int = 32

    # Endless mode: random obstacles, kept clear of the snake's start.
    obstacle_count: int = 10
    safe_zone_ahead: int = 5  # free cells straight ahead of the head at the start
    safe_zone_radius: int = 2  # free cells around the head at the start

    # Power-ups
    powerup_chance: float = 0.10  # chance a power-up appears when food is eaten
    timed_effect_seconds: float = 5.0  # Speed, Slow, Double
    shield_seconds: float = 10.0  # Shield lasts until it saves you once, or this long
    shrink_segments: int = 3
    speed_boost: float = 1.5
    slow_motion: float = 0.5
    double_points: int = 2

    # Turns that can be queued between two moves (lets quick taps register, safely).
    max_queued_turns: int = 2

    difficulty_ticks: dict[str, int] = field(default_factory=lambda: dict(DIFFICULTY_TICKS))

    def ticks_per_second(self, difficulty: str) -> int:
        return self.difficulty_ticks[difficulty]
