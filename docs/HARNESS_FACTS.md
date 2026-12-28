# Harness facts (M0)

Verified 2026-12-28 against harness `v0.1.3-266-g5069720`, agent API 1.3.
Each fact is marked **[measured]** (we ran an experiment; traces in `runs/m0/`) or **[code]** (read in the harness source, file named).

Local setup: Python 3.12 venv at `~/.venvs/gga` (on the internal disk; the project volume is exFAT and cannot hold a venv), `playwright==1.60.0`, headless Chromium, run from `data/gga_dataset/`:

```bash
GGA_HEADLESS=1 python -m gga.game --game off_line --agent $PWD/agents/probe_agent.py --minutes 1
```

All four sample games render and run at real time on the M3 Pro, headless, including the two WebGL games. **[measured]**

---

## 1. Time

- The game runs on a virtual clock: 20 frames per game second, held to real time, never faster. A slow machine renders the same frames more slowly. **[code: `gga/lockstep.py`]**
- A decision point (grid point) comes every 4 frames, 200 ms. **[measured]** 299 decisions in a 60 s episode when every reply is immediate.
- The observation of grid frame `4k` is handed out one frame later (frame `4k+1`), because the harness waits for the picture. **[measured]** `run_frame − obs.frame = 1` for an instant reply.

### Reply delay → when it takes effect **[measured, `runs/m0/lat`]**

| Reply delay (handout to reply) | Takes effect | Total delay from the frame we saw |
|---|---|---|
| up to about 135 ms | next grid point | 200 ms |
| about 145 to 335 ms | one point later | 400 ms |
| about 345 to 535 ms | two points later | 600 ms |
| 900 ms | five points later | 1,000 ms |

- The boundary sits between 135 and 145 ms locally (at 135 ms, 2 of 30 replies were already late). On Kaggle the gRPC transport in both directions comes out of the same budget; the starter's own comment says "about 130 ms". **Unmeasured on Kaggle: to do in M1.**
- The minimum closed-loop delay is therefore 200 ms: we see frame `4k`, and the earliest our reaction can apply is frame `4k+4`. A controller must predict at least 4 frames ahead.
- A late reply is never dropped, only delayed. **[measured]**
- The rule in code: `counted = max(frames run, frames at handout + floor(latency × 20))`, effect at the first grid point after `counted`. Wall-clock latency counts even if the game renders slowly. **[code: `gga/game.py` `counted_frame`, `effect_point`]**

## 2. Actions

- `sequence` gives frame-level open-loop control: steps of `duration_frames` 1 or more, up to 200 steps. A program of 3-frame steps alternating two keys showed exactly the predicted key at every grid point. **[measured, `runs/m0/seq`]**
- `skip` leaves the running program untouched. Every other reply replaces what is left of it and releases keys it would have released. **[measured]** `wait` at step 13 replaced the sequence; `last_action.replaced` reported the released key.
- A program's last state stays held for 10 s after it ends, then everything is released. `skip` does not extend this. **[code: `gga/inputs.py` `WATCHDOG_S`]**
- At most 8 keys held at once. A refused reply changes nothing; the reason arrives in the next `obs.last_action`. **[code: `gga/protocol.py`]**
- `wait` without `duration_ms` is refused. **[code: tool schema]**
- If an input makes the page navigate away, the game is reloaded from its start (about 5 s of game time lost) and `last_action.dropped` says so. **[code: `gga/game.py` `_recover`]**

## 3. Observations

