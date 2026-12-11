"""Run the game: ``python -m ular``."""

from __future__ import annotations

import pygame

from ular.app import App


def main() -> None:
    pygame.init()
    try:
        App().run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
