# Changelog

## v2.0 (unreleased)

Rebuilt the game as the `ular` package with tests. Run it with `python -m ular`.

### Fixed
- Speed Boost, Slow Motion and Double Points could stay on forever: a new power-up
  appearing on the board, or none appearing, cut off the running effect's timer.
- Food and power-ups could appear on an obstacle, so eating them killed you.
- Random obstacles could appear right in front of the snake at the start.
- Two quick key presses between moves could reverse the snake into itself.
- Shrink showed a 5-second timer that did nothing; it's now instant.
- Double Points shared its colour with obstacles, and Shield, Slow Motion and Shrink
  shared one blue. Every power-up now has its own colour and letter.
- Power-up timers kept running while the game was paused.
- "Best this session" only updated at game over; it now updates as you play.
- Speed effects also sped up the menus.
- The window title said v2.0 while the file was v1.3.

### Changed
- One power-up effect at a time: a new pick-up ends the old one.
- Shield lasts until it saves you once, or 10 seconds.
- High scores are saved in `~/.ular_yg_mengular/` instead of the launch folder, with the
  difficulty for each score. Old v1 scores are imported on first run.
- Esc during play now pauses instead of quitting to the menu. WASD works as well as the
  arrow keys, and the menu works with the mouse.
- The game-over screen says what you hit and shows your rank when you place.
- New look: darker board, a legend of tiles in the side panel, and a timer bar for the
  running power-up.
- Uses pygame-ce. Old versions moved to `archive/`.

### Added
- Pytest suite: game rules, high-score file and an off-screen smoke test.

## v1.0 to v1.3 (2024-11 to 2025-06)

Single-file versions, kept in [archive/](archive/README.md).
