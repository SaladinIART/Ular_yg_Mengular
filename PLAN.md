# Ular yg Mengular — v2.x update plan

Agreed with the owner on 2026-12-10 (13 design questions). One checkpoint (CP) per run:
finish a CP, report against its acceptance criteria, then wait for approval before the next.
Nothing is pushed to GitHub without the owner's yes.

## Decisions

| # | Topic | Decision |
|---|---|---|
| 1 | Old files | v1.0–v1.3 and `Troubleshoot_*.py` move to `archive/` unchanged, with a note per file |
| 2 | Version | Restructure + bug fixes = **v2.0**; levels = v2.1; AI rival = v2.2; each tagged |
| 3 | Code split | `ular/` package: `config.py`, `logic.py` (no pygame), `render.py`, `app.py`, `__main__.py`; run `python -m ular`; logic tested with pytest |
| 4 | Power-ups | One effect at a time; a new pick-up ends the old one cleanly. Speed / Slow / Double last 5 s. Shield lasts until it saves you once, or 10 s. Shrink is instant. Each type has its own colour and letter |
| 5 | New features | Levels (v2.1) and AI rival (v2.2). No skins, sounds or online features for now |
| 6 | AI rival | Optional "vs AI" toggle. A* to food, avoids walls, obstacles and both snakes. Player hits AI body = player dies; AI hits player = AI respawns. Strength follows difficulty. AI never uses power-ups |
| 7 | Levels | Campaign: ~6 text maps (`#` wall, `S` start, header with target score). On target: "Level N" screen, snake reset to length 1, score kept, speed up a little; loops at higher speed after the last level. High score records the level reached |
| 8 | Modes | Menu: Campaign or Endless (v1.3-style random obstacles + 5-cell safe zone ahead of the head). "vs AI" works in both. One high-score list per mode |
| 9 | Location | Work in `D:\Dev\games\Ular_yg_Mengular`. The OneDrive clone is left untouched |
| 10 | Git flow | Branch + PR per release (v2.0, v2.1, v2.2, polish). Owner merges. Commit locally per CP, push only on a yes |
| 11 | Dependency | `pygame-ce>=2.5`; dev: `pytest`. Venv at `D:\Tools\venvs\ular`. Python 3.10+ |
| 12 | Polish | Auto-recorded GIF + screenshots, README rewrite, CHANGELOG, GitHub Actions CI + badge, GitHub About/topics (separate yes) |
| 13 | High scores | Save to `~/.ular_yg_mengular/high_scores.json` (Campaign + Endless lists); untrack the repo score files; import old v1.3 scores into Endless on first run |

## v1.3 bugs to fix in v2.0

1. Power-up effects can stick forever: the active power-up is replaced/cleared (new spawn or `None`) before its timer runs out, so Speed / Slow / Double never wear off.
2. Food and power-ups can spawn on an obstacle (eating them kills you).
3. Random obstacles can spawn right in front of the snake's head at the start.
4. Two quick key presses in one tick reverse the snake into itself.
5. Shrink shows a useless 5 s timer; Double Points is the same purple as obstacles; Shield, Slow and Shrink are all the same blue.
6. Smaller: side-panel "High" only updates at game over; score file written to the launch folder; title says v2.0 in v1.3; fonts rebuilt every frame; speed multiplier also applies to the menu.

## Setup

```powershell
D:\Tools\venvs\ular\Scripts\python.exe -m pip install -r requirements-dev.txt
D:\Tools\venvs\ular\Scripts\python.exe archive\Ular_yang_Mengular.v1.3.py   # until CP-5
D:\Tools\venvs\ular\Scripts\python.exe -m ular                       # play (CP-5)
D:\Tools\venvs\ular\Scripts\python.exe -m pytest                     # 132 tests (logic, scores, smoke)
```

## Checkpoints

### CP-1: Fresh clone and setup
- Goal: Working copy on D: ready to build in.
- Acceptance criteria:
  - Clone at `D:\Dev\games\Ular_yg_Mengular` on branch `v2.0-restructure`
  - Venv at `D:\Tools\venvs\ular` with pygame-ce and pytest
  - `requirements.txt`, `requirements-dev.txt`, `.gitignore` added
  - This plan saved as `PLAN.md`; repo added to `D:\Dev\REPOS.md`
  - v1.3 still runs from the new clone
- Recommended model: sonnet-5-5 low
- Token estimate: ~30k
- Status: done
- Model used: opus-5-5 (low effort)

### CP-2: Archive the old files
- Goal: Clear the root without losing the AI-evolution history.
- Acceptance criteria:
  - v1.0–v1.3 and `Troubleshoot_*.py` moved to `archive/` with `git mv`
  - `archive/README.md` with one line per file
  - `high_scores.json` / `high_scores.txt` removed from git (already in `.gitignore`)
- Recommended model: haiku-5-5
- Token estimate: ~20k
- Status: done
- Model used: opus-5-5 (low effort)

### CP-3: Pure game logic
- Goal: Rebuild the rules as plain Python with every bug above fixed.
- Acceptance criteria:
  - `ular/config.py` and `ular/logic.py`, no pygame import
  - Grid coordinates; queued direction input (bug 4)
  - Safe spawning for food, power-ups and obstacles (bugs 2, 3)
  - New power-up rules (bugs 1, 5)
- Recommended model: opus-5-5 medium
- Token estimate: ~80k
- Status: done
- Model used: opus-5-5 (low effort)

