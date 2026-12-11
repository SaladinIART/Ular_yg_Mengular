"""Tests for ular.logic: the game rules, run headless (no pygame)."""

from __future__ import annotations

import random
import subprocess
import sys

import pytest

from ular.config import GameConfig
from ular.logic import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    DeathCause,
    Event,
    FieldPowerUp,
    Game,
    PowerUpType,
)

CFG = GameConfig()
DT = 1 / 12  # one move at Medium speed


def make_game(start=(10, 10), body=(), food=(0, 0), walls=(), direction=RIGHT, **cfg) -> Game:
    """A game on an open board with a known snake and food position."""
    config = GameConfig(**cfg) if cfg else CFG
    g = Game(config, random.Random(0), walls=walls, start=start, start_direction=direction)
    g.snake.body.extend(body)
    g.food = food
    return g


def give(g: Game, kind: PowerUpType) -> list[Event]:
    """Put a power-up right in front of the head and move onto it."""
    head = g.snake.head
    g.field_powerup = FieldPowerUp((head[0] + g.snake.direction[0], head[1] + g.snake.direction[1]), kind)
    return g.step(DT)


# ------------------------------------------------------------------ package


def test_logic_does_not_import_pygame():
    code = "import sys, ular.logic, ular.config; print('pygame' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


# ----------------------------------------------------------------- movement


def test_snake_moves_one_cell_per_step():
    g = make_game()
    g.step(DT)
    assert g.snake.head == (11, 10)
    assert len(g.snake) == 1


def test_turn_changes_direction_on_next_step():
    g = make_game()
    assert g.turn(DOWN)
    g.step(DT)
    assert g.snake.head == (10, 11)


def test_tail_follows_head():
    g = make_game(body=[(9, 10), (8, 10)])
    g.step(DT)
    assert list(g.snake.body) == [(11, 10), (10, 10), (9, 10)]


# ----------------------------------------------------------------- no reverse (bug 4)


def test_direct_reverse_is_rejected():
    g = make_game(body=[(9, 10)])
    assert not g.turn(LEFT)
    g.step(DT)
    assert g.alive and g.snake.head == (11, 10)


def test_quick_double_tap_cannot_fold_snake_back():
    # v1.3 bug: UP then LEFT inside one tick reversed the snake into its body.
    g = make_game(body=[(9, 10), (8, 10)])
    assert g.turn(UP)
    assert g.turn(LEFT)  # valid against the queued UP, so it is kept for the next move
    g.step(DT)
    assert g.snake.head == (10, 9)
    g.step(DT)
    assert g.snake.head == (9, 9)
    assert g.alive


def test_reverse_of_queued_turn_is_rejected():
    g = make_game(body=[(9, 10)])
    assert g.turn(UP)
    assert not g.turn(DOWN)


def test_repeat_turn_is_ignored():
    g = make_game()
    assert not g.turn(RIGHT)


def test_turn_queue_is_capped():
    g = make_game(max_queued_turns=2)
    assert g.turn(UP)
    assert g.turn(LEFT)
    assert not g.turn(DOWN)


def test_length_one_snake_may_reverse():
    g = make_game()
    assert g.turn(LEFT)


# ------------------------------------------------------------------- growth


def test_eating_food_grows_and_scores():
    g = make_game(food=(11, 10))
    events = g.step(DT)
    assert Event.ATE_FOOD in events
    assert g.score == 1
    assert len(g.snake) == 2
    assert g.food is not None and g.food not in g.snake.body


def test_snake_keeps_growing_one_per_food():
    g = make_game(food=(11, 10))
    g.step(DT)
    g.food = (12, 10)
    g.step(DT)
    assert len(g.snake) == 3 and g.score == 2


# --------------------------------------------------------------- collisions


def test_hitting_wall_kills():
    g = make_game(start=(CFG.cols - 1, 5))
    events = g.step(DT)
    assert Event.DIED in events
    assert not g.alive and g.death_cause is DeathCause.WALL


@pytest.mark.parametrize(
    "start,direction",
    [((0, 5), LEFT), ((5, 0), UP), ((5, CFG.rows - 1), DOWN)],
)
def test_every_wall_kills(start, direction):
    g = make_game(start=start, direction=direction)
    g.step(DT)
    assert g.death_cause is DeathCause.WALL


