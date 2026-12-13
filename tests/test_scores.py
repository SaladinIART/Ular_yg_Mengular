"""Tests for ular.scores: saving, ranking and importing v1 high scores."""

from __future__ import annotations

import json

from ular.scores import TOP_N, ScoreBoard


def board(tmp_path, legacy=()):
    return ScoreBoard(home=tmp_path / "home", legacy_dirs=list(legacy))


def test_new_board_is_empty_and_writes_nothing(tmp_path):
    b = board(tmp_path)
    assert b.top("endless") == [] and b.top("campaign") == []
    assert b.best("endless") == 0
    assert not b.path.exists()


def test_add_saves_and_reloads(tmp_path):
    b = board(tmp_path)
    assert b.add("endless", 12, difficulty="Hard", timestamp=1_750_000_000) == 1
    again = board(tmp_path)
    entry = again.top("endless")[0]
    assert entry["score"] == 12 and entry["difficulty"] == "Hard"
    assert again.top("campaign") == []


def test_keeps_top_five_in_order(tmp_path):
    b = board(tmp_path)
    for s in [5, 9, 1, 7, 3, 8, 2]:
        b.add("endless", s)
    assert [e["score"] for e in b.top("endless")] == [9, 8, 7, 5, 3]
    assert len(b.top("endless")) == TOP_N


def test_rank_and_non_qualifying_score(tmp_path):
    b = board(tmp_path)
    for s in [50, 40, 30, 20, 10]:
        b.add("endless", s)
    assert b.add("endless", 35) == 3
    assert b.add("endless", 5) is None
    assert b.add("endless", 0) is None


def test_zero_score_is_never_recorded(tmp_path):
    b = board(tmp_path)
    assert b.add("endless", 0) is None
    assert b.top("endless") == []


def test_modes_are_separate(tmp_path):
    b = board(tmp_path)
    b.add("campaign", 30, level=3)
    assert b.best("endless") == 0
    assert b.top("campaign")[0]["level"] == 3


def test_imports_v1_json_and_txt_once(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    (old / "high_scores.json").write_text(json.dumps([
        {"score": 33, "player": "Player", "timestamp": 1750725360},
        {"score": 7, "player": "Player", "timestamp": 29727},  # play-time count, not a date
        {"score": 4, "player": "Player", "timestamp": 18548},
    ]))
    (old / "high_scores.txt").write_text("4\n1\n0\n")
    b = board(tmp_path, [old])
    scores = [e["score"] for e in b.top("endless")]
    assert scores == [33, 7, 4, 1]  # duplicate 4 merged, 0 dropped
    assert b.imported == 4
    assert b.top("endless")[1]["timestamp"] is None
    assert b.path.exists()

    # Second start: the new file exists, so nothing is imported again.
    (old / "high_scores.json").write_text(json.dumps([{"score": 99, "timestamp": 1750725360}]))
    again = board(tmp_path, [old])
    assert again.imported == 0
    assert again.best("endless") == 33


def test_bad_legacy_files_are_ignored(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    (old / "high_scores.json").write_text("{not json")
    (old / "high_scores.txt").write_text("abc\n")
    b = board(tmp_path, [old])
    assert b.imported == 0 and b.top("endless") == []


def test_corrupt_score_file_is_set_aside(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    (home / "high_scores.json").write_text("{broken")
    b = ScoreBoard(home=home, legacy_dirs=[])
    assert b.top("endless") == []
    assert (home / "high_scores.broken").exists()
    b.add("endless", 3)
    assert json.loads((home / "high_scores.json").read_text())["endless"][0]["score"] == 3
