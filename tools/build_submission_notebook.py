"""Build the submission notebook: the best public stack, plus our in-notebook scoring.

    python tools/build_submission_notebook.py [kaggle-username]
    python tools/build_submission_notebook.py USER --name gga-research-a --set SCORE_REPEATS=3   # a research copy
    python tools/build_submission_notebook.py USER --name gga-research-x --levers none           # the base, unchanged

Reads the base notebook (a public Kaggle notebook, Apache 2.0, pulled into
data/public_notebooks/) and writes notebooks/gga_submission/gga-submission.ipynb
with a kernel-metadata.json for `kaggle kernels push`.

What the output is:

  1. our header: what the notebook is, its status, credits, rules checklist;
  2. our switches (one code cell);
  3. the base notebook's cells under their own credits, byte for byte except for the
     "levers" (tools/levers.py): small switchable changes taken from other public
     notebooks, each credited, each restoring the base's behaviour when switched off;
  4. our scoring section: outside a competition rerun it plays scored games in
     the notebook with our readers (local_readers/), using the same Agent the
     submission serves;
  5. the base notebook's serve cell, last, unchanged.

Nothing of ours runs during a competition rerun: every added code cell is
either a %%writefile or guarded by `if not RERUN`. The test suite checks that.

To fetch the base notebook (you must have joined the competition):

    kaggle kernels pull ozertuu/gga-agent-0-429 -p data/public_notebooks/ozertuu_gga-agent-0-429 -m
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import levers as LV  # noqa: E402, I001

OUT = REPO / "notebooks" / "gga_submission"
BASE_DIR = REPO / "data" / "public_notebooks" / "ozertuu_gga-agent-0-429"
BASE_FILE = "gga-agent-0-429.ipynb"
BASE_REF = "ozertuu/gga-agent-0-429"
BASE_URL = "https://www.kaggle.com/code/ozertuu/gga-agent-0-429"
BASE_PULLED = "2026-12-28"
# the copy this build was written against; a newer pull builds too, with a warning
BASE_SHA256 = "db9f3f0561d5f506b87dc6c257cc3241f180c9913b980fa34e1f8606a985671d"
ROOT = "/kaggle/working/gga_local"          # where the notebook unpacks our files

EMBED = [                                    # (repo path, path under ROOT)
    ("local_readers/__init__.py", "local_readers/__init__.py"),
    ("tools/play.py", "tools/play.py"),
]

TITLE = "GGA submission: public 0.429 stack + public levers + in-notebook scoring"

HEADER = """# __TITLE__

A complete submission notebook for the [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent) competition, made of two parts:

1. **The agent** is the public notebook [GGA Agent 0.429+](__BASE_URL__) by **ozertuu** (pulled __BASE_PULLED__), __LEVERS_INTRO__ It is itself built from many participants' work; every one of them is credited below.
2. **In-notebook scoring** is ours. The competition dataset ships no score readers, so a saved version of any public notebook plays nothing and reports no score: the only number available is the leaderboard, once a day. This notebook adds score readers for the four sample games and, on every ordinary "Save & Run All", plays them with the same `Agent` object the submission serves and prints a score per game.

## Status: read before submitting

