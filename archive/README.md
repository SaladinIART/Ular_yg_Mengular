# Archive: how the game grew (v1.0 – v1.3)

These files are kept unchanged as a record of how the game was built step by step
with help from different AI models. They are not maintained: the current game is the
`ular/` package in the repo root (v2.0 and later).

Each file runs on its own with pygame-ce, e.g. `python archive/Ular_yang_Mengular.v1.3.py`.
Older versions write high-score files into the folder you launch them from.

## Game versions

| File | Added | What it is |
|---|---|---|
| `Ular_yang_Mengular.v1.0.py` | 2024-11-14 | First attempt: one script with functions, already trying power-ups, obstacles, a legend, flash effects and a pause menu. Crashed after several games. |
| `Ular_yang_Mengular.v1.1.py` | 2024-11-14 | Stripped-back rewrite while repairing the crashes: grid, food, movement, pause and a high-score file. |
| `Ular_yang_Mengular.v1.2.py` | 2025-01-06 | Fixed the "continue" after pause, streamlined the code and added a side panel with score and session high score. |
| `Ular_yang_Mengular.v1.3.py` | 2025-02-25 | Object-oriented rewrite: `Config`, `GameState`, `PowerUp` and `SnakeGame` classes, menu, difficulty levels, five power-ups, JSON high scores with dates. Obstacles and more power-ups added up to June 2025. Its known bugs are listed in `../PLAN.md` and fixed in v2.0. |

## Troubleshooting scripts

Added 2024-11-14, while v1.0 kept crashing. Each one pulls a single part of the game out
so it could be tested, and its error shown to an AI model, on its own.

| File | Part it isolates |
|---|---|
| `Troubleshoot_Init.py` | pygame start-up, window, clock and colours |
| `Troubleshoot_Drawing.py` | Drawing the grid |
| `Troubleshoot_GameLogic.py` | Spawning food and moving the snake |
| `Troubleshoot_HighScore.py` | Saving and showing high scores |
| `Troubleshoot_MainGameLoop.py` | The main game loop |
