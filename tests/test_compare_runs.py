"""The comparison rule: ranges for one game, twice the pooled standard deviation for the mean."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import compare_runs as cr  # noqa: E402


def rows(scores: dict[str, list[float]], agent: str = "model") -> list[dict]:
    return [{"agent_kind": agent, "game": g, "repeat": i, "score": s} for g, v in scores.items() for i, s in enumerate(v)]


def test_overlapping_ranges_are_no_evidence():
    a = cr.summarise(rows({"g1": [0.10, 0.20, 0.30], "g2": [0.5, 0.5, 0.5]}))
    b = cr.summarise(rows({"g1": [0.25, 0.35, 0.40], "g2": [0.5, 0.5, 0.5]}))
    c = cr.compare(a, b)
    assert c["games"]["g1"]["verdict"] == "no evidence"
    assert c["verdict"] == "no evidence"            # gap 0.067 against pooled sd 0.045


def test_separated_runs_are_called():
    a = cr.summarise(rows({"g1": [0.10, 0.12, 0.11], "g2": [0.20, 0.21, 0.22]}))
    b = cr.summarise(rows({"g1": [0.30, 0.32, 0.31], "g2": [0.20, 0.21, 0.22]}))
    c = cr.compare(a, b)
    assert c["games"]["g1"]["verdict"] == "b higher"
    assert c["games"]["g2"]["verdict"] == "no evidence"
    assert c["verdict"] == "b higher"
    assert cr.compare(b, a)["verdict"] == "b lower"


def test_one_repeat_is_never_a_verdict():
    a = cr.summarise(rows({"g1": [0.1]}))
    b = cr.summarise(rows({"g1": [0.9]}))
    c = cr.compare(a, b)
    assert c["verdict"] == "too few repeats" and c["games"]["g1"]["verdict"] == "too few repeats"


def test_missing_score_counts_zero_and_agent_filter(tmp_path):
    data = rows({"g1": [0.4, 0.6]}) + [{"agent_kind": "model", "game": "g2", "repeat": 0, "score": None},
                                        {"agent_kind": "model", "game": "g2", "repeat": 1, "score": 0.2}]
    data += rows({"g1": [1.0, 1.0], "g2": [1.0, 1.0]}, agent="router")
    path = tmp_path / "local_scores.json"
    path.write_text(json.dumps(data))
    s = cr.summarise(cr.load(path, "model"))
    assert s["games"]["g2"]["min"] == 0.0
    assert s["pass_means"] == [0.2, 0.4]
    assert "g1" in cr.report({"a": s, "b": cr.summarise(cr.load(path, "router"))}, markdown=True)


def test_incomplete_pass_is_left_out_of_pass_means():
    data = rows({"g1": [0.1, 0.2, 0.3], "g2": [0.1, 0.2]})        # the third pass stopped after g1
    assert len(cr.summarise(data)["pass_means"]) == 2


def test_load_can_pick_one_arm(tmp_path):
    path = tmp_path / "ab.json"
    path.write_text(json.dumps([
        {"game": "g", "repeat": 0, "arm": "base", "score": 0.1, "agent_kind": "model"},
        {"game": "g", "repeat": 1, "arm": "levers", "score": 0.3, "agent_kind": "model"},
        {"game": "g", "repeat": 2, "arm": "base", "score": 0.2, "agent_kind": "model"},
    ]))
    assert [r["score"] for r in cr.load(f"{path}#base", "model")] == [0.1, 0.2]
    assert [r["score"] for r in cr.load(f"{path}#levers", "model")] == [0.3]
    assert len(cr.load(path, "model")) == 3