### CP-4: Logic tests
- Goal: Prove the logic and fixes.
- Acceptance criteria:
  - pytest covers movement, growth, every collision type, each power-up and its expiry, safe spawns, no-reverse rule
  - All tests pass
- Recommended model: sonnet-5-5 medium
- Token estimate: ~50k
- Status: done
- Model used: opus-5-5 (low effort)

### CP-5: Drawing, app and scores
- Goal: Make the new package playable.
- Acceptance criteria:
  - `render.py`, `app.py`, `__main__.py`; fonts cached; menu at fixed speed
  - `scores.py` saves to the user folder and imports old scores
  - Each power-up has its own colour and letter; title reads v2.0
- Recommended model: sonnet-5-5 medium
- Token estimate: ~80k
- Status: done
- Model used: opus-5-5 (low effort)

### CP-6: Release v2.0
- Goal: Get v2.0 ready to ship.
- Acceptance criteria:
  - Off-screen smoke test passes (SDL dummy driver, scripted inputs)
  - Owner manual playtest
  - README essentials fixed; CHANGELOG v2.0 entry
  - v2.0 PR opened only after owner's yes
- Recommended model: sonnet-5-5 low
- Token estimate: ~40k
- Status: in-progress (smoke test, README, CHANGELOG done; owner playtest + PR yes pending)
- Model used: —

### CP-7: Level files
- Goal: Load campaign maps from text files.
- Acceptance criteria:
  - Map format: `#` wall, `S` start, header line with target score
  - Loader rejects bad maps
  - 6 maps shipped; tests pass
- Recommended model: sonnet-5-5 medium
- Token estimate: ~50k
- Status: todo
- Model used: —

### CP-8: Campaign and Endless modes
- Goal: Add both modes and level progression.
- Acceptance criteria:
  - Mode select in menu
  - Level-up screen; snake reset, score kept, speed up; loop after last level
  - High scores per mode, recording level reached
- Recommended model: sonnet-5-5 medium
- Token estimate: ~70k
- Status: todo
- Model used: —

### CP-9: Release v2.1
- Goal: Ship the levels release.
- Acceptance criteria:
  - Tests + smoke test pass; CHANGELOG v2.1 entry
  - PR opened after owner's yes
- Recommended model: haiku-5-5
- Token estimate: ~20k
- Status: todo
- Model used: —

### CP-10: A* pathfinding
- Goal: Give the AI a way to find food.
- Acceptance criteria:
  - `ular/ai.py` finds a path round walls, obstacles and both snakes
  - "Survive" fallback move when no path exists
  - Tests cover these, including a dead end
- Recommended model: opus-5-5 medium
- Token estimate: ~60k
- Status: todo
- Model used: —

### CP-11: AI rival in the game
- Goal: Let the player race the AI snake.
- Acceptance criteria:
  - "vs AI" menu toggle; AI reaction speed follows difficulty
  - Collision rules as in decision 6; AI never uses power-ups
  - Rival score in side panel; tests pass
- Recommended model: opus-5-5 medium
- Token estimate: ~80k
- Status: todo
- Model used: —

### CP-12: Release v2.2
- Goal: Ship the AI release.
- Acceptance criteria:
  - Tests + smoke test pass; CHANGELOG v2.2 entry
  - PR opened after owner's yes
- Recommended model: haiku-5-5
- Token estimate: ~20k
- Status: todo
- Model used: —

### CP-13: Demo media
- Goal: README visuals with no manual recording.
- Acceptance criteria:
  - `tools/record_demo.py` runs off-screen with the AI playing a campaign level
  - Saves `docs/demo.gif` (small) and 3 PNG screenshots
- Recommended model: sonnet-5-5 medium
- Token estimate: ~50k
- Status: todo
- Model used: —

### CP-14: README, CHANGELOG and CI
- Goal: Finish the portfolio story.
- Acceptance criteria:
  - Full README rewrite: story, controls, modes, architecture, run + test, correct clone URL, Malay name explained
  - GitHub Actions runs pytest headless; badge in README
- Recommended model: sonnet-5-5 medium
- Token estimate: ~50k
- Status: todo
- Model used: —

### CP-15: Publish the polish
- Goal: Put the polish on GitHub.
- Acceptance criteria:
  - Polish PR opened (owner's yes)
  - GitHub About text and topics updated (separate yes, public change)
- Recommended model: haiku-5-5
- Token estimate: ~15k
- Status: todo
- Model used: —

| CP | Recommended model | Token estimate (approx.) |
|---|---|---|
| 1 | sonnet-5-5 low | ~30k |
| 2 | haiku-5-5 | ~20k |
| 3 | opus-5-5 medium | ~80k |
| 4 | sonnet-5-5 medium | ~50k |
| 5 | sonnet-5-5 medium | ~80k |
| 6 | sonnet-5-5 low | ~40k |
| 7 | sonnet-5-5 medium | ~50k |
| 8 | sonnet-5-5 medium | ~70k |
| 9 | haiku-5-5 | ~20k |
| 10 | opus-5-5 medium | ~60k |
| 11 | opus-5-5 medium | ~80k |
| 12 | haiku-5-5 | ~20k |
| 13 | sonnet-5-5 medium | ~50k |
| 14 | sonnet-5-5 medium | ~50k |
| 15 | haiku-5-5 | ~15k |
| **Total** | | **~715k** |