def test_hitting_own_body_kills():
    # Head at (10,10) heading down into a body that loops round.
    body = [(10, 9), (11, 9), (11, 10), (11, 11), (10, 11), (9, 11)]
    g = make_game(body=body, direction=DOWN)
    g.step(DT)
    assert g.death_cause is DeathCause.SELF


def test_moving_into_the_tail_is_safe():
    # The tail moves away on the same step, so chasing it is allowed.
    body = [(10, 9), (11, 9), (11, 10)]
    g = make_game(body=body, direction=RIGHT)
    g.step(DT)
    assert g.alive and g.snake.head == (11, 10)


def test_moving_into_tail_while_eating_kills():
    # When the snake grows the tail stays put, so it blocks.
    body = [(10, 9), (11, 9), (11, 10)]
    g = make_game(body=body, direction=RIGHT, food=(11, 10))
    g.food = (11, 10)
    g.step(DT)
    assert g.death_cause is DeathCause.SELF


def test_hitting_obstacle_kills():
    g = make_game(walls=[(11, 10)])
    g.step(DT)
    assert g.death_cause is DeathCause.OBSTACLE


def test_dead_game_does_not_move():
    g = make_game(start=(CFG.cols - 1, 5))
    g.step(DT)
    head = g.snake.head
    assert g.step(DT) == []
    assert g.snake.head == head
    assert not g.turn(UP)


def test_reset_starts_a_fresh_game():
    g = make_game(start=(CFG.cols - 1, 5))
    g.step(DT)
    g.reset()
    assert g.alive and g.score == 0 and len(g.snake) == 1 and g.effect is None


# ---------------------------------------------------------------- power-ups


@pytest.mark.parametrize(
    "kind,multiplier",
    [(PowerUpType.SPEED, CFG.speed_boost), (PowerUpType.SLOW, CFG.slow_motion)],
)
def test_speed_effects_change_speed_then_expire(kind, multiplier):
    g = make_game(start=(2, 10))
    events = give(g, kind)
    assert Event.POWERUP_COLLECTED in events
    assert g.speed_multiplier == multiplier
    g.step(CFG.timed_effect_seconds - 0.5)
    assert g.speed_multiplier == multiplier
    events = g.step(1.0)
    assert Event.EFFECT_ENDED in events
    assert g.effect is None and g.speed_multiplier == 1.0


def test_double_points_doubles_then_expires():
    g = make_game(start=(2, 10))
    give(g, PowerUpType.DOUBLE)
    g.food = (4, 10)
    g.step(DT)
    assert g.score == 2
    g.step(CFG.timed_effect_seconds)
    assert g.points_per_food == 1


def test_effect_expires_even_after_new_powerup_spawns():
    # v1.3 bug 1: a new power-up appearing on the board replaced the running one,
    # so the old effect never wore off.
    g = make_game(start=(2, 10), powerup_chance=1.0)
    give(g, PowerUpType.SPEED)
    g.food = (4, 10)
    events = g.step(DT)
    assert Event.POWERUP_SPAWNED in events and g.field_powerup is not None
    g.step(CFG.timed_effect_seconds)
    assert g.effect is None and g.speed_multiplier == 1.0


def test_effect_timer_only_counts_game_time():
    # Not stepping (paused) must not use up the effect.
    g = make_game(start=(2, 10))
    give(g, PowerUpType.SPEED)
    assert g.effect.remaining == pytest.approx(CFG.timed_effect_seconds)  # full time on pick-up
    # ... any amount of paused wall-clock time passes, no steps ...
    assert g.effect.remaining == pytest.approx(CFG.timed_effect_seconds)
    g.step(1.0)
    assert g.effect.remaining == pytest.approx(CFG.timed_effect_seconds - 1.0)


def test_shield_saves_once_from_wall_and_wraps():
    g = make_game(start=(CFG.cols - 2, 5))
    give(g, PowerUpType.SHIELD)
    events = g.step(DT)
    assert g.alive and Event.SHIELD_USED in events
    assert g.snake.head == (0, 5)
    assert g.effect is None


def test_shield_saves_from_obstacle():
    g = make_game(start=(2, 10), walls=[(4, 10)])
    give(g, PowerUpType.SHIELD)
    events = g.step(DT)
    assert g.alive and Event.SHIELD_USED in events and not g.shielded