- **What score to expect.** The base's title says 0.429; that is its best read. In [goodpjw2008's study](https://www.kaggle.com/code/goodpjw2008/gga-many-versions-no-clear-gain), 68 submissions of 19 versions of this stack averaged 0.362 with a standard deviation of 0.019, and no version was distinguishable from another. Our own submission of the unchanged base scored 0.357 (2026-12-28).
__LEVERS_STATUS__
- **What it adds beyond that is measurement**, which is what is needed to beat the base: a way to see, per game and before spending a submission, whether a change helps.
- Our added cells do nothing during a competition rerun (each is a file write or is guarded by `if not RERUN`).

## How to use it

| Goal | Do this |
|---|---|
| Score the agent on the sample games | Set the switches in the first code cell, then *Save Version → Save & Run All* with the RTX Pro 6000 accelerator. Read the tables near the end. |
| Check only the scripted solvers, without the model | `SCORE_AGENTS = ["router"]`. The model server still starts unless `FULL_COMMIT = False` in the base config cell. |
| Submit | Set `LOCAL_SCORE = False` to keep the saved run short (optional), save a version, wait for it to finish, then *Submit to Competition*. One submission a day. |

Inputs to attach (all public, all free): the competition data; dataset `dfranzen/pennyroyal-v253`; models `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround` and `dfranzen/albucino-qwen3-8-flash-next-drafter`; notebook output `ozertuu/gga-0-414-sglang-cache-builder`. Accelerator: RTX Pro 6000. Internet: off.
"""

CREDITS = """## Credits

This notebook stands on other participants' published work. Public Kaggle notebooks are released by their authors under the Apache License 2.0; this notebook is released under the same licence. The agent cells below keep their original source comments; the only changes to them are the levers listed above, each marked in the code and credited here.

__CREDITS_TABLE__

Each base cell keeps the credit comments its authors wrote; the base notebook's own description and credit cells are reproduced in full below under "Base notebook". If you find a missing or wrong credit, tell us and we will fix it.

**Ours** (Apache 2.0): the score readers for the four sample games, the in-process scored runner, the switches cell and the scoring section of this notebook. Source: https://github.com/Aeterna-Data-AI-ML-Research/Generalist-Gaming-Agent
"""

RULES = """## Competition rules

Checked against the [rules page](https://www.kaggle.com/competitions/generalist-gaming-agent/rules) on 2026-12-28.

| Requirement | This notebook |
|---|---|
| No internet during the run | Internet is off in the notebook settings; the only network calls are to the model server on `127.0.0.1`. |
| External models and data must be public and free to all participants (B.6) | All inputs are public Kaggle models, datasets and notebook outputs, listed above. |
| No private code sharing; public sharing must reach all participants (C.5.d, C.6.a) | The source is in a public repository. Keep this notebook private until the repository link is posted in the competition forum, or publish the notebook itself. |
| No hand labelling or human prediction of the test data (C.4.b) | Nothing here encodes a hidden game. The only game-specific code is for the four public sample games, which are not in the private set. The levers act on what any game shows or says about itself (screen motion, the game's own description text), not on a game's identity. |
| Runtime: 15 min to start serving, 90 s per decision, 9 h per run | Inherited from the base notebook (it serves by 13.5 min whether or not the model is ready). Our scoring cells are skipped in a competition rerun, so they cannot delay the start. The levers add no startup work. |
| Score readers | Used for local evaluation only. In the evaluation the games run in the hosts' container, which the agent cannot reach; the agent sees pixels and sends inputs. |
| Licence (B.5, C.6.b: MIT for the submission's source) | **Open point.** Code from other participants' notebooks is Apache 2.0 and not ours to relicense. Ask the hosts before selecting a final submission. |
| Submission limit: one per day | Submitting is a manual step. |
"""

LEVERS_NOTE = """  None of these comes with evidence larger than submission noise: their authors report a single leaderboard read or a comparison on one game, and the scores in the notebooks' titles are best reads of a stack whose repeat submissions spread by about 0.02 to 0.03. They were chosen because each is small, acts on something the recordings of our own runs show (idle time between replies, no sense of motion in a single frame, controllers that stop on an error), and can be switched off. **Measured by us (2026-12-29, three passes on the four sample games with the scripts bypassed): the base with the first four levers is not distinguishable from the base** (four-game mean 0.237 against 0.219, with a spread of 0.07 between identical passes; a same-session A/B on two games agrees). It ran cleanly: no agent exceptions, no refused actions, no more late replies than the base. `code_unlabelled` is different in kind: it repairs a failure we saw in our own traces. In 4 of 10 traced games of Asteroid Capitalist the coach wrote every controller without the `CODE:` label, and the base dropped them all; with the lever on, all 30 such replies in a 12-game check were taken up (27 started a controller, 2 were rejected with a reason given to the coach, 1 renewed the running controller) and nothing failed. What that is worth in score is not measured. So expect the base's score, about 0.33 to 0.39 on the public leaderboard, not clearly more. Details: `docs/RESEARCH_LOG.md` in our repository, day 2."""

KEEP_BEST_NOTE = """

  `keep_best` is ours and is **switched off**: as built, this notebook plays exactly as without it. It is here so that one session can play the same games with it on and off (`SCORE_ARMS`). Why it exists: in a pass over 14 practice games, four of the eight games played by coach-written controllers reached their best score in the first three minutes and gained nothing afterwards, while the coach replaced its controller 18 to 35 times a game. What it does when on: it credits each controller with the points the coach reads off the screen while that controller plays, and when the controllers that replaced the best one earn less than a quarter of its rate over a minute, it puts the best one back for 30 seconds and tells the coach why. Its limits: it relies on the coach reading a number in its `SCORE:` line, so it does nothing in games without a visible score, and a misread score can credit the wrong controller. **Measured on 2026-12-29 (eight practice games, two passes with it on and two off): no evidence of a difference.** It acted in 2 of the 16 games played with it on and raised no score, so it stays off."""

STALL_NOTE = """

  `echo_break`, `probe_guard` and `turn_pace` are ours and are **switched off** too: as built, this notebook plays exactly as without them. They come from reading where 46 traced practice games stopped gaining points. `echo_break`: in 4 of the 46 games the coach repeated one reply word for word for 100 to 417 seconds; with the lever on, three equal replies in a row make the next request say so and start the coach's conversation afresh. `probe_guard`: the base's blind \"unstick\" clicks and key taps ran for up to 18% of a text game that is meant to stand still and opened a restart dialog there; with the lever on they are withheld while the coach's latest reply clicks or drags itself or chose turns mode. `turn_pace`: in three of five traced turn games the coach played about one move per reply; with the lever on its status line gives the measured pace and asks for every sure move in one `ACT`. Each is unit-tested on stand-ins for the agent. **None has been run on a game yet**, so none has a measured effect."""

SURVEY_NOTE = """

  `digit_keys` and `fine_drag` come from a survey of every public notebook and forum topic of the competition (2026-12-30). `digit_keys` is a parser fix and is **on**: the base's own command list offers the model the keys `1 2 ...`, but its parser reads `tap 1` as a count without a key and drops the command. In our traced tower-defence plays the coach wrote `tap 1` to `tap 4` 61 times and none was pressed. `fine_drag` is **switched off**: it plays a drag as the harness's own drag tool does (a 100 ms press, then one pointer move a frame of about 20 pixels) where the base makes six jumps; nothing has measured it. Neither has been run on a game yet."""

LENIENT_NOTE = """

  `ctl_lenient` is ours and is **on**. Replaying the 749 controllers the coach wrote in our traced games showed 26 that the engine refused, that crashed, or that silently lost a key for harmless habits, such as `p.x` on an (x, y) tuple or `hold wd` for `hold w+d`. With the lever 10 are left, and no controller that worked before changes a command. That is a repair; its effect on the score is not measured."""

JIAWEI_NOTE = """

  `think_tiers`, `controller_first` and `ctl_repair` are **switched off**. They are the three changes that set [jiaweiliu159's build](https://www.kaggle.com/code/jiaweiliu159/gga-0429-p0-s3f) apart from the build goodpjw2008 submitted 25 times: jiaweiliu159 reports five leaderboard reads of 0.385, 0.394, 0.393, 0.366 and 0.395 (mean 0.387), goodpjw2008 a mean of 0.366. That is the only public evidence we found of a build above this agent family's average of about 0.36, and it is not a controlled comparison: another account, other days, five reads. We have run none of the three on a game."""

PRACTICE = '''# Research copy only: add the practice games to the harness before anything imports it.
# The games, their score readers and this installer are a third-party dataset (see the note at the top).
import glob
import os
import sys
if os.getenv("KAGGLE_IS_COMPETITION_RERUN", "").strip().lower() in {"1", "true"}:
    raise SystemExit("a research copy with practice games must never be submitted")
_pack = glob.glob("/kaggle/input/**/gga_practice/install.py", recursive=True)[0].rsplit("/gga_practice/", 1)[0]
sys.path.insert(0, _pack)
from gga_practice import install as _practice_install, practice_games as _practice_games
# as_hidden: the agent gets only the description and controls, as for the 28 hidden games
PRACTICE_ROOT = _practice_install(as_hidden=True)
PRACTICE_GAMES = list(_practice_games())
print(len(PRACTICE_GAMES), "practice games installed in", PRACTICE_ROOT, ":", PRACTICE_GAMES)
'''

SWITCHES_MD = """## Our switches
"""

SWITCHES = '''# ---- our switches (they affect ordinary runs only, never a competition rerun) ----------------------------
LOCAL_SCORE = True     # play scored games in this notebook when it is not a competition rerun
SCORE_GAMES = ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]   # the evaluation's order
SCORE_MINUTES = 10     # game minutes per game (the evaluation uses 10)
# Which agent plays them:
#   "router"  the submission's Agent as it is: the four sample games go to their scripted solvers.
#             This is what the public leaderboard sees on these games. No model call is made.
#   "model"   the start step + model agent, with the solvers bypassed. These are the only games we can
#             score locally, so this is our proxy for how the model agent does on the hidden games.
SCORE_AGENTS = ["router", "model"]
SCORE_REPEATS = 1      # runs per game and agent; use 3 or more before believing a difference
SCORE_VIDEO = False    # record the first repeat of each game to /kaggle/working/videos (about 60 MB a game)
SCORE_NEW_AGENT_EACH_REPEAT = False   # True for an agent that remembers earlier games: repeats then start blank
# A/B inside one session: a dict of arm name -> {switch: value}. Repeat r plays arm r % len(arms), so the
# arms alternate and share the machine, the day and the model server. None: no switching.
#   SCORE_ARMS = {"base": {"COVER": False, "QUIET_TAIL": False}, "levers": {}}
# An arm may also set SCORE_GAMES, to play games of its own: {"keys_off": {"DIGIT_KEYS": False, "SCORE_GAMES": ["canvas_td"]}}
SCORE_ARMS = None
# Level seeds. None: every repeat plays the same level of each game (the base's config cell sets GGA_SEED
# to 0 for ordinary runs). A list of integers: pass k of the arms (repeats k*len(arms) to k*len(arms)+len(arms)-1, or repeat k without arms)
# plays seed SCORE_SEEDS[k % len(SCORE_SEEDS)], so the arms of one pass share a level and a difference
# between them is not a difference between levels. The evaluation seeds each game from a secret salt.
SCORE_SEEDS = None
SCORE_TRACE = True     # "model" rows: save the coach's replies, controller events and the mode timeline
MODEL_WAIT_S = 20 * 60  # "model": wait this long after notebook start for the model server, then skip it
'''

HARDWARE = '''# What this run is on. Ordinary runs only: a competition rerun skips it.
import os, subprocess
if os.getenv("KAGGLE_IS_COMPETITION_RERUN", "").strip().lower() not in {"1", "true"}:
    try:
        _gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=30)
        print("GPU:", _gpu.stdout.strip() or f"none reported ({_gpu.stderr.strip()[:200]})")
    except Exception as _exc:
        print("GPU: nvidia-smi could not run:", repr(_exc)[:200])
    print("CPUs:", os.cpu_count())
    print("The base notebook needs the RTX Pro 6000 (96 GB): its server build targets that card.")
'''

BASE_MD = """---

# Base notebook

Everything from here to "Our scoring section" is [GGA Agent 0.429+](__BASE_URL__) by ozertuu, including its own description and credits. __BASE_CHANGES__ Its last cell (the serve cell) is at the very end of this notebook.
"""

SCORING_MD = """---

# Our scoring section

Outside a competition rerun, the cells below play scored games with our readers and print a table. In a competition rerun they do nothing.

How to read the numbers:

- **score** is 0..1 per game, `(best value - floor) / (reference - floor)`, capped at 1, with the references from `games.json`. It is computed by the harness's own code from the value our reader reports.
- The readers are **ours, reconstructed from the game sources**, not the hosts'. Off Line, Blarglike and Asteroid Capitalist read the game's own variables and were checked against the on-screen score. **Cavebots is approximate** (a second or two; a battle still running at the end reads 4 s short, so a perfect run reads 0.99): its state is inside WebAssembly, so the reader times the battle from the picture.
- The dataset's game builds are the originals, without the evaluation's fixes and seeds. Use the numbers to compare versions of the agent, not to predict the leaderboard.
- One run is noisy. Repeat before believing a difference.
- **decision s** is the time `Agent.step` took. Up to about 0.13 s a reply lands on the next decision point; each further 0.2 s costs one more.
"""

SCORING = '''# Outside a competition rerun: play scored games with the agent this notebook serves.
SCORE_ROWS = []
if RERUN or not LOCAL_SCORE:
    print("scoring skipped:", "competition rerun" if RERUN else "LOCAL_SCORE is off")
else:
    try:                                              # nothing here may fail the notebook version
        import importlib.util
        _spec = importlib.util.spec_from_file_location("gga_local_play", "__ROOT__/tools/play.py")
        gga_play = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(gga_play)
        chromium.wait()                                   # the base config cell installs Chromium in the background
        _cwd = os.getcwd()
        try:
            gga_play.setup()                              # installs our readers
            _router = Agent()                             # exactly what the submission serves
            _arms = list((SCORE_ARMS or {}).items())
            _arm_keys = sorted({k for _, _set in _arms for k in _set})
            _arm_base = {k: globals()[k] for k in _arm_keys}      # a misspelt switch fails here, before any game
            _trace_advice, _trace_modes, _trace_rows = [], [], []
            if SCORE_TRACE and "model" in SCORE_AGENTS:
                # Records what the model agent was told and did. It wraps two methods of the agent class for
                # this ordinary run only; a competition rerun never reaches this cell.
                def _traced(_cls):
                    _read, _step = _cls._read_advice, _cls.step
                    def _read_advice(self, out, el, *args, **kwargs):
                        # t: game time of the request; at: game time the reply was read (the agent's clock)
                        _at = getattr(self, "last_elapsed", None)
                        _trace_advice.append({"t": round(float(el), 1), "text": str(out)[:8000],
                                              "at": round(float(_at), 1) if isinstance(_at, (int, float)) and _at == _at and abs(_at) != float("inf") else None})
                        return _read(self, out, el, *args, **kwargs)
                    def _step_traced(self, obs, tools):
                        _act = _step(self, obs, tools)
                        _mode = getattr(self, "mode", "")
                        if not _trace_modes or _trace_modes[-1][1] != _mode:
                            _trace_modes.append([round(float(obs.elapsed_s), 1), _mode])
                        return _act
                    _cls._read_advice, _cls.step = _read_advice, _step_traced
                try:
                    _traced(MODEL_AGENT)
                except Exception as _exc:
                    print("trace not installed:", repr(_exc)[:200])
            for _kind in SCORE_AGENTS:
                if _kind == "model":
                    try:
                        MANAGER.wait_until(MODEL_WAIT_S)
                    except Exception as _exc:             # the server kept exiting
                        print("model server:", repr(_exc)[:200])
                    if MANAGER.state != "ready":
                        print(f"model scoring skipped: the model server is {MANAGER.state!r} "
                              f"{time.time() - NOTEBOOK_START_TIME:.0f} s after notebook start")
                        continue
                elif _kind != "router":
                    print(f"unknown entry in SCORE_AGENTS: {_kind!r}")
                    continue
                for _rep in range(SCORE_REPEATS):
                    if _rep and SCORE_NEW_AGENT_EACH_REPEAT:
                        _router = Agent()
                    # "model": the start step + MODEL_AGENT, without the scripted solvers
                    _agent = _router.fallback if _kind == "model" else _router
                    _arm = _arms[_rep % len(_arms)] if _arms else (None, {})
                    globals().update(_arm_base)
                    globals().update(_arm[1])
                    _seed = (int(SCORE_SEEDS[(_rep // max(1, len(_arms))) % len(SCORE_SEEDS)])
                             if SCORE_SEEDS else None)
                    for _game in SCORE_GAMES:             # one instance plays every game, as in the evaluation
                        _t0 = time.time()
                        _video = (str(WORKING_DIR / "videos" / f"{_kind}_{_game}")
                                  if SCORE_VIDEO and _rep == 0 else None)
                        try:
                            _row = gga_play.play(_game, agent=_agent, minutes=SCORE_MINUTES, video_dir=_video,
                                                 seed=_seed)
                        except Exception as _exc:         # a failed game is reported, the rest still run
                            _row = {"game": _game, "score": None, "error": repr(_exc)[:300]}
                        _row.update(agent_kind=_kind, repeat=_rep, arm=_arm[0], wall_s=round(time.time() - _t0),
                                    notebook_s=round(time.time() - NOTEBOOK_START_TIME))
                        SCORE_ROWS.append(_row)
                        if _kind == "model" and SCORE_TRACE:
                            _model = getattr(_agent, "gemma", None)
                            _trace_rows.append({"game": _game, "repeat": _rep, "arm": _arm[0], "seed": _seed,
                                                "score": _row.get("score"), "raw_best": _row.get("raw_best"),
                                                "best_by_minute": _row.get("best_by_minute"),
                                                "modes": list(_trace_modes), "advice": list(_trace_advice),
                                                "ctl_events": [str(e)[:6000] for e in getattr(_model, "ctl_events", [])],
                                                "motion_counts": getattr(_model, "motion_counts", None),
                                                # the base's running totals of coach calls, up to the end of this game
                                                "coach_stats": dict(globals().get("COACH_STATS") or {})})
                            (WORKING_DIR / "coach_trace.json").write_text(json.dumps(_trace_rows, default=str))
                        del _trace_advice[:], _trace_modes[:]
                        _score = "none" if _row.get("score") is None else f"{_row['score']:.4f}"
                        print(f"{_kind:7s} rep {_rep} {str(_arm[0] or ''):7s} {_game:22s} score {_score}  raw {_row.get('raw_best')}  "
                              f"steps {_row.get('steps')}  decision_s {_row.get('decision_s')}  "
                              f"{_row.get('error', '')}", flush=True)
                        (WORKING_DIR / "local_scores.json").write_text(      # after every game: a crash keeps what was played
                            json.dumps(SCORE_ROWS, indent=1, default=str))
        finally:
            os.chdir(_cwd)
            globals().update(locals().get("_arm_base") or {})     # the serve cell sees the switches as built
    except Exception:
        import traceback
        traceback.print_exc()
        print("scoring failed; the notebook goes on to the serve cell")
'''

TABLE = '''if SCORE_ROWS:
    try:
        import pandas as pd

        _table = pd.DataFrame([{
            "agent": r["agent_kind"] + (f" / {r['arm']}" if r.get("arm") else ""), "game": r["game"],
            "repeat": r.get("repeat", 0),
            "score": r.get("score") or 0.0, "raw best": r.get("raw_best"),
            "final state": (r.get("reading") or {}).get("state"), "decisions": r.get("steps"),
            "late replies": sum(n for k, n in (r.get("lag") or {}).items() if k != "1"),
            "decision s (median / p95 / max)": " / ".join(str(v) for v in (r.get("decision_s") or {}).values()),
            "agent exceptions": r.get("agent_exceptions"), "refused actions": r.get("action_error_count"),
            "best by minute": r.get("best_by_minute"), "error": r.get("error", ""),
        } for r in SCORE_ROWS])
        display(_table.style.format({"score": "{:.4f}"}))
        if _table["repeat"].max() > 0:
            display(_table.groupby(["agent", "game"], sort=False)["score"].agg(["mean", "min", "max", "count"])
                    .style.format("{:.4f}", subset=["mean", "min", "max"]))
        for _kind, _part in _table.groupby("agent", sort=False):
            print(f"{_kind}: mean over {len(_part)} games played {_part['score'].mean():.4f}")
        print("\\n'router' on these four games is what the public leaderboard sees for them (4 of its 16 games; "
              "they are not on the private leaderboard). 'model' is the general agent on the same games: "
              "our only local proxy for the hidden games.")
    except Exception as _exc:
        print('score table failed:', repr(_exc)[:300], '\\nraw rows are in local_scores.json')
'''

SERVE_MD = """---

# Serve (base notebook, unchanged)

In a competition rerun this starts the inference server and the hosts' gateway plays the games. In an ordinary run it writes a placeholder `submission.parquet`, which is what makes the saved version submittable.
"""

FOOTER = """---

## What we measured locally

__LOCAL_RESULTS__

## Next steps this notebook makes possible

1. Run it once on Kaggle and compare the `router` rows with the local numbers above: a difference means the Kaggle rendering or timing differs from a laptop's.
2. Read the `model` rows. Any sample game where the general agent scores near zero is a concrete, repeatable failure to study, on a game whose rules we can read.
3. Change one thing in the agent, rerun, compare `model` rows over several repeats. Submit only what wins there.
"""


def code(src: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": src.rstrip("\n").splitlines(keepends=True)}


def md(src: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def clean(cell: dict) -> dict:
    """A base cell with its source untouched and its outputs dropped."""
    out = {"cell_type": cell["cell_type"], "metadata": {}, "source": cell["source"]}
    if cell["cell_type"] == "code":
        out.update(execution_count=None, outputs=[])
    return out


def credits_table() -> str:
    rows = json.loads((REPO / "tools" / "credits.json").read_text())
    lines = ["| Who | What we use | Source |", "|---|---|---|"]
    for r in rows:
        if "notebook" not in r.get("used_in", ["notebook"]):
            continue
        lines.append(f"| {r['who']} | {r['what']} | {r['source']} |")
    return "\n".join(lines)


def write_credits_file() -> None:
    """CREDITS.md at the repo root, from the same data as the notebook's table."""
    rows = json.loads((REPO / "tools" / "credits.json").read_text())
    lines = ["# Credits", "",
             "Generated from `tools/credits.json` by `tools/build_submission_notebook.py`. Edit the JSON, not this file.", "",
             "This project builds on work that other participants of the Kaggle "
             "[Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent) competition "
             "published. Public Kaggle notebooks are released by their authors under the Apache License 2.0. "
             "The list follows the credits the base notebook itself gives, checked against its cells on "
             f"{BASE_PULLED}. If a credit is missing or wrong, please open an issue.", "",
             "| Who | What we use | Source | Where |", "|---|---|---|---|"]
    where = {"notebook": "submission notebook", "repo": "this repository"}
    for r in rows:
        used = ", ".join(where[u] for u in r.get("used_in", ["notebook"]))
        lines.append(f"| {r['who']} | {r['what']} | {r['source']} | {used} |")
    lines += ["", "## What is ours", "",
              "The score readers (`local_readers/`), the scored runner and batch scorer (`tools/play.py`, "
              "`tools/score_games.py`), the tracer and viewer, the probe agent, the notebook builders, and the "
              "documents under `docs/`. Apache License 2.0.", ""]
    (REPO / "CREDITS.md").write_text("\n".join(lines))


def local_results() -> str:
    path = REPO / "tools" / "local_results.md"
    return path.read_text().strip() if path.exists() else "See the README of our repository."


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("owner", nargs="?", default="KAGGLE_USERNAME", help="Kaggle username for the notebook id")
    ap.add_argument("--name", default="gga-submission", help="notebook slug; anything else builds a research copy")
    ap.add_argument("--title", default=None, help="notebook title on Kaggle (it must match the slug)")
    ap.add_argument("--set", action="append", default=[], metavar="SWITCH=VALUE",
                    help='override a line of the switches cell, e.g. --set SCORE_REPEATS=3')
    ap.add_argument("--out", default=None, help="output folder (default notebooks/gga_submission, "
                                                "or runs/notebooks/<name> for a research copy)")
    ap.add_argument("--base-dir", default=None, help="research copies: a different pulled notebook to build on")
    ap.add_argument("--levers", default=None, metavar="A,B|none",
                    help=f"changes from other public notebooks to apply (tools/levers.py); "
                         f"default: {','.join(LV.DEFAULT) or 'none'}; known: {','.join(LV.LEVERS)}")
    ap.add_argument("--practice-pack", default=None, metavar="OWNER/SLUG",
                    help="research copies: attach this Kaggle dataset of extra scorable games (the GGA practice "
                         "pack or a copy of it) and install it before the base's cells; name its games in "
                         "--set SCORE_GAMES=[...]")
    ap.add_argument("--patch", action="append", default=[], metavar="OLD=>NEW",
                    help="research copies: replace text that occurs exactly once in the base's code cells")
    args = ap.parse_args()
    owner = args.owner
    if (args.base_dir or args.patch or args.practice_pack) and args.name == "gga-submission":
        sys.exit("--base-dir, --patch and --practice-pack are for research copies: give a --name")
    research = args.name != "gga-submission"
    out_dir = Path(args.out) if args.out else (REPO / "runs" / "notebooks" / args.name if research else OUT)
    switches = SWITCHES
    for item in args.set:
        key, _, value = item.partition("=")
        lines = switches.split("\n")
        hits = [i for i, line in enumerate(lines) if line.startswith(key + " = ")]
        if len(hits) != 1:
            sys.exit(f"--set {key}: no such switch")
        comment = lines[hits[0]].partition("#")[2]
        lines[hits[0]] = f"{key} = {value}" + (f"   #{comment}" if comment else "")
        switches = "\n".join(lines)
    base_dir = Path(args.base_dir) if args.base_dir else BASE_DIR
    base_path = base_dir / BASE_FILE if not args.base_dir else next(
        p for p in sorted(base_dir.glob("*.ipynb")) if not p.name.startswith("._"))
    if not base_path.exists():
        sys.exit(f"base notebook not found at {base_path}\nfetch it with:\n"
                 f"  kaggle kernels pull {BASE_REF} -p {BASE_DIR} -m")
    raw = base_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != BASE_SHA256 and not args.base_dir:
        print(f"warning: the base notebook differs from the copy this build was written against\n"
              f"  expected {BASE_SHA256}\n  found    {digest}\n"
              f"check its cells (tools/nb_outline.py) and update BASE_SHA256 and BASE_PULLED", file=sys.stderr)
    base = json.loads(raw)
    cells = base["cells"]
    for item in args.patch:
        old, _, new = item.partition("=>")
        hits = [c for c in cells if c["cell_type"] == "code" and old in "".join(c["source"])]
        if len(hits) != 1 or "".join(hits[0]["source"]).count(old) != 1:
            sys.exit(f"--patch {old!r}: found in {len(hits)} code cells, need exactly one occurrence")
        hits[0]["source"] = "".join(hits[0]["source"]).replace(old, new).splitlines(keepends=True)
    names = LV.DEFAULT if args.levers is None else [n for n in args.levers.split(",") if n and n != "none"]
    if args.base_dir and args.levers is None:
        names = []                       # the levers are written against our base, not against another notebook
    try:
        applied = LV.apply(cells, names)
    except ValueError as exc:
        sys.exit(str(exc))
    all_code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    if "FULL_COMMIT = False" in all_code:
        # found the hard way: such a base starts its model server only in a competition rerun, so an
        # ordinary run waits MODEL_WAIT_S and then scores nothing with the model agent
        sys.exit("this base has FULL_COMMIT = False: add --patch 'FULL_COMMIT = False=>FULL_COMMIT = True'")
    serve = [i for i, c in enumerate(cells)
             if c["cell_type"] == "code" and "GGAInferenceServer().run()" in "".join(c["source"])]
    if len(serve) != 1 or serve[0] != len(cells) - 1:
        sys.exit("the base notebook's serve cell is not its single last cell: review before building")
    text = "\n".join("".join(c["source"]) for c in cells)
    for name in ("RERUN", "MANAGER", "WORKING_DIR", "chromium", "NOTEBOOK_START_TIME", "fallback=StartStepAgent()"):
        if name not in text:
            sys.exit(f"the base notebook no longer defines {name}: the scoring cell needs it")

    if applied:
        taken = [lv for lv in applied if lv.who != "ours"]
        off = [lv for lv in applied if lv.name in LV.BUILT_OFF]
        intro = (f"with {len(taken)} small switchable change{'s' if len(taken) != 1 else ''} taken from other "
                 f"public notebooks"
                 + (f" and {len(applied) - len(taken)} of our own" if len(taken) < len(applied) else "")
                 + (f" ({len(off)} switched off)" if off else "") + " (\"levers\", listed below).")
        rows = ["| Lever | From | What it changes | Switch |", "|---|---|---|---|"]
        rows += [f"| `{lv.name}` | [{lv.who}]({lv.source}) | {lv.summary} | "
                 + (f"**Off.** `{lv.switch} = True` turns it on |" if lv in off
                    else f"`{lv.switch} = False` restores the base |")
                 for lv in applied]
        status = ("- **The agent is the base plus these levers.** Each sits behind its own switch in the agent "
                  "cell, and with the switch off the base's code path runs as before.\n\n" + "\n".join(rows) + "\n\n"
                  + LEVERS_NOTE + (KEEP_BEST_NOTE if any(lv.name == "keep_best" for lv in applied) else "")
                  + (STALL_NOTE if all(any(lv.name == n for lv in applied)
                                       for n in ("echo_break", "probe_guard", "turn_pace")) else "")
                  + (SURVEY_NOTE if all(any(lv.name == n for lv in applied)
                                        for n in ("digit_keys", "fine_drag")) else "")
                  + (JIAWEI_NOTE if all(any(lv.name == n for lv in applied)
                                        for n in ("think_tiers", "controller_first", "ctl_repair")) else "")
                  + (LENIENT_NOTE if any(lv.name == "ctl_lenient" for lv in applied) else ""))
        base_changes = ("It is unchanged except for the levers listed at the top; each changed place is marked "
                        "with a `lever:` comment or the lever's switch.")
    else:
        intro = "copied unchanged."
        status = ("- **The agent code is the base notebook's, unchanged.** Nothing in this notebook changes how "
                  "games are played, so do not expect it to beat the base.")
        base_changes = "It is unchanged."

    def fill(s: str) -> str:
        s = (s.replace("__LEVERS_INTRO__", intro).replace("__LEVERS_STATUS__", status)
             .replace("__BASE_CHANGES__", base_changes))
        return (s.replace("__TITLE__", TITLE).replace("__BASE_URL__", BASE_URL).replace("__BASE_PULLED__", BASE_PULLED)
                .replace("__ROOT__", ROOT).replace("__CREDITS_TABLE__", credits_table())
                .replace("__LOCAL_RESULTS__", local_results()))

    header = fill(HEADER)
    if research:
        header = (f"> **Research copy `{args.name}`: do not submit.** Built for measurement with these switch "
                  f"overrides: `{'`, `'.join(args.set) or 'none'}`. Base: `{base_path.parent.name}`. "
                  f"Patches to the base: `{'`, `'.join(args.patch) or 'none'}`. "
                  f"Levers: `{'`, `'.join(lv.name for lv in applied) or 'none'}`.\n\n") + header
    if args.practice_pack:
        header = (f"> **Practice games.** This copy attaches the dataset "
                  f"[{args.practice_pack}](https://www.kaggle.com/datasets/{args.practice_pack}): the GGA Practice "
                  f"Pack by teddybrown414 (14 open-licence browser games with score readers in the harness's "
                  f"format), or a copy of it with fixes. Its installer builds a writable twin of the harness in "
                  f"`/tmp` and registers the readers; the competition data is not changed. These games are "
                  f"never leaderboard games, and their reference scores are the pack author's estimates.\n\n") + header
    out = [md(header), md(fill(CREDITS)), md(fill(RULES)), md(SWITCHES_MD), code(switches), code(HARDWARE)]
    if args.practice_pack:
        out.append(code(PRACTICE))
    out.append(md(fill(BASE_MD)))
    out += [clean(c) for c in cells[:-1]]
    out += [md(SCORING_MD),
            code(f"import os\nfor _sub in ('local_readers', 'tools'):\n"
                 f"    os.makedirs(f'{ROOT}/{{_sub}}', exist_ok=True)")]
    for src, dst in EMBED:
        out.append(code(f"%%writefile {ROOT}/{dst}\n{(REPO / src).read_text()}"))
    out += [code(fill(SCORING)), code(TABLE), md(SERVE_MD), clean(cells[-1]), md(fill(FOOTER))]

    nb = {"cells": out, "nbformat": 4, "nbformat_minor": 5,
          "metadata": base.get("metadata", {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                             "name": "python3"}})}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{args.name}.ipynb").write_text(json.dumps(nb, indent=1))
    base_meta = json.loads((base_dir / "kernel-metadata.json").read_text())
    title = args.title or ("GGA submission" if not research else args.name.replace("-", " "))
    meta = {"id": f"{owner}/{args.name}", "title": title, "code_file": f"{args.name}.ipynb",
            "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
            "enable_internet": False,
            "dataset_sources": base_meta.get("dataset_sources", []) + ([args.practice_pack] if args.practice_pack else []),
            "kernel_sources": base_meta.get("kernel_sources", []),
            "competition_sources": base_meta.get("competition_sources", ["generalist-gaming-agent"]),
            "model_sources": base_meta.get("model_sources", [])}
    # The accelerator is copied; the base's docker_image pin is not. Pushed through the API, that pin
    # (gcr.io/kaggle-images/python@sha256:...) gave a session with 48 CPUs and no GPU driver.
    if "machine_shape" in base_meta:
        meta["machine_shape"] = base_meta["machine_shape"]
    (out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=1))
    if not research:
        write_credits_file()
    print(out_dir / f"{args.name}.ipynb", f"({len(out)} cells, {len(cells)} from the base)")


if __name__ == "__main__":
    main()
