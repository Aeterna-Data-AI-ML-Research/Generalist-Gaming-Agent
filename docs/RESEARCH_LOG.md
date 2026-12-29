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
| `gga-submission` v3 | Base, `router` and `model`, 1 pass each | 19:45 | finished 21:09; submitted 21:12 (ref 60630409); scored 0.357 on the public leaderboard | F5 to F8, F14 |
| `gga-research-a` v1 | Arm A | 21:13 | finished 23:24 | F9 to F11 |
| `gga-research-b` v1 | Arm B | about 23:00 | finished 23:21 with no scores: this base starts its model server only in a competition rerun (`FULL_COMMIT = False`), which I had not checked. 20 GPU-minutes lost; the builder now refuses such a base unless patched. | |
| `gga-research-b` v2 | Arm B, with the model server switched on | 23:27 | finished 01:40 | F13 |
| local, `runs/night1/random_s*` | Random-input agent, 3 passes | 23:35 | finished 01:40 | F12 |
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

**F14. The submission scored 0.357 on the public leaderboard** (ref 60630409, the unchanged public stack; posted by 03:26 UTC on 2026-12-29, about six hours after submitting). Rank 1,568 of 3,903 teams at that time; the median team has 0.333, the top quarter starts at 0.380, the top tenth at 0.401, and first place has 0.588.

- If the four scripted games scored in the rerun what they scored in our own run (3.99 of 4, F5), the other twelve public games average (0.357 x 16 - 3.99) / 12 = 0.14. That equals the lowest of our four passes on the sample games with the scripts bypassed (0.14, 0.20, 0.31, 0.23; mean 0.22). So the sample games are, if anything, slightly kinder to the model agent than the hidden public games. Kaggle does not publish per-game scores, so the split is an inference, not a reading.
- One leaderboard score of this stack is itself noisy. From the spread between identical passes (sd 0.06 to 0.07 on a four-game mean), twelve model-played games would give the leaderboard score an sd of roughly 0.03, assuming games vary independently and about as much as the sample games do. On that estimate 0.357 and the many teams sitting at 0.37 to 0.39 are not distinguishable, and a re-submission of the same notebook would typically land between about 0.33 and 0.39.
- What this means for comparing variants on the leaderboard: a change has to be worth well over 0.03 there to show in one submission.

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

**F12. A random-input agent scores about half of what the model agent scores, and on two of the four games the model agent is at or barely above it.** `agents/random_agent.py` looks at nothing and draws a random key hold, tap or click every decision. Three passes on the laptop, different seeds; the model agent's four passes are from Kaggle.

| Game | Random input (range, 3 passes) | Base model agent (range, 4 passes) | Model agent clearly above random? |
|---|---|---|---|
| Asteroid Capitalist | 0.062 (0.049 to 0.076) | 0.208 (0.193 to 0.226) | Yes, about 3 times |
| Off Line | 0.054 (0.051 to 0.058) | 0.074 (0.060 to 0.113) | Barely: the ranges are 0.002 apart |
| Cavebots | 0.339 (0.197 to 0.460) | 0.592 (0.295 to 0.893) | No: the ranges overlap |
| Blarglike | 0.000 (0.000 to 0.001) | 0.001 (0.001 to 0.002) | No: both at the floor |
| Mean of the four | 0.114 | 0.219 | Not by the rule (gap 0.105, pooled sd 0.060) |

On these four games the whole model stack, a 96 GB GPU and a vision-language model at every decision, buys about 0.10 over random key presses, and most of that is one game. If the hidden games behave like these, a good part of the roughly 0.15 the public stack scores on non-scripted games is what random input would score too. That has not been measured on the leaderboard by anyone, as far as the public notebooks show.

Caveats: the random runs were on the laptop and the model runs on Kaggle (the game's clock is the harness's, so the games should behave alike, but it is a difference); three and four passes; four games.