- `obs.frames`: the 4 frames since the previous grid point, full size. `obs.history`: up to 8 earlier frames since our previous observation, only present when a reply was late. **[measured]** `n_frames = 4` every step.
- Frame size is the viewport: 1600×1000 by default, per-game overrides exist (Off Line 640×640, Cavebots 1600×900). Pixels are action coordinates. **[measured]**
- JPEG payload per frame: 12 KB (Off Line) to 448 KB (Blarglike). Full decode on this machine: 0.6 to 8.5 ms. A 1/8-scale grey draft decode: 0.1 to 4.4 ms. **[measured]**
- For hidden games `obs.info` has: description, controls, remaining_s, width, height, fps, grid_frames, watchdog_frames, max_keys, max_steps. No game id, title or genre. **[code: `kaggle_evaluation/gga_gateway.py` `_serialize_observation`]**
- A new game shows as `obs.elapsed_s` dropping back near 0. **[measured]**

## 4. Determinism

- Same actions at the same frames give pixel-identical pictures: two 60 s runs of a frame-indexed policy matched on 299 of 299 frames. **[measured, `runs/m0/det_a`, `det_b`]**
- Any stall in our own code breaks this. With trace files written synchronously to the exFAT volume, one write took 1.05 s, the reply landed 5 grid points late and the two runs diverged from step 2. The tracer now writes on a background thread. **[measured]**
- `Math.random` and `crypto` are seeded per game from `crc32("<salt>:<game_id>")`. The organisers can rotate the salt between phases, so do not rely on a specific random layout. **[code: `gga_gateway.py` `_game_seed`]**
- Audio, video elements and Web Workers are outside the virtual clock. Games that depend on audio timing may misbehave (this explains the forum report that `pulsegrid` never starts). **[code: `gga/lockstep.py`]**

## 5. Scoring

- **The public dataset ships no score readers. Local runs return `score: null`.** We must write our own reader for every local game. **[measured; code: `gga/readers/__init__.py`]**
- The score is read from the game's own state by injected JavaScript, never from pixels. **[code: `gga/state.py`]**
- **The score is the best value reached during the run, sampled every animation frame, not the final value.** Dying or restarting after a peak costs nothing but time. **[code: `gga/state.py` `OBSERVER_JS`, `gga/game.py` `_merge`]**
- Normalisation: `(value − floor) / (reference − floor)`, clamped to [0, 1]. Minimise-type games (lap times) use `reference / value`. **[code: `gga/scoring.py`]**
- Sample-game references: Asteroid Capitalist 5,760 dollars; Blarglike 902 (floor 1); Cavebots 600 s survival; Off Line 781. **[code: `games.json`]**
- Local sample games are "the original game builds, without the evaluation's game fixes and fixed engine seeds", so behaviour can differ from the evaluation. **[code: `submission/agent.py` docstring]**

### Local scoring (added after M0)

We now have our own readers for the four sample games in `local_readers/`, plugged into the harness's reader mechanism. Run a scored game with `tools/play.py`, several with `tools/score_games.py`.

| Game | What the reader reads | Checked against | Confidence |
|---|---|---|---|
| Off Line | the game's `score` variable, as shown on screen (`floor(score / 10)`) | on-screen "Score: 3" | exact |
| Asteroid Capitalist | the game's `x.score` (dollars), exposed through one patched line | on-screen "$ 960" | exact |
| Blarglike | the game's own floor and nutrients variables, multiplied | on-screen "Score: 2" | exact |
| Cavebots | battle length timed from the picture (resource bar visible), minus 4 s | the game's own "Game duration 00:01:30" | approximate, a second or two |

- Cavebots keeps its state inside WebAssembly and exposes nothing to the page, so its real battle clock cannot be read. A battle still running at the end of the episode reads 4 s short, and a won battle is not recognised as the full 600. **[measured]**
- `tools/score_games.py --selftest` replays a scripted probe on each game and compares with stored values (3, 2, 90, 960). They reproduced exactly on repeated runs. **[measured, `runs/readers/selftest`]**
- An agent that sends no input scores 0 on all four: none of them starts by itself. **[measured]**
- These are our reconstructions, not the organisers' readers, and the dataset's builds lack the evaluation's game fixes. Use the numbers to compare agents, not to predict the leaderboard.

More findings from reading the game sources:

