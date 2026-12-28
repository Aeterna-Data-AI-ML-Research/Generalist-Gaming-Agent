"""Build the Kaggle scoring notebook from the files in this repo.

    python tools/build_scoring_notebook.py [kaggle-username]

Writes notebooks/gga_local_scoring/gga-local-scoring.ipynb (and a
kernel-metadata.json for `kaggle kernels push`). The notebook carries copies
of local_readers/, tools/play.py, tools/score_games.py and the probe agent,
so this repo stays the single source: edit here, rebuild, re-upload.

The notebook has no inference-server cell on purpose: it cannot be submitted
to the competition.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "notebooks" / "gga_local_scoring"
ROOT = "/kaggle/working/gga_local"          # where the notebook unpacks our files

EMBED = [                                    # (repo path, path under ROOT)
    ("local_readers/__init__.py", "local_readers/__init__.py"),
    ("tools/play.py", "tools/play.py"),
    ("tools/score_games.py", "tools/score_games.py"),
    ("agents/gga_trace.py", "agents/gga_trace.py"),
    ("agents/probe_agent.py", "agents/probe_agent.py"),
]

INTRO = """# GGA local scoring

Scores an agent on the four sample games **inside this notebook**, with a number per game.

The competition dataset ships no score readers, so the harness reports `score: null` for local runs. This notebook adds our own readers (reconstructed from the game sources) through the harness's own reader mechanism, then plays the games and prints normalized scores the same way the evaluation computes them: best value reached during the run, mapped to 0..1 with `games.json`.

**This is not a submission notebook.** It has no inference-server cell, so it cannot be submitted to the competition.

How to use it:

1. Attach the competition data (*Add input → Generalist Gaming Agent*). A CPU session is enough for a scripted agent.
2. Put the agent to score in the `agent.py` cell.
3. Set the games, minutes and repeats in the config cell, then run all.

Caveats, so the numbers are read correctly:

- These are our readers, not the organizers'. Off Line, Blarglike and Asteroid Capitalist read the game's own variables and were checked against the on-screen score. **Cavebots is approximate** (a second or two): its state is inside WebAssembly, so the reader times the battle from the picture.
- The dataset's games are the original builds, without the evaluation's fixes and fixed engine seeds, so behaviour can differ from the leaderboard run.
- One game runs at a time. Running games in parallel changes reply timing and therefore scores.
"""

CONFIG = '''# ---- what to run -------------------------------------------------------------------------
GAMES = ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]   # the evaluation's order
MINUTES = 10          # game minutes per game (the evaluation uses 10); lower it for a quick look
REPEATS = 1           # runs per game; use 3+ before trusting a difference between two agents
RUN_SELFTEST = True   # first check the readers with a scripted probe (about 8 minutes)
AGENT = "/kaggle/working/agent.py"
'''

SETUP = '''# ---- harness, Chromium and a virtual display (no internet needed) --------------------------
import os, subprocess, sys, time
from pathlib import Path

t0 = time.time()
inputs = Path("/kaggle/input")
harness = next(inputs.rglob("gga/protocol.py")).parents[1]     # the dataset root (holds gga/, assets/, kit/)
kit = harness / "kit"
print("harness:", harness)

# Chromium and the system packages it needs, from the dataset's offline kit
subprocess.run(f"cp -r {kit}/browsers /tmp/ && chmod -R +x /tmp/browsers", shell=True, check=True)
subprocess.run(f"dpkg -i {kit}/debs/*.deb > /tmp/dpkg.log 2>&1", shell=True)     # already-installed packages are fine
try:
    import playwright                                         # already in the image?
except ImportError:
    subprocess.run(f"{sys.executable} -m pip install -q --no-index --find-links {kit}/wheels playwright",
                   shell=True, check=True)

os.environ.update(GGA_ROOT=str(harness), PLAYWRIGHT_BROWSERS_PATH="/tmp/browsers")
# headed Chromium under Xvfb, as the evaluation runs it; headless if the image has no Xvfb
import shutil
if shutil.which("Xvfb"):
    subprocess.Popen(["Xvfb", ":99", "-screen", "0", "1920x1080x24"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    os.environ["DISPLAY"] = ":99"
    os.environ.pop("GGA_HEADLESS", None)
    print("display: Xvfb :99 (headed)")
else:
    os.environ["GGA_HEADLESS"] = "1"
    print("display: none, Chromium runs headless")

ROOT = Path("__ROOT__")
for sub in ("local_readers", "tools", "agents"):
    (ROOT / sub).mkdir(parents=True, exist_ok=True)
Path("/kaggle/working/scores").mkdir(exist_ok=True)


def run(*cmd) -> int:
    """Run a command and show its output here, line by line, as it comes."""
    proc = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:
        print(line, end="", flush=True)
    return proc.wait()


print(f"setup done in {time.time() - t0:.0f} s, python {sys.version.split()[0]}")
'''.replace("__ROOT__", ROOT)

AGENT_MD = """## The agent to score

