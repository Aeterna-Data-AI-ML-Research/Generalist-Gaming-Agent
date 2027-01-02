"""The submission notebook's scoring cell, run for real with the scripted solvers standing in for the agent.

Needs the competition dataset and a browser; takes about half a minute. Skipped in CI.
"""
import json
import os
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
NOTEBOOK = REPO / "notebooks" / "gga_submission" / "gga-submission.ipynb"
KAGGLE_ROOT = "/kaggle/working/gga_local"


def _code_cells():
    return ["".join(c["source"]) for c in json.loads(NOTEBOOK.read_text())["cells"] if c["cell_type"] == "code"]


def test_added_cells_do_nothing_in_a_competition_rerun():
    """Every cell we add is a file write, a makedirs, or guarded by RERUN / SCORE_ROWS."""
    cells = _code_cells()
    first = next(i for i, s in enumerate(cells) if s.startswith("import os\nfor _sub in"))
    serve = next(i for i, s in enumerate(cells) if "GGAInferenceServer().run()" in s)
    assert first < serve == len(cells) - 1
    for source in cells[first + 1:serve]:
        assert (source.startswith(f"%%writefile {KAGGLE_ROOT}/")
                or "if RERUN or not LOCAL_SCORE:" in source
                or source.startswith("if SCORE_ROWS:")), source[:80]
    switches, hardware = cells[0], cells[1]
    assert "LOCAL_SCORE" in switches and "import" not in switches
    assert 'if os.getenv("KAGGLE_IS_COMPETITION_RERUN"' in hardware and hardware.count("\nif ") == 1


@pytest.mark.harness
def test_scoring_cell_plays_and_scores(tmp_path, harness_root, monkeypatch, capsys):
    if not NOTEBOOK.exists():
        pytest.skip("not built")
    cells = _code_cells()
    root = tmp_path / "gga_local"
    for source in cells:                                   # unpack our files as the notebook would
        if source.startswith(f"%%writefile {KAGGLE_ROOT}/"):
            head, body = source.split("\n", 1)
            target = root / head.split(f"{KAGGLE_ROOT}/", 1)[1].strip()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body + "\n")
    scoring = next(s for s in cells if "if RERUN or not LOCAL_SCORE:" in s).replace(KAGGLE_ROOT, str(root))

    monkeypatch.setenv("GGA_ROOT", str(harness_root))
    if sys.platform == "darwin":
        monkeypatch.setenv("GGA_HEADLESS", "1")
    monkeypatch.syspath_prepend(str(REPO / "third_party" / "huikang_solvers"))
    monkeypatch.syspath_prepend(str(harness_root))
    from solvers.dispatch import Agent as Dispatch

    class Manager:                                         # a model server that never comes up
        state = "starting"

        def wait_until(self, deadline_s):
            return False

    class Chromium:
        def wait(self):
            return 0

    class Agent(Dispatch):
        def __init__(self):
            super().__init__(fallback=object())

    before = os.getcwd()
    env = {"RERUN": False, "LOCAL_SCORE": True, "SCORE_GAMES": ["off_line"], "SCORE_MINUTES": 0.3,
           "SCORE_AGENTS": ["router", "model", "typo"], "SCORE_REPEATS": 2, "SCORE_VIDEO": True,
           "SCORE_NEW_AGENT_EACH_REPEAT": True, "MODEL_WAIT_S": 0, "MANAGER": Manager(),
           "SCORE_ARMS": {"off": {"DEMO_SWITCH": False}, "on": {}}, "DEMO_SWITCH": True, "SCORE_TRACE": True, "SCORE_SEEDS": None,
           "chromium": Chromium(), "Agent": Agent, "NOTEBOOK_START_TIME": time.time(), "WORKING_DIR": tmp_path,
           "os": os, "time": time, "json": json, "Path": Path}
    exec(compile(scoring, "scoring-cell", "exec"), env)

    assert os.getcwd() == before
    rows = env["SCORE_ROWS"]
    assert [(r["agent_kind"], r["game"], r["repeat"]) for r in rows] == [("router", "off_line", 0),
                                                                         ("router", "off_line", 1)]
    assert all(r.get("error") is None for r in rows)
    assert [r["arm"] for r in rows] == ["off", "on"]              # the arms alternate by repeat
    assert env["DEMO_SWITCH"] is True                             # and the built value is restored at the end
    assert list((tmp_path / "videos" / "router_off_line").glob("*.webm"))      # the first repeat is recorded
    assert rows[0]["score"] and rows[0]["score"] > 0.02          # the solver stays on the line for 18 s
    assert rows[0]["decision_s"]["max"] < 5
    assert len(json.loads((tmp_path / "local_scores.json").read_text())) == 2
    out = capsys.readouterr().out
    assert "model scoring skipped" in out and "unknown entry in SCORE_AGENTS: 'typo'" in out

    skipped = {**env, "RERUN": True, "SCORE_ROWS": None}
    exec(compile(scoring, "scoring-cell", "exec"), skipped)      # a competition rerun: nothing is played
    assert skipped["SCORE_ROWS"] == []


