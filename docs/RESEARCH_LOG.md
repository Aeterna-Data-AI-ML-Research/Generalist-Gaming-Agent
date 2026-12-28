# Research log

Newest entry first. Each entry says what was asked, how it was run, what came out, and what it changes. Protocols and decision rules are written before the runs.

---

## Night 1 (2026-12-28 to 29): how good is the public model agent on games we can score, and how noisy is that?

### Why this first

Every public result is a leaderboard read with a standard deviation of about 0.02 between identical submissions (goodpjw2008, 68 submissions). At one submission a day, that cannot separate a good change from a bad one. Until tonight nobody outside the hosts could score the model agent on a real competition game. We can, on the four sample games. Before testing any idea we need two numbers: the model agent's score on each of those games, and how much that score moves between identical runs.

### Questions

1. **Baseline.** With the scripted solvers bypassed, what does the public model agent (base: `ozertuu/gga-agent-0-429`) score on each sample game in 10 minutes?
2. **Noise.** How far apart are three identical runs of it, per game?
3. **Failure modes.** In the recordings, what stops it on each game: never starts, starts and dies, loops, plays but slowly?
4. **One candidate.** Does the public variant with the best (weak) evidence, goodpjw2008's "B2 + looks", differ from the base on these games by more than the noise?
5. **The solvers.** Do the scripted solvers reach 1.0 on Kaggle hardware, as their notebook says? Locally they gave 1.00, 1.00, 0.71 and 0.73.

### Protocol

- Kaggle, RTX Pro 6000, internet off, private notebooks built by `tools/build_submission_notebook.py`.
- Games: the four sample games in the evaluation's order, 10 game minutes each. One agent instance plays all games of a pass, as in the evaluation.
- Agent: the start step plus the model agent (`SCORE_AGENTS=["model"]`), 3 passes (`SCORE_REPEATS=3`), first pass recorded on video.
- Arm A, `gga-research-a`: the base, unchanged.
- Arm B, `gga-research-b`: goodpjw2008's notebook with its lab switched off (`LAB_ON = False`), which leaves their six small changes and "looks". Known confound: their server is configured for 4 concurrent requests, the base for 2.
- Scores come from our readers. Cavebots is approximate.

### Decision rule (fixed in advance)

- For one game, call the arms different only if their three-run ranges do not overlap.
- For the mean over the four games, call the arms different only if the gap is larger than twice the pooled standard deviation of the repeats.
- Anything else is "no evidence of a difference" and the candidate is shelved, not adopted.
- Whatever the result, four games cannot stand in for 28 hidden ones. A win here earns a candidate more testing; it does not earn a submission by itself.

### Budget

- At most three private GPU notebook runs tonight beyond the submission notebook's own run, about 2.5 hours each.
- No further competition submissions. The one made tonight is the unchanged base stack, approved separately.
- Local CPU work is unrestricted.

### Runs

| Run | What | Started (UTC) | State | Result |
|---|---|---|---|---|
| `gga-submission` v3 | Base, `router` and `model`, 1 pass each | 19:45 | finished 21:09; submitted 21:12 (ref 60630409) | F5 to F8 |
| `gga-research-a` v1 | Arm A | 21:13 | finished 23:24 | F9 to F11 |
| `gga-research-b` v1 | Arm B | about 23:00 | finished 23:21 with no scores: this base starts its model server only in a competition rerun (`FULL_COMMIT = False`), which I had not checked. 20 GPU-minutes lost; the builder now refuses such a base unless patched. | |
| `gga-research-b` v2 | Arm B, with the model server switched on | 23:27 | running | |
| local, `runs/night1/random_s*` | Random-input agent, 3 passes | 23:35 | running | |
| `gga-local-scoring` v1 | Reader self-test and the starter policy, CPU | 19:34 | finished 20:42 | F1, F2 |
| local, `runs/night1` | Solvers on Cavebots x3 and Asteroid Capitalist x2, recorded | 20:13 | finished 21:04 | F3, F4 |

### Findings

**F1. The readers behave on Kaggle exactly as on the laptop** (`gga-local-scoring`, CPU session, finished 20:42 UTC). The self-test reproduced all four stored values (Off Line 3, Blarglike 2, Cavebots 90, Asteroid Capitalist 960) with no late replies, under headed Chromium on Xvfb. The starter policy (Space, Enter, click, hold right) scored 0.004, 0.000, 0.000, 0.000: it never leaves the menu on Cavebots and Asteroid Capitalist.

**F2. A Kaggle CPU session cannot run three of the games at full speed.** In the 10-minute runs the harness completed 1,439 to 1,693 decisions on Blarglike, Cavebots and Asteroid Capitalist instead of 3,000, each taking about 810 s of wall time. Our reading, not yet confirmed from the run's details: the game ran at about half speed and the episode was cut by the harness's wall-clock limit per game (840 s). Off Line (640 x 640) ran all 3,000. Ten-minute scores from CPU sessions are therefore not comparable with GPU-session or laptop scores for the three large games. Short runs (the self-test) are unaffected.

**F3. The public Cavebots solver loses at 7 minutes 8 seconds, every time, on the laptop.** Four 10-minute runs out of four read 428 s (score 0.713). The recording of one shows the game's own Defeat screen with "Game duration 00:07:08", which is 428 s: the solver's sealed pocket is breached, it clicks OK and starts a new battle that cannot beat the first. This also confirms the picture-timed Cavebots reader at a real defeat, to the second. One 8-minute run with a slower game (speed 0.965, one very late reply) was still alive at 474 s, so the outcome depends on timing and may differ on Kaggle.

