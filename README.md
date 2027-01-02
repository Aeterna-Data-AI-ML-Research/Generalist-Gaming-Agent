# Generalist Gaming Agent

Tools, score readers and notebooks for the Kaggle competition [Generalist Gaming Agent](https://www.kaggle.com/competitions/generalist-gaming-agent): one offline agent plays 32 unfamiliar real-time browser games for 10 minutes each, from pixels, and is scored against human references.

**Status (2026-12-30): early.** Two submissions have been made. The first was the unchanged public stack, to establish a baseline: 0.357 on the public leaderboard (rank 1,568 of 3,903 on 2026-12-29). The second, on 2026-12-29, is the same stack with the five changes described below; it scored 0.362, within submission noise of the first. What works today is the measurement tooling. The agent in the submission notebook is another participant's public notebook with five small switchable changes; four show no measurable effect and one repairs a failure we found by tracing the model's replies ([research log](docs/RESEARCH_LOG.md), F21 and F23). None has been shown to raise the score. A survey of every public notebook and forum topic found no published change that is shown to raise it either; the notebook in this repository now also carries a repair for dropped number-key presses, not yet submitted.

## What is here

| Path | What it is | State |
|---|---|---|
| [`local_readers/`](local_readers/__init__.py) | Score readers for the four public sample games. The public dataset ships none, so local runs are otherwise unscored. | Checked against on-screen scores; Cavebots is approximate |
| [`tools/play.py`](tools/play.py), [`tools/score_games.py`](tools/score_games.py) | Play one game, or several, with a score, on the competition's own harness | Working; self-test reproduces exactly |
| [`agents/`](agents/) | A probe agent for timing and determinism experiments, and a tracer that records what the agent saw and did | Working |
| [`tools/make_viewer.py`](tools/make_viewer.py) and friends | A frame-by-frame viewer for traces, a latency table, trace comparison | Working |
| [`notebooks/gga_local_scoring/`](notebooks/gga_local_scoring/) | Kaggle notebook: scores any agent on the sample games. Cannot be submitted. | Run on Kaggle: the reader self-test matched all four stored values |
| [`notebooks/gga_submission/`](notebooks/gga_submission/) | Kaggle notebook: the best public agent stack, five switchable changes from other public notebooks, one of our own (switched off until measured), and in-notebook scoring | Run on Kaggle (RTX Pro 6000). Submitted on 2026-12-28 without the changes (public score 0.357) and on 2026-12-29 with them (pending) |
| [`third_party/`](third_party/README.md) | Other participants' scripted solvers for the sample games, unchanged, for measurement | See credits |
| [`docs/`](docs/) | The plan, measured facts about the harness, the rules checklist, a survey of public notebooks, and the [research log](docs/RESEARCH_LOG.md) | Current as of the date above |

## Results so far

All local, on the competition's public harness (v0.1.3-266, agent API 1.3), on an Apple M3 Pro, CPU only. Scores are normalized 0..1 exactly as the evaluation does it (best value during the run, mapped between the floor and the human reference in `games.json`), from **our** readers. They compare agents; they do not predict the leaderboard.

| Agent | Off Line | Blarglike | Cavebots | Asteroid Capitalist | Mean |
|---|---|---|---|---|---|
| No input at all | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| The public scripted solvers (huikang), 10 min each | 1.00 (raw 2,167; reference 781) | 1.00 (raw 8,932; reference 902) | 0.71 (428 s of 600), 4 runs of 4 | 1.00 in a clean run (7,580 dollars; reference 5,760); 0.73 in a run with many late replies | 0.93 with the clean Asteroid Capitalist run |

- **The Cavebots solver loses at 7 minutes 8 seconds in every 10-minute run here** (4 of 4). The recording shows the game's own Defeat screen with "Game duration 00:07:08". Its notebook says "at or near 1.0". One slower 8-minute run survived past that point, so the outcome depends on timing and may differ on Kaggle.
- **The Asteroid Capitalist solver is sensitive to late replies**: 1.00 with 1 late reply, 0.73 with 156 (other work was running on the laptop). One run each way, so this is the likely cause, not a proven one.
- These four games are 4 of the 16 on the public leaderboard, so each tenth of a point on one of them is worth about 0.006 there. They are not on the private leaderboard.

On Kaggle's RTX Pro 6000 machine, in the notebooks' own scoring section (10 minutes a game):

| Agent | Off Line | Blarglike | Cavebots | Asteroid Capitalist | Mean |
|---|---|---|---|---|---|
| The public scripted solvers | 1.00 | 1.00 | 0.99 | 1.00 | 1.00 |
| The public model agent (Qwen3.8-Flash-Next), solvers bypassed, mean of 4 passes | 0.07 | 0.00 | 0.59 (0.30 to 0.89) | 0.21 | 0.22 |
| Random input (laptop, 3 passes), for scale | 0.05 | 0.00 | 0.34 (0.20 to 0.46) | 0.06 | 0.11 |

- **The model agent is clearly above random input on one of the four games** (Asteroid Capitalist). It plays many short attempts at the same low skill; it is not stuck.
- **Identical passes differ a lot**: the four-game mean has a standard deviation of about 0.06, mostly from Cavebots. A public variant we tested ("B2 + looks") was not better than the base.
- The private leaderboard has none of the scripted games, so the second row is the one that matters. See the [research log](docs/RESEARCH_LOG.md).

Things we measured about the harness that change how an agent should be built ([docs/HARNESS_FACTS.md](docs/HARNESS_FACTS.md)):

- The game runs on a virtual clock at 20 frames a second with a decision point every 200 ms. A reply that takes up to about 130 ms lands on the next decision point; 145 to 220 ms costs one more; 900 ms costs four to five.
- Runs are deterministic: the same inputs at the same frames gave pixel-identical pictures on 299 of 299 frames.
- A `sequence` action is an open-loop program of up to 200 steps at frame granularity, and a later action replaces what is left of it. Slow thinking can therefore drive fast play.
- The score is the best value reached during the run, not the final one.

## Quick start

You need Python 3.12 and to have joined the competition on Kaggle (the data is not in this repository and may not be redistributed).

```bash
python -m venv .venv && . .venv/bin/activate
make install
```

Download the competition data and unpack it so that `data/gga_dataset/gga/protocol.py` exists (or set `GGA_ROOT` to its folder):

```bash
kaggle competitions download -c generalist-gaming-agent -p data
```

```bash
unzip -q data/generalist-gaming-agent.zip -d data/gga_dataset
```

Check the readers (about 8 minutes; every line should end in `matches`):

```bash
make selftest
```

Score an agent on the four sample games, 10 game minutes each:

```bash
python tools/score_games.py --agent third_party/huikang_solvers/scripted_agent.py --minutes 10
```

Record and look at a run:

```bash
GGA_TRACE_DIR=$PWD/runs/demo python tools/play.py --game off_line --agent agents/probe_agent.py --minutes 1
```

```bash
python tools/make_viewer.py runs/demo/game_00
```

On macOS the browser runs headless. On Linux, run under Xvfb (`DISPLAY=:99`) as the evaluation does, or set `GGA_HEADLESS=1`.

## The score readers

Each reader plugs into the harness's own mechanism (`gga.state.Reader`): it pins a game file by SHA-256 and appends JavaScript that reports `{state, value}`. The harness polls it every animation frame, keeps the best value and normalizes it.

| Game | Value | How it was checked | Confidence |
|---|---|---|---|
| Off Line | the game's score variable, as displayed | on-screen "Score: 3" | exact |
| Asteroid Capitalist | the game's dollars variable | on-screen "$ 960" | exact |
| Blarglike | the game's own floor and nutrients, multiplied | on-screen "Score: 2" | exact |
| Cavebots | battle length timed from the picture | the game's own "Game duration 00:01:30" | within a second or two |

Cavebots keeps its state inside WebAssembly, so its real clock cannot be read. A battle still running when the episode ends reads 4 s short (a perfect run reads 0.99), and a won battle is not recognised as the full 600.

These are reconstructions from the game sources, not the organisers' readers, and the public game builds lack the evaluation's fixes and seeds.

## The Kaggle notebooks

Both are build outputs: edit the sources, then `make notebooks KAGGLE_USER=<your username>`.

- **`gga-local-scoring`** needs only the competition data and a CPU. Put an agent in its `agent.py` cell and run all. It has no inference-server cell, so it cannot be submitted.
- **`gga-submission`** is [GGA Agent 0.429+](https://www.kaggle.com/code/ozertuu/gga-agent-0-429) by ozertuu with our scoring section added before its serve cell. Its agent code is the base's except for five small "levers" taken from other public notebooks ([`tools/levers.py`](tools/levers.py), surveyed in [docs/PUBLIC_NOTEBOOKS.md](docs/PUBLIC_NOTEBOOKS.md)); each has a switch that restores the base, and `--levers none` builds the base byte for byte, which is what was submitted on 2026-12-28. A sixth lever, `keep_best`, is our own and is built in switched off: it puts the best-earning coach-written controller back when the ones that replaced it earn far less. Measured on eight practice games on 2026-12-29 it acted in 2 of 16 games and raised no score, so it stays off ([docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md), F28). Three more of our own are built in switched off and not yet run on a game: `echo_break` (the model repeating one reply word for word), `probe_guard` (blind unstick clicks in games that are meant to stand still) and `turn_pace` (one move per reply in turn mode). They come from sorting where 46 traced practice games stopped gaining points (research log, F34 to F43). A survey of all 557 public notebooks and the forum on 2026-12-30 ([docs/PUBLIC_NOTEBOOKS.md](docs/PUBLIC_NOTEBOOKS.md), last section; research log F44 to F49) added five more: `digit_keys`, switched on, repairs a defect of the base that threw away every number-key press the model made (61 in our traced tower-defence plays); `fine_drag` (drags in small steps) and three changes from jiaweiliu159's build, the only public one whose repeat leaderboard reads sit above this family's average (`think_tiers`, `controller_first`, `ctl_repair`), are built in switched off and have not been run on a game. `ctl_lenient` (ours, on; log F50) accepts four harmless habits of the model's controller code that the base refused or silently misread; [`tools/replay_controllers.py`](tools/replay_controllers.py) replays traced controllers to check such changes without a GPU. Measured over three passes on the sample games and in a same-session A/B, the first four make no difference we can detect, in either direction. The fifth, `code_unlabelled`, stops the stack from silently dropping controllers the model writes without a `CODE:` label, which happened in 4 of 10 traced games of one sample game; its effect on the score is not measured ([docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md), day 2). On an ordinary "Save & Run All" it plays the sample games twice, once as the submission would (scripted solvers) and once with the model agent and the solvers bypassed, and prints both. In a competition rerun our cells do nothing. Building it needs the base notebook: `kaggle kernels pull ozertuu/gga-agent-0-429 -p data/public_notebooks/ozertuu_gga-agent-0-429 -m`.

Research copies for measurement (other switch values, another base notebook, small patches) come from the same script, for example `python tools/build_submission_notebook.py USER --name gga-research-a --set SCORE_REPEATS=3`. They are written to `runs/notebooks/` and are not meant to be submitted.

What to expect from submitting it: the base's score, which is about 0.36 to 0.37 on average rather than the 0.429 in its title ([docs/PUBLIC_NOTEBOOKS.md](docs/PUBLIC_NOTEBOOKS.md)). It is a measured starting point, not an improvement.

## Competition rules

[docs/RULES_COMPLIANCE.md](docs/RULES_COMPLIANCE.md) maps the rules to this repository. The points that need a person:

- **Sharing.** Code may be shared only within a team or publicly with all participants on the competition forum. This repository is public; link it in the forum.
- **Data.** The competition dataset must not be redistributed. It is git-ignored here; keep it that way.
- **Licence.** The rules ask for MIT on a submission's source. This repository and the public notebooks it builds on are Apache 2.0. Ask the hosts before selecting a final submission.
- **Submissions** are limited to one a day and are always a manual, deliberate step.

## Layout

```
agents/         probe agent and tracer
local_readers/  score readers for the sample games
tools/          play, score, trace tools, notebook builders
notebooks/      built Kaggle notebooks with their metadata
third_party/    other participants' code, unchanged
docs/           plan, harness facts, rules checklist, public-notebook survey
tests/          unit tests (those needing the dataset are skipped without it)
data/           competition data and pulled notebooks (git-ignored)
runs/           run outputs (git-ignored)
```

## Credits and licence

This project builds on the published work of many competition participants; see [CREDITS.md](CREDITS.md) and [NOTICE](NOTICE). Licensed under the [Apache License 2.0](LICENSE). The competition's harness and games belong to their authors and are not included.

Contributions: see [CONTRIBUTING.md](CONTRIBUTING.md).
