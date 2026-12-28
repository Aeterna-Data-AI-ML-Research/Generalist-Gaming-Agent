"""Build the submission notebook: the best public stack, plus our in-notebook scoring.

    python tools/build_submission_notebook.py [kaggle-username]
    python tools/build_submission_notebook.py USER --name gga-research-a --set SCORE_REPEATS=3   # a research copy

Reads the base notebook (a public Kaggle notebook, Apache 2.0, pulled into
data/public_notebooks/) and writes notebooks/gga_submission/gga-submission.ipynb
with a kernel-metadata.json for `kaggle kernels push`.

What the output is:

  1. our header: what the notebook is, its status, credits, rules checklist;
  2. our switches (one code cell);
  3. the base notebook's cells, byte for byte, under their own credits;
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

TITLE = "GGA submission: public 0.429 stack + in-notebook scoring"

HEADER = """# __TITLE__

A complete submission notebook for the [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent) competition, made of two parts:

1. **The agent** is the public notebook [GGA Agent 0.429+](__BASE_URL__) by **ozertuu**, copied unchanged (pulled __BASE_PULLED__). It is itself built from many participants' work; every one of them is credited below.
2. **In-notebook scoring** is ours. The competition dataset ships no score readers, so a saved version of any public notebook plays nothing and reports no score: the only number available is the leaderboard, once a day. This notebook adds score readers for the four sample games and, on every ordinary "Save & Run All", plays them with the same `Agent` object the submission serves and prints a score per game.

## Status: read before submitting

- **The agent code is the base notebook's, unchanged.** Its expected public score is whatever that notebook scores when resubmitted, and that is lower than its title. The title says 0.429; in [goodpjw2008's study](https://www.kaggle.com/code/goodpjw2008/gga-many-versions-no-clear-gain), 68 submissions of 19 versions of this stack averaged 0.362 with a standard deviation of 0.019, and no version was distinguishable from another. Expect about 0.36 to 0.37, and do not expect this notebook to beat the base: nothing in it changes how games are played.
- **Why no further public "levers" were added.** We compared five other top public notebooks with the base. None reports a gain over it that is larger than that submission noise, so adding their changes would add risk without evidence. The survey is in `docs/PUBLIC_NOTEBOOKS.md` in our repository.
- **What it adds is measurement**, which is what is needed to beat the base: a way to see, per game and before spending a submission, whether a change helps.
- **Not yet run on Kaggle GPU hardware in this combined form.** The added cells were tested locally with the scripted solvers; the model path is the base notebook's.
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

This notebook stands on other participants' published work. Public Kaggle notebooks are released by their authors under the Apache License 2.0; this notebook is released under the same licence. The agent cells below are reproduced unchanged and keep their original source comments.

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
| No hand labelling or human prediction of the test data (C.4.b) | Nothing here encodes a hidden game. The only game-specific code is for the four public sample games, which are not in the private set. |
| Runtime: 15 min to start serving, 90 s per decision, 9 h per run | Inherited from the base notebook (it serves by 13.5 min whether or not the model is ready). Our scoring cells are skipped in a competition rerun, so they cannot delay the start. |
| Score readers | Used for local evaluation only. In the evaluation the games run in the hosts' container, which the agent cannot reach; the agent sees pixels and sends inputs. |
| Licence (B.5, C.6.b: MIT for the submission's source) | **Open point.** Code from other participants' notebooks is Apache 2.0 and not ours to relicense. Ask the hosts before selecting a final submission. |
| Submission limit: one per day | Submitting is a manual step. |
"""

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

Everything from here to "Our scoring section" is [GGA Agent 0.429+](__BASE_URL__) by ozertuu, unchanged, including its own description and credits. Its last cell (the serve cell) is at the very end of this notebook.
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
                    _agent = _router.fallback             # the start step + MODEL_AGENT, without the scripted solvers
                elif _kind == "router":
                    _agent = _router
                else:
                    print(f"unknown entry in SCORE_AGENTS: {_kind!r}")
                    continue
                for _rep in range(SCORE_REPEATS):
                    for _game in SCORE_GAMES:             # one instance plays every game, as in the evaluation
                        _t0 = time.time()
                        _video = (str(WORKING_DIR / "videos" / f"{_kind}_{_game}")
                                  if SCORE_VIDEO and _rep == 0 else None)
                        try:
                            _row = gga_play.play(_game, agent=_agent, minutes=SCORE_MINUTES, video_dir=_video)
                        except Exception as _exc:         # a failed game is reported, the rest still run
                            _row = {"game": _game, "score": None, "error": repr(_exc)[:300]}
                        _row.update(agent_kind=_kind, repeat=_rep, wall_s=round(time.time() - _t0),
                                    notebook_s=round(time.time() - NOTEBOOK_START_TIME))
                        SCORE_ROWS.append(_row)
                        _score = "none" if _row.get("score") is None else f"{_row['score']:.4f}"
                        print(f"{_kind:7s} rep {_rep} {_game:22s} score {_score}  raw {_row.get('raw_best')}  "
                              f"steps {_row.get('steps')}  decision_s {_row.get('decision_s')}  "
                              f"{_row.get('error', '')}", flush=True)
                        (WORKING_DIR / "local_scores.json").write_text(      # after every game: a crash keeps what was played
                            json.dumps(SCORE_ROWS, indent=1, default=str))
        finally:
            os.chdir(_cwd)
    except Exception:
        import traceback
        traceback.print_exc()
        print("scoring failed; the notebook goes on to the serve cell")
'''

TABLE = '''if SCORE_ROWS:
    try:
        import pandas as pd

        _table = pd.DataFrame([{
            "agent": r["agent_kind"], "game": r["game"], "repeat": r.get("repeat", 0),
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
    ap.add_argument("--patch", action="append", default=[], metavar="OLD=>NEW",
                    help="research copies: replace text that occurs exactly once in the base's code cells")
    args = ap.parse_args()
    owner = args.owner
    if (args.base_dir or args.patch) and args.name == "gga-submission":
        sys.exit("--base-dir and --patch are for research copies: give a --name")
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

    def fill(s: str) -> str:
        return (s.replace("__TITLE__", TITLE).replace("__BASE_URL__", BASE_URL).replace("__BASE_PULLED__", BASE_PULLED)
                .replace("__ROOT__", ROOT).replace("__CREDITS_TABLE__", credits_table())
                .replace("__LOCAL_RESULTS__", local_results()))

    header = fill(HEADER)
    if research:
        header = (f"> **Research copy `{args.name}`: do not submit.** Built for measurement with these switch "
                  f"overrides: `{'`, `'.join(args.set) or 'none'}`. Base: `{base_path.parent.name}`. "
                  f"Patches to the base: `{'`, `'.join(args.patch) or 'none'}`.\n\n") + header
    out = [md(header), md(fill(CREDITS)), md(fill(RULES)), md(SWITCHES_MD), code(switches), code(HARDWARE), md(fill(BASE_MD))]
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
            "dataset_sources": base_meta.get("dataset_sources", []),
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
