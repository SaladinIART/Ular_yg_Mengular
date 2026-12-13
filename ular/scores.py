"""High-score storage: one top-5 list per game mode, saved in the user's home folder.

File: ``~/.ular_yg_mengular/high_scores.json`` (set ``ULAR_HOME`` to use another folder).
On first run, scores from v1.x (``high_scores.json`` / ``high_scores.txt`` in the launch
folder or the repo folder) are imported into the Endless list.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Iterable

MODES = ("endless", "campaign")
TOP_N = 5
FILE_NAME = "high_scores.json"
_REPO_ROOT = Path(__file__).resolve().parent.parent
_MIN_REAL_TIMESTAMP = 1_000_000_000  # v1.x sometimes stored a play-time count, not a date


def default_home() -> Path:
    env = os.environ.get("ULAR_HOME")
    return Path(env) if env else Path.home() / ".ular_yg_mengular"


def default_legacy_dirs() -> list[Path]:
    dirs = [Path.cwd(), _REPO_ROOT]
    unique: list[Path] = []
    for d in dirs:
        if d.resolve() not in [u.resolve() for u in unique]:
            unique.append(d)
    return unique


class ScoreBoard:
    def __init__(self, home: Path | None = None, legacy_dirs: Iterable[Path] | None = None):
        self.home = Path(home) if home is not None else default_home()
        self.path = self.home / FILE_NAME
        self.lists: dict[str, list[dict]] = {m: [] for m in MODES}
        self.imported = 0
        if self.path.exists():
            self._load()
        else:
            dirs = default_legacy_dirs() if legacy_dirs is None else list(legacy_dirs)
            self.imported = self._import_legacy(dirs)
            if self.imported:
                self.save()

    # ------------------------------------------------------------------ public

    def top(self, mode: str) -> list[dict]:
        return list(self.lists[mode])

    def best(self, mode: str) -> int:
        entries = self.lists[mode]
        return entries[0]["score"] if entries else 0

    def qualifies(self, mode: str, score: int) -> bool:
        entries = self.lists[mode]
        return score > 0 and (len(entries) < TOP_N or score > entries[-1]["score"])

    def add(self, mode: str, score: int, difficulty: str = "", level: int | None = None,
            player: str = "Player", timestamp: float | None = None) -> int | None:
        """Record a finished game. Returns its 1-based rank, or None if it didn't place."""
        if not self.qualifies(mode, score):
            return None
        entry = {
            "score": int(score),
            "player": player,
            "timestamp": int(timestamp if timestamp is not None else time.time()),
            "difficulty": difficulty,
        }
        if level is not None:
            entry["level"] = level
        entries = self.lists[mode]
        entries.append(entry)
        # Stable sort: an equal score placed later ranks below the earlier one.
        entries.sort(key=lambda e: e["score"], reverse=True)
        del entries[TOP_N:]
        self.save()
        return entries.index(entry) + 1

    def save(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"version": 2, **self.lists}, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    # ----------------------------------------------------------------- private

    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            # Keep the broken file for inspection and start clean.
            try:
                os.replace(self.path, self.path.with_suffix(".broken"))
            except OSError:
                pass
            return
        if isinstance(data, dict):
            for mode in MODES:
                self.lists[mode] = _clean(data.get(mode, []))

    def _import_legacy(self, dirs: Iterable[Path]) -> int:
        found: list[dict] = []
        for d in dirs:
            found += _read_legacy_json(Path(d) / "high_scores.json")
            found += _read_legacy_txt(Path(d) / "high_scores.txt")
        # The same old file can be reached twice (launch folder = repo folder).
        unique = {(e["score"], e.get("timestamp")): e for e in found}
        entries = sorted(unique.values(), key=lambda e: e["score"], reverse=True)[:TOP_N]
        self.lists["endless"] = entries
        return len(entries)


def _clean(raw) -> list[dict]:
    out = []
    if isinstance(raw, list):
        for e in raw:
            if isinstance(e, dict) and isinstance(e.get("score"), int):
                out.append(e)
    out.sort(key=lambda e: e["score"], reverse=True)
    return out[:TOP_N]


def _read_legacy_json(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    out = []
    for e in data if isinstance(data, list) else []:
        if isinstance(e, dict) and isinstance(e.get("score"), int) and e["score"] > 0:
            ts = e.get("timestamp")
            out.append({
                "score": e["score"],
                "player": str(e.get("player", "Player")),
                "timestamp": ts if isinstance(ts, int) and ts >= _MIN_REAL_TIMESTAMP else None,
                "difficulty": "",
                "imported": "v1",
            })
    return out


def _read_legacy_txt(path: Path) -> list[dict]:
    try:
        lines = path.read_text(encoding="utf-8").split()
    except OSError:
        return []
    out = []
    for line in lines:
        if line.isdigit() and int(line) > 0:
            out.append({"score": int(line), "player": "Player", "timestamp": None,
                        "difficulty": "", "imported": "v1"})
    return out
