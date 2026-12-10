# Ular yang Mengular

*Ular yang mengular* is Malay for "the snake that snakes": a snake that winds its way
along. It's a Python snake game that keeps evolving, and a testbed for building software
step by step with help from different AI models.

**Current version: 2.0** (see [CHANGELOG.md](CHANGELOG.md)).

## Features

- **Classic snake:** eat food to grow; avoid the walls, your own body and the obstacles.
- **Three difficulty levels:** Easy, Medium and Hard set how fast the snake moves.
- **Five power-ups**, each with its own colour and letter. Only one effect runs at a time;
  picking up a new one ends the old one.

  | Tile | Power-up | Effect |
  |---|---|---|
  | **S** yellow | Speed Boost | Snake moves 1.5× faster for 5 s |
  | **D** magenta | Double Points | 2 points per food for 5 s |
  | **H** cyan | Shield | Saves you from one hit (wall, obstacle or your own body) within 10 s. Through a wall, you come out the other side |
  | **M** blue | Slow Motion | Snake moves at half speed for 5 s |
  | **−** orange | Shrink Snake | Instantly removes 3 tail segments |

- **Random obstacles** that never spawn right in front of the snake.
- **High scores:** top 5 with date and difficulty, saved in your home folder.

## Install and run

Needs Python 3.10 or newer.

```bash
git clone https://github.com/SaladinIART/Ular_yg_Mengular.git
cd Ular_yg_Mengular
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m ular
```

The game uses [pygame-ce](https://pyga.me/), the community edition of pygame. Don't
install classic `pygame` in the same environment: both use `import pygame`.

## Controls

| Key | Action |
|---|---|
| Arrow keys or WASD | Move (in the menu: choose, and Left/Right changes difficulty) |
| Enter or Space | Select in menus, play again after game over |
| Space, P or Esc | Pause |
| C or Space | Continue from pause |
| Q or Esc (paused) | Quit to menu (that game's score isn't saved) |

## High scores

Scores are saved in `~/.ular_yg_mengular/high_scores.json` (set `ULAR_HOME` to use
another folder). The first time v2.0 runs, it imports scores from v1.x
`high_scores.json` / `high_scores.txt` files in the folder you launch it from.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The game rules have no pygame code, so most tests run without a window. One off-screen
smoke test drives the real app through every screen.

## Project layout

```
ular/
  config.py    settings: board size, speeds, power-up timings
  logic.py     game rules: snake, food, power-ups, collisions (no pygame)
  render.py    drawing
  app.py       screens, input and timing
  scores.py    high-score file
  __main__.py  entry point: python -m ular
tests/         pytest suite
archive/       v1.0 to v1.3 and the troubleshooting scripts, kept as history
PLAN.md        the v2.x development plan
```

## How it was built

Versions 1.0 to 1.3 were built step by step with help from several AI models, and the
troubleshooting scripts isolate single parts of the game so each error could be studied
on its own. They're kept unchanged in [archive/](archive/README.md). Version 2.0
rebuilt the game as a package with tests and fixed the v1.3 bugs.

## Coming next

- **v2.1:** Campaign mode with hand-made levels, plus Endless mode
- **v2.2:** an AI rival snake that hunts food using A* pathfinding

## License

MIT. See [LICENSE](LICENSE).