- Off Line lays the same course on every attempt (a constant seed, reset at each restart). Within one episode, what killed the agent in attempt 1 is in the same place in attempt 2. **[code: `script.js` `courseSeed`]**
- Blarglike's score is 1 at the start (floor 1 × 1 nutrient), which is why `games.json` gives it a floor of 1. **[code]**
- A scripted probe that only sweeps its aim while firing earned 960 dollars in 90 s on Asteroid Capitalist (0.17 of the human reference). **[measured]**
- The evaluation's readers come with an in-game pause policy (`gga.readers.pause`, withheld). We do not know what it does; assume pausing a game is not a way to buy thinking time. **[code: `gga/browser.py`]**

## 6. The evaluation run

- Games are played in a fixed order: sorted by `sha256("gga-order-v1:<game_id>")`. Same order every run, for every team. Among the sample games: Off Line, Blarglike, Cavebots, Asteroid Capitalist. **[code: `gga_gateway.py`; order computed]**
- One `Agent` instance for the whole run, so memory carries across games in that fixed order. **[code]**
- Each game gets a wall-clock slice of 840 s (600 s of play plus 240 s slack). 32 slices total 7.47 h inside an 8 h budget. **[code]**
- A decision over 90 s ends that game on Kaggle (it keeps its best score so far). Locally it only plays `skip`. **[code]**
- An exception in `step()` plays `skip`. **[code]**
- The agent must be loaded and listening within 15 minutes. The gateway waits for a ready check before game 1's clock starts. **[code]**
- A game that crashes on the harness side is replayed once. Agent faults are not replayed. **[code]**

---

## What this changes in the plan

1. **Reply budget is about 130 ms including transport.** Anything slower than that pays 200 ms per step. Decoding a full 1600×1000 frame is affordable (under 10 ms); a model call is not. The controller must be code.
2. **Best-so-far scoring rewards risk.** Many short aggressive attempts beat one careful run in games where the score resets on death. In games where the score can go down (money), the peak still counts.
3. **Fixed game order** makes cross-game memory (M7) reproducible, and means the same games always benefit from it.
4. **M2 is bigger than planned:** every local game needs a hand-written score reader. The harness has a ready mechanism for it (`gga.state.Reader`, hooks pinned by sha256). Done for the four sample games; a plain JavaScript game takes minutes, a WebAssembly game needs a picture-based fallback.
5. **Our own code must never stall.** No synchronous disk or network I/O in `step()`. The naive opening (Space, Enter, centre click) failed to start 2 of the 4 sample games (Asteroid Capitalist: Play button is off-centre; Cavebots: ended up in a settings screen), which is the "never started" failure class from M3.

## Open, to measure in M1

- Transport overhead per decision on Kaggle (observation payload is up to about 1.8 MB for four frames).
- Model server startup time on the Kaggle GPU.

## Tools built

| File | Purpose |
|---|---|
| `agents/gga_trace.py` | Per-step trace writer (background thread). Enable with `GGA_TRACE_DIR`. |
| `agents/probe_agent.py` | Experiment agent: `PROBE_MODE=script`, `latency`, `sequence`, `idle`. |
| `tools/make_viewer.py` | Builds `viewer.html` in a trace folder: scrub through decisions, see frame, action, think time, when the reply took effect. |
| `tools/compare_traces.py` | Frame-by-frame comparison of two traces. |
| `tools/latency_table.py` | Reply delay versus grid points lost. |
| `tools/contact_sheet.py` | Contact sheet of frames from several traces. |
| `local_readers/` | Our score readers for the four sample games. |
| `tools/play.py` | Play one game with a score. |
| `tools/score_games.py` | Score an agent on several games; `--selftest` checks the readers. |
| `tools/ctx.py` | Search a minified source file with context. |
| `tools/build_scoring_notebook.py` | Builds `notebooks/gga_local_scoring/gga-local-scoring.ipynb` from the files above. |