Replace this cell's contents with your agent. It must define `class Agent` with `step(obs, tools) -> Action`, exactly as a submission does. The default is the dataset's starter policy (Space, Enter, centre click, then hold the right arrow), which scores close to zero and is here only so the notebook runs end to end.
"""

AGENT = '''%%writefile /kaggle/working/agent.py
"""Placeholder agent: the dataset starter's policy. Replace with the agent to score."""
from gga.protocol import Action, Observation, ToolSpec

OPENING = ("Space", "Enter", "click")


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = 0

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        if obs.elapsed_s < self.last_elapsed or (obs.elapsed_s == self.last_elapsed and not obs.last_action):
            self.turn = 0                                   # a new game
        self.last_elapsed = obs.elapsed_s
        self.turn += 1
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": obs.info["width"] // 2, "y": obs.info["height"] // 2})
            return Action("press_key", {"key": opener})
        return Action("sequence", {"steps": [{"keys": ["ArrowRight"], "duration_ms": 0}]})
'''

SELFTEST_MD = """## Reader self-test

Plays each sample game for 1 to 2 minutes with a scripted probe whose inputs depend only on the frame number, and prints the raw value next to the value the same run gave on our development machine (Off Line 3, Blarglike 2, Cavebots 90, Asteroid Capitalist 960). `matches` on every line means the readers and the games behave the same here. `DIFFERS` is worth a look before trusting any score below: the browser build or the rendering differs.
"""

SELFTEST = '''if RUN_SELFTEST:
    run(sys.executable, ROOT / "tools/score_games.py", "--selftest", "--out-dir", "/kaggle/working/scores/selftest")
'''

SCORE_MD = """## Score the agent
"""

SCORE = '''out_dir = f"/kaggle/working/scores/agent_{int(time.time())}"
run(sys.executable, ROOT / "tools/score_games.py", "--agent", AGENT, "--games", ",".join(GAMES),
    "--minutes", MINUTES, "--repeats", REPEATS, "--out-dir", out_dir)
'''

TABLE = '''import json
import pandas as pd

summary = json.loads(Path(out_dir, "summary.json").read_text())
rows = pd.DataFrame([{
    "game": r["game"], "repeat": r["repeat"], "score": r.get("score") or 0.0, "raw best": r.get("raw_best"),
    "final state": (r.get("reading") or {}).get("state"), "decisions": r.get("steps"),
    "late replies": sum(n for k, n in (r.get("lag") or {}).items() if k != "1"),
    "refused actions": r.get("action_error_count"), "game speed": r.get("speed"),
    "best by minute": r.get("best_by_minute"),
} for r in summary["rows"]])
display(rows.style.format({"score": "{:.4f}"}))
per_game = rows.groupby("game", sort=False)["score"].agg(["mean", "min", "max", "count"])
display(per_game.style.format("{:.4f}", subset=["mean", "min", "max"]))
print(f"Mean over the {len(per_game)} games: {summary['mean']:.4f}")
print("On the public leaderboard these four games are 4 of 16, so they contribute mean x 0.25 to it. "
      "They are not on the private leaderboard at all.")
'''

OUTRO = """## Reading the result

- **score** is 0..1 per game: `(raw best - floor) / (reference - floor)`, capped at 1. References from `games.json`: Off Line 781, Blarglike 902 (floor 1), Cavebots 600 s, Asteroid Capitalist 5,760 dollars.
- **late replies** counts decisions that missed the next decision point (the reply took longer than about 130 ms). Each one costs at least 200 ms of reaction time.
- **best by minute** shows when the score was earned; a flat tail means the agent stopped making progress.
- One run of one agent is noisy. Compare two agents on the mean of several repeats.

Per-game JSON and `summary.json` are in `/kaggle/working/scores/`.
"""


def code(src: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": src.rstrip("\n").splitlines(keepends=True)}


def md(src: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def main() -> None:
    cells = [md(INTRO), code(CONFIG), code(SETUP),
             md("## Our readers and scoring tools\n\nCopies of the files in our repo "
                "(`local_readers/`, `tools/play.py`, `tools/score_games.py`, the probe agent). "
                "Do not edit them here: change the repo and rebuild the notebook.")]
    for src, dst in EMBED:
        text = (REPO / src).read_text()
        cells.append(code(f"%%writefile {ROOT}/{dst}\n{text}"))
    cells += [md(AGENT_MD), code(AGENT), md(SELFTEST_MD), code(SELFTEST),
              md(SCORE_MD), code(SCORE), code(TABLE), md(OUTRO)]
    nb = {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "gga-local-scoring.ipynb").write_text(json.dumps(nb, indent=1))
    owner = sys.argv[1] if len(sys.argv) > 1 else "KAGGLE_USERNAME"      # build_scoring_notebook.py <kaggle user>
    meta = {"id": f"{owner}/gga-local-scoring", "title": "GGA local scoring",
            "code_file": "gga-local-scoring.ipynb", "language": "python", "kernel_type": "notebook",
            "is_private": True, "enable_gpu": False, "enable_internet": False,
            "competition_sources": ["generalist-gaming-agent"], "dataset_sources": [], "kernel_sources": []}
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=1))
    print(OUT / "gga-local-scoring.ipynb", f"({len(cells)} cells)")


if __name__ == "__main__":
    main()