@pytest.mark.harness
def test_scoring_cell_traces_the_model_agent_and_alternates_arms(tmp_path, harness_root, monkeypatch):
    """The "model" path with a stand-in model agent: arms alternate, and what the coach said is saved."""
    if not NOTEBOOK.exists():
        pytest.skip("not built")
    cells = _code_cells()
    root = tmp_path / "gga_local"
    for source in cells:
        if source.startswith(f"%%writefile {KAGGLE_ROOT}/"):
            head, body = source.split("\n", 1)
            target = root / head.split(f"{KAGGLE_ROOT}/", 1)[1].strip()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body + "\n")
    scoring = next(s for s in cells if "if RERUN or not LOCAL_SCORE:" in s).replace(KAGGLE_ROOT, str(root))

    monkeypatch.setenv("GGA_ROOT", str(harness_root))
    if sys.platform == "darwin":
        monkeypatch.setenv("GGA_HEADLESS", "1")
    monkeypatch.syspath_prepend(str(harness_root))
    from gga.protocol import Action

    seen = []

    class Model:                                           # the two methods the trace wraps, and what it reads
        mode, ctl_events = "", ["start 0.0s:\ndef control(s): return 'hold right'"]

        def _read_advice(self, out, el, *, allow_actions=True):
            pass

        def step(self, obs, tools):
            seen.append(env["DEMO_SWITCH"])
            self.mode = "act" if obs.elapsed_s < 3 else "ctl"
            if not hasattr(self, "told") or obs.elapsed_s < getattr(self, "last", 0):
                self.told = True
                self._read_advice("SCREEN: a line\nPLAN: stay on it", obs.elapsed_s)
            self.last = obs.elapsed_s
            return Action("skip")

    class Start:
        def __init__(self):
            self.gemma = Model()

        def step(self, obs, tools):
            return self.gemma.step(obs, tools)

    class Agent:
        def __init__(self):
            self.fallback = Start()

    class Manager:
        state = "ready"

        def wait_until(self, deadline_s):
            return True

    class Chromium:
        def wait(self):
            return 0

    env = {"RERUN": False, "LOCAL_SCORE": True, "SCORE_GAMES": ["off_line"], "SCORE_MINUTES": 0.15,
           "SCORE_AGENTS": ["model"], "SCORE_REPEATS": 3, "SCORE_VIDEO": False,
           "SCORE_NEW_AGENT_EACH_REPEAT": False, "MODEL_WAIT_S": 0, "MANAGER": Manager(),
           "SCORE_ARMS": {"off": {"DEMO_SWITCH": False}, "on": {}, "elsewhere": {"SCORE_GAMES": []}},
           "DEMO_SWITCH": True, "SCORE_TRACE": True, "SCORE_SEEDS": [7, 8], "COACH_STATS": {"calls": 3, "seconds": 1.5},
           "MODEL_AGENT": Model, "chromium": Chromium(), "Agent": Agent, "NOTEBOOK_START_TIME": time.time(),
           "WORKING_DIR": tmp_path, "os": os, "time": time, "json": json, "Path": Path}
    seed_before = os.environ.get("GGA_SEED")
    exec(compile(scoring, "scoring-cell", "exec"), env)

    rows = env["SCORE_ROWS"]
    assert [(r["agent_kind"], r["arm"], r.get("error")) for r in rows] == [("model", "off", None), ("model", "on", None)]
    assert False in seen and True in seen and seen[0] is False       # the agent really saw each arm's value
    assert env["DEMO_SWITCH"] is True
    assert env["SCORE_GAMES"] == ["off_line"], "an arm with games of its own (here: none) leaves the list as built"
    assert [r["seed"] for r in rows] == [7, 7], "the two arms of one pass play the same level seed"
    assert os.environ.get("GGA_SEED") == seed_before, "the seed is put back after each game"
    trace = json.loads((tmp_path / "coach_trace.json").read_text())
    assert [t["arm"] for t in trace] == ["off", "on"]
    assert [t["seed"] for t in trace] == [7, 7]
    assert all(t["coach_stats"] == {"calls": 3, "seconds": 1.5} for t in trace)
    assert all("at" in a for t in trace for a in t["advice"])
    for t in trace:                                                   # each game keeps only its own records
        assert [a["text"] for a in t["advice"]] == ["SCREEN: a line\nPLAN: stay on it"]
        assert [m[1] for m in t["modes"]] == ["act", "ctl"]
        assert t["ctl_events"] and "def control" in t["ctl_events"][0]