def test_shield_saves_from_self():
    body = [(10, 9), (11, 9), (11, 10), (11, 11), (10, 11), (9, 11), (9, 12)]
    g = make_game(start=(10, 10), body=body, direction=DOWN)
    g.effect = None
    g._apply_powerup(PowerUpType.SHIELD)
    events = g.step(DT)
    assert g.alive and Event.SHIELD_USED in events


def test_second_hit_after_shield_kills():
    g = make_game(start=(2, 10), walls=[(4, 10), (5, 10)])
    give(g, PowerUpType.SHIELD)
    g.step(DT)
    g.step(DT)
    assert g.death_cause is DeathCause.OBSTACLE


def test_unused_shield_expires():
    g = make_game(start=(2, 10))
    give(g, PowerUpType.SHIELD)
    g.step(CFG.shield_seconds - 1)
    assert g.shielded
    g.step(2)
    assert not g.shielded


def test_shrink_is_instant_and_keeps_head():
    body = [(1, 10), (0, 10)]
    g = make_game(start=(2, 10), body=body)
    give(g, PowerUpType.SHRINK)
    assert len(g.snake) == 1
    assert g.effect is None


def test_shrink_removes_set_number_of_segments():
    body = [(x, 10) for x in range(9, 1, -1)]  # 8 segments behind the head
    g = make_game(start=(10, 10), body=body)
    give(g, PowerUpType.SHRINK)
    assert len(g.snake) == 9 - CFG.shrink_segments


def test_new_pickup_ends_old_effect():
    g = make_game(start=(2, 10))
    give(g, PowerUpType.DOUBLE)
    give(g, PowerUpType.SLOW)
    assert g.effect.kind is PowerUpType.SLOW
    assert g.points_per_food == 1


def test_powerup_only_spawns_when_board_has_none():
    g = make_game(start=(2, 10), powerup_chance=1.0)
    g.field_powerup = FieldPowerUp((30, 30), PowerUpType.SPEED)
    g.food = (3, 10)
    events = g.step(DT)
    assert Event.POWERUP_SPAWNED not in events
    assert g.field_powerup.cell == (30, 30)


def test_powerup_types_have_unique_letters():
    letters = [k.letter for k in PowerUpType]
    assert len(set(letters)) == len(letters)


# ------------------------------------------------------- safe spawns (bugs 2, 3)


@pytest.mark.parametrize("seed", range(50))
def test_random_obstacles_keep_safe_zone_clear(seed):
    g = Game(CFG, random.Random(seed))
    assert len(g.obstacles) == CFG.obstacle_count
    assert not g.obstacles & g.safe_zone()
    head = g.snake.head
    for k in range(1, CFG.safe_zone_ahead + 1):
        assert (head[0] + k, head[1]) not in g.obstacles


@pytest.mark.parametrize("seed", range(30))
def test_spawns_never_land_on_obstacles_or_snake(seed):
    rng = random.Random(seed)
    g = Game(GameConfig(powerup_chance=0.5, obstacle_count=40), random.Random(seed + 100))
    for _ in range(1500):
        if not g.alive:
            g.reset()
        if rng.random() < 0.3:
            g.turn(rng.choice([UP, DOWN, LEFT, RIGHT]))
        g.step(DT)
        assert g.food is None or (g.food not in g.obstacles and g.food not in g.snake.body)
        if g.field_powerup is not None:
            cell = g.field_powerup.cell
            assert cell not in g.obstacles and cell != g.food


def test_food_spawn_avoids_obstacles_on_crowded_board():
    # Leave exactly one free cell: food must go there.
    cfg = GameConfig(cols=4, rows=4, obstacle_count=0)
    walls = [(x, y) for x in range(4) for y in range(4) if (x, y) not in {(0, 0), (3, 3)}]
    g = Game(cfg, random.Random(1), walls=walls, start=(0, 0))
    assert g.food == (3, 3)


def test_full_board_gives_no_food():
    cfg = GameConfig(cols=2, rows=1, obstacle_count=0)
    g = Game(cfg, random.Random(1), walls=[(1, 0)], start=(0, 0))
    assert g.food is None