**F4. The public Asteroid Capitalist solver reached 1.0 in a clean run** (7,580 dollars against a reference of 5,760; 1 late reply). The earlier 0.73 run (4,200 dollars) had 156 late replies while other work ran on the laptop. A second clean run gave 7,570 dollars (1.0), so two clean runs agree; late replies remain the likely cause of the low run, not a proven one.

**F5. On Kaggle's GPU machine the scripted solvers score 1.000, 1.000, 0.992 and 1.000** (`gga-submission` v3, one run each, no late replies, 48 CPUs). Cavebots survived the full 10 minutes there (595 s), unlike the laptop (F3): that solver's outcome depends on the machine. For the public leaderboard these four games are worth 4 x 1.0 / 16 = 0.25 of the roughly 0.36 the public stack scores.

**F6. The public model agent scores 0.14 on the same four games** (one run): Off Line 0.064, Blarglike 0.001, Cavebots 0.295, Asteroid Capitalist 0.193. This is the first measurement of the general agent on real competition games with known scores. The public leaderboard implies about (0.36 x 16 - 4) / 12 = 0.15 on its other twelve games, so the sample games look like a fair proxy for how the model agent does on games it has no script for. One run; the noise is what runs A and B measure.

**F7. In every game the model agent's score stops rising within the first three minutes.** Best value by minute: Off Line 45 by minute 1, 50 by minute 4, then flat; Blarglike 1, then 2 at minute 4; Cavebots defeated at 177 s; Asteroid Capitalist 1,110 dollars by minute 3, then flat for seven minutes. It spent 63 to 131 s of each game on a game-over screen. So the missing score is not slow accumulation: the agent stalls, dies and fails to recover. The recordings from run A will show how.

**F8. The model agent replies late on a quarter to half of the decision points** (470 to 959 late replies per game, 1,077 to 2,448 decisions made out of 3,000; median decision time 0.04 to 0.46 s). The model server was ready 5 minutes after notebook start, well inside the 15-minute startup limit.

### Code reading: what the base model agent does about dying (not a measurement)

Read from the base notebook's agent cell; line numbers are within that cell. These explain what to look for in run A's recordings. None is yet tied to a recording.

- **No game-over detector and no restart routine.** Getting out of a game-over screen is left to the 56-token actor's prompt, to ten scripted probes (`UNSTICK`), or to the start step if the screen matches the very first frame.
- **The scripted probes rarely fire.** They need 6 consecutive unchanged replies and the coach's last note to name a menu by a fixed word list; without that, 60 unchanged replies and then only every eighth (line 1738). Any animation on the game-over screen resets the unchanged counter to zero.
- **A scene change asks the coach for a new plan only if it happens at least 6 s after the last request** and is checked on that one step (line 1682). Otherwise the next coach call can be 15 s away.
- **The score is never parsed or tracked.** The coach writes a free-text score note; nothing compares attempts or keeps what worked on the best one.
- **After a death the coach-written controller stays paused** until a later coach reply renews it.

Candidate C, to be decided after watching run A: fire the scripted probes on any screen that has been unchanged for a few seconds, whatever the coach's note says. It is one condition in one line, and the recordings will say whether the game-over screens are in fact unchanged.

**F9. Baseline and noise of the public model agent (run A, three passes; with the one pass from the submission run in brackets).**

| Game | Pass 1 | Pass 2 | Pass 3 | (submission run) | Range |
|---|---|---|---|---|---|
| Off Line | 0.060 | 0.113 | 0.060 | (0.064) | 0.060 to 0.113 |
| Blarglike | 0.001 | 0.002 | 0.001 | (0.001) | 0.001 to 0.002 |
| Cavebots | 0.500 | 0.893 | 0.680 | (0.295) | 0.295 to 0.893 |
| Asteroid Capitalist | 0.219 | 0.226 | 0.196 | (0.193) | 0.193 to 0.226 |
| Mean of the four | 0.195 | 0.308 | 0.234 | (0.138) | sd 0.058 over run A's passes; 0.071 over all four |

The mean over the four games moves by 0.06 to 0.07 between identical passes, almost all of it from Cavebots. By the rule fixed above, a candidate tested with three passes has to move the four-game mean by more than about 0.12 to be called different. That is close to the baseline itself (0.22 over the four passes).

**F10. Cavebots is not a usable instrument for the model agent.** Its score is survival time, the identical agent ranged from 177 s to 536 s, and doing nothing at all survives 90 s. Asteroid Capitalist (range 0.03) and Off Line (range 0.05) are tight enough to show a real change; Blarglike is at the floor. Comparisons from here on report those games separately and do not lean on the four-game mean.

**F11. What the recordings show (pass 1 of run A): the agent is not stuck, it is unskilled.** This corrects the reading in F7.

- **Asteroid Capitalist:** it plays attempt after attempt, each ending at about 700 to 1,300 dollars within 60 to 90 s. The score is the best of roughly seven similar attempts. It restarts from the "PLAY" screen within seconds.
- **Off Line:** many short attempts scoring 1 to 47. It drifts off the line and its health drains. The scripted solver holds the line for 10 minutes (3,449).
- **Blarglike:** ten minutes wandering the first room. It never reaches the stairs, so the floor stays 1 and the score stays 2.
- **Cavebots:** it builds a little, survives five minutes, loses, restarts, and spends a while in the Credits screen.
- Time on game-over screens was 8 to 28% of a game. Halving it would add one or two attempts of the same quality, which cannot move the best-of-attempts score by much.

**Decision on candidate C (faster restart probes): dropped without a GPU run.** The recordings do not support the premise that restart delay is where the score is lost, and the expected effect is far below what F9 says we can detect. What limits the score is skill within an attempt: holding a line, finding an exit, surviving a wave.