**F13. Arm B ("B2 + looks" from goodpjw2008's notebook, lab off) is not better than the base, and is lower on the one game that can tell.** Three passes each:

| Game | Base, run A (range) | Arm B (range) | By the rule |
|---|---|---|---|
| Asteroid Capitalist | 0.214 (0.196 to 0.226) | 0.166 (0.155 to 0.188) | B lower |
| Off Line | 0.078 (0.060 to 0.113) | 0.082 (0.059 to 0.120) | no evidence |
| Cavebots | 0.691 (0.500 to 0.893) | 0.410 (0.323 to 0.552) | no evidence |
| Blarglike | 0.001 (0.001 to 0.002) | 0.003 (0.002 to 0.003) | no evidence (floor) |
| Mean of the four | 0.246 | 0.165 | no evidence (gap -0.081, pooled sd 0.049) |

Arm B is shelved. This agrees with its authors' own conclusion from 68 leaderboard submissions. Known confound, as stated in the protocol: B's server allows 4 concurrent requests, the base 2.

### Answers to tonight's questions

1. **Baseline.** The public model agent scores about 0.22 on the four sample games with the scripts bypassed (0.14 to 0.31 per pass): Asteroid Capitalist 0.21, Off Line 0.07, Blarglike 0.00, Cavebots 0.3 to 0.9.
2. **Noise.** The four-game mean has a standard deviation of 0.06 to 0.07 between identical passes. Only Asteroid Capitalist and Off Line are tight enough to compare on.
3. **Failure modes.** Not stalls: many short attempts at the same low skill. It restarts quickly and dies the same way.
4. **The candidate.** Not better; lower on Asteroid Capitalist. Shelved.
5. **The solvers.** 1.00, 1.00, 0.99, 1.00 on Kaggle's GPU machine. They hold a quarter of the public score and none of the private one.
6. **The leaderboard.** 0.357, rank 1,568 of 3,903 (F14). About 0.25 of it comes from the four scripts and about 0.11 from the model agent on the other twelve games.

### What this changes

- **The measurement loop works and is the main asset.** A notebook run on Kaggle scores any agent variant on real competition games in about 45 minutes a pass, with recordings. Nobody else has published this.
- **Four games, two of them usable, is too thin an instrument.** A variant needs to move Asteroid Capitalist or Off Line outside a range of 0.03 to 0.05, or the four-game mean by 0.12. More scored games are worth more than more ideas: readers for further browser games that we collect ourselves (allowed as public external data) would cut the noise and widen what "general" means.
- **Tuning the public stack is a dead end at this resolution.** Its best variant is indistinguishable from its base, and its base is not far above random input. The private leaderboard will be decided by skill within an attempt on unseen games, which this stack mostly lacks.
- **The cheapest real gains are probably in closed-loop control, not in prompting.** Off Line is "keep a square on a moving line": a few lines of control code at 5 Hz solve it (the scripted solver scores 3,449 against the agent's 47 to 94), yet the coach, which is allowed to write exactly such controllers, ends near random. Why its controllers fail there is the next thing to look at, and it needs the agent's notes and controller code saved with each run, which the notebook does not do yet.

### Proposed next steps (none started)

1. Save the coach's notes, controller sources and per-attempt outcomes into each run's output, then read what it tried on Off Line and Asteroid Capitalist.
2. Add scored games: readers for a handful of open-licensed browser games of other kinds, checked the way the four were.
3. Calibrate against the leaderboard once: a submission with the scripted solvers plus the random-input agent would show how much of the public 0.357 the model contributes (F14 infers about 0.11; this would measure it). It costs one day's submission and needs the owner's go-ahead.
4. GPU use so far: about 6 hours over four runs (submission run 1.4 h, A 2.2 h, B 0.3 h lost, B again 2.2 h).

## Day 2 (2026-12-29): do the levers in the ten highest-scoring public notebooks help?

### Why

The owner asked for the levers of the ten highest-scoring public notebooks (shown scores 0.409 to 0.429) to be merged into our notebook. The survey is in `docs/PUBLIC_NOTEBOOKS.md`: all ten are the stack we already submitted (0.357), and no author shows a lever that beats submission noise. So the merge is treated as a hypothesis to measure, not as an improvement.

### Questions

1. Does the base with four small levers (`quiet_tail`, `cover`, `motion_cues`, `dict_points`) score differently from the base on the sample games with the scripts bypassed?
2. Does wangtonghe's notebook, the largest bundle among the ten (seventeen changes), score differently from the base?
3. Do the merged levers run cleanly: no agent exceptions, no rise in late replies?

### Protocol (written before any result)

- Same instrument as night 1: `model` rows, four sample games, 10 minutes each, three passes, Kaggle RTX Pro 6000.
- Baseline: night 1's run A (three passes) plus the `model` pass of `gga-submission` v3, four passes in all. It is not rerun today, so a day-to-day drift on Kaggle's side would be confounded with the arms; a difference seen today needs a same-day base run before it is believed.
- Decision rule: night 1's, unchanged.
- What each lever can show here: `motion_cues` switches on for Off Line only (checked against the four games' descriptions); `cover` can act on the real-time keyboard games; `quiet_tail` only if a game enters turn mode; `dict_points` only when a controller passes a dict.
- Run W starts each pass with a new agent object, because that notebook remembers earlier games. Its module-level tool functions still persist between passes, which can only favour it.

### Runs

| Run | What | Started (UTC) | State | Result |
|---|---|---|---|---|
| `gga-research-c` v1 | Base + four levers, `model`, 3 passes, recorded | uploaded 05:07; queued until about 05:25 | finished about 07:37 | F15, F17, F18 |
| `gga-research-w` v1 | wangtonghe's notebook as published, `model`, 3 passes | uploaded 05:07; queued until about 05:25 | finished about 07:42 | F16, F17 |

### Findings

**F15. The base with the four levers is not distinguishable from the base** (run C against the four base passes of night 1).

| Game | Base, per pass | Run C, per pass | Verdict |
|---|---|---|---|
| Off Line | 0.060, 0.113, 0.060, 0.064 | 0.059, 0.060, 0.059 | no evidence |
| Blarglike | 0.001, 0.002, 0.001, 0.001 | 0.003, 0.001, 0.001 | no evidence |
| Cavebots | 0.500, 0.893, 0.680, 0.295 | 0.498, 0.442, 0.775 | no evidence |
| Asteroid Capitalist | 0.219, 0.226, 0.196, 0.193 | 0.167, 0.359, 0.424 | no evidence (ranges overlap) |
| Mean over games | 0.195, 0.308, 0.234, 0.138 | 0.182, 0.216, 0.315 | gap +0.018, pooled sd 0.071: no evidence |

It ran cleanly: no agent exceptions and no refused actions in twelve games; late replies per pass 2,160, 2,187 and 1,653 against the base's 2,480, 2,394 and 2,148. So the levers are safe on these games and unproven.

**F16. wangtonghe's notebook is not distinguishable from the base either** (run W). Per pass: Off Line 0.068, 0.059, 0.060; Blarglike 0.001, 0.003, 0.003; Cavebots 0.437, 0.503, 0.422; Asteroid Capitalist 0.290, 0.200, 0.373; mean over games 0.199, 0.191, 0.215 (gap -0.017 against the base, pooled sd 0.056). No agent exceptions. Seventeen changes, a third more code, a different model file: no gain we can see. Not taken.

**F17. Asteroid Capitalist is not as steady as night 1 made it look.** Four of today's six passes scored 0.29 to 0.42 (1,670 to 2,440 dollars), above every one of the base's four passes (0.19 to 0.23; 1,110 to 1,300 dollars). It happened in both runs, which share no lever. Three of those four passes had very few late replies (67 to 80 in about 2,880 decisions), meaning a coach-written controller played almost the whole game. Possible readings: the base's range from four passes was too narrow by chance; something differs from one day to the next on Kaggle; or both runs happen to help. Today's protocol named this confound in advance and cannot separate them. Consequence for the instrument: Asteroid Capitalist needs a spread of about 0.25, not 0.03, before a difference counts, unless base and candidate run on the same day.

**F18. `motion_cues` showed nothing on Off Line, and we cannot say how often it fired.** Off Line is the only sample game its selector switches on for. Run C read 46, 47 and 46 points there. Across all runs so far Off Line reads 46 or 47 in eight of thirteen model passes, and random input reads 40 to 45: the agent is at a floor on this game that the cue did not lift. The run kept no count of how often the cue was shown, and request sizes in the server log do not settle it. The lever now prints that count at the start of the next game.

### Answers

1. **The four levers:** no difference from the base that we can detect, in either direction; they run cleanly.
2. **The largest public bundle:** no difference either.
3. **Clean run:** yes.

### What this changes

- The submission notebook is rebuilt with the four levers on, at the owner's request, and pushed as the next version of `gga-submission`. Its expected public score is the base's: 0.357 was one read of a stack that reads 0.33 to 0.39.
- Three public variants have now been measured against the base (run B, run C, run W), covering most of the levers in the ten highest-scoring public notebooks. None moves the sample games. This supports night 1's conclusion: the public stack's score is limited by skill within an attempt, which none of these levers addresses.
- GPU use today: about 4.4 hours (two runs of 2.2 h), plus the submission notebook's own run.

