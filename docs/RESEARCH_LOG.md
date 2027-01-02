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

## Day 2, second part (2026-12-29, 08:00 to 11:00 UTC): a fair A/B, and why controllers stop

### Why

The owner asked for research to continue until 13:00 local time, aiming at the leaderboard. F17 left two things open: whether the levers do anything once the day is held constant, and why some Asteroid Capitalist passes score twice as much as others. Those passes were the ones a coach-written controller played almost alone.

### Questions

1. With base and levers alternating inside one session, do they differ on Asteroid Capitalist or Off Line?
2. How much of a game does a coach-written controller play, what stops it, and does the score follow the time it plays?
3. Does resuming a controller after a brief flash (flexonafft's change; a top-40 team describes the same idea on the forum) raise the share of the game a controller plays?

### Protocol (written before any result)

- **Same-session A/B.** The scoring cell now alternates arms by repeat within one notebook run (`SCORE_ARMS`), so both arms share the machine, the day and the model server. The lever switches are read at call time, so one agent object plays both arms.
- **Games:** Asteroid Capitalist and Off Line only, 10 minutes each. Blarglike sits at zero and Cavebots ranges from 0.3 to 0.9, so neither can show a difference in two passes.
- **Run A2** (`gga-research-a` v2): arms `base` (all four levers off) and `levers` (all on), order base, levers, base, levers.
- **Run B3** (`gga-research-b` v3): arms `levers` and `resume` (levers plus `ctl_resume`, with its cap raised from the author's 2 resumes a game to 6, to make any effect easier to see), same order pattern.
- **Trace.** Each `model` game now saves the coach's replies, the controller events (start, stop and why, reject, resume) and the timeline of who was playing (controller, actor, turn, unstick) to `coach_trace.json`. This wraps two methods of the agent class in ordinary runs only.
- **Measures:** score per pass, as before; and, new, the share of decisions made by a controller and the number and causes of controller stops. The share is a count over about 3,000 decisions a game, so it is far less noisy than the score.
- **Decision rule for scores:** unchanged, and with two passes an arm it will almost certainly say "no evidence". The run is worth doing for the trace and the controller share; a score difference would only be a reason to repeat.
- **What would count for question 3:** the controller's share of decisions is higher in every `resume` pass than in every `levers` pass of the same game, and the trace shows resumes happening.

### Runs

| Run | What | Started (UTC) | State | Result |
|---|---|---|---|---|
| `gga-submission` v4 | Base + four levers, `router` and `model`, 1 pass each | 07:50 | complete 09:15, 84 min | `router` 1.000, 1.000, 0.992, 1.000; `model` Off Line 0.059, Blarglike 0.001, Cavebots 0.343, Asteroid Capitalist 0.299 (mean 0.176) |
| `gga-research-a` v2 (run A2) | A/B: base against levers, 2 games, 4 passes | 08:02 | complete 09:34, 92 min | F20, F21 |
| `gga-research-b` v3 (run B3) | A/B: levers against levers + controller resume, 2 games, 4 passes | 09:17 | ended 09:42 without playing a game | F22 |
| `gga-research-a` v3 (run A3) | Levers + `code_unlabelled`, Asteroid Capitalist and Cavebots, 3-minute games, 6 passes | 09:39 | complete 10:27, 48 min | F23 |
| `gga-research-b` v4 (run B4) | Trace only: levers + `code_unlabelled`, Blarglike and Cavebots, 10-minute games, 2 passes | not started | Kaggle refused 13 uploads between 09:44 and 10:01 ("Maximum batch GPU session count of 2 reached") although only run A3 of ours was running; after 10:01 it could not have finished in today's window | Open: next step |

### What the competition forum adds (read 2026-12-29; other participants' reports, not our measurements)

- **Copies do not reproduce shown scores.** diegom@rtin's team: an unchanged copy of the 0.399/0.415 notebook scored 0.319 and 0.389; one of their own variants scored 0.395, 0.367 and 0.332 in three identical submissions. evgendvorkin: four copies of the 0.429 stack scored 0.385, 0.354, 0.384, 0.357. Planto: identical code 0.406 and 0.371. Their estimate of single-submission noise is 0.02 to 0.04, matching ours (F14).
- **Two ideas that cost score on the leaderboard** (diegom@rtin): pixel reflexes that override the model (0.305 against about 0.36), and a game-over detector with a scripted restart (0.227 and 0.219). The second is the candidate we dropped on night 1 without a GPU run.
- **Specialised solvers do not transfer.** evgendvorkin raised a local ten-game score from 64% to 82% with solvers for more games and saw the public score fall slightly.
- **The one documented gain is about controllers.** Planto (40th) reports seven submissions between 0.392 and 0.406, plus 0.371, 0.380 and 0.348, from a game-agnostic supervisor whose parts include: resuming a controller after a brief flash, a record of what each coach-written controller earned with a way back to the best earlier one, and a floor on the coach's thinking budget because a low one cut controller code off. A mean near 0.39 against about 0.36 is the only mean-against-mean gap anyone reports. It agrees with F17: the passes where a controller played alone scored highest.
- **A larger local instrument exists.** teddybrown414 published a practice pack of 14 open-licence browser games with score readers in the harness's own format (a later copy by dabblingfrancis fixes six of them). Arizal Muluk reports that on its 11 playable games the base scores 0.360 and its ancestor 0.399, the same order and about the same gap as on the leaderboard, with single games pointing the wrong way. It needs about 2.3 GPU hours a pass at 10 minutes a game. We have not used it: it is third-party code and data, and adding it is the owner's decision.
- **The hosts' site** (generalistgaming.org) reports that people score about 70% on the benchmark, against a strong baseline. The public stack's 0.14 on hidden games is far below that.

### Findings of the second part

**F19. The notebook that would be submitted runs cleanly with the levers on, and the motion cue does fire** (`gga-submission` v4, 84 minutes, no agent exception, placeholder `submission.parquet` written).

- **Scripted solvers are untouched.** `router` scores 1.000, 1.000, 0.992 and 1.000, the same as version 3. The levers only change the general agent, as intended.
- **General agent, one pass:** Off Line 0.059 (raw 46), Blarglike 0.001, Cavebots 0.343, Asteroid Capitalist 0.299 (raw 1,720). All four are inside the ranges of F15.
- **Motion cue on Off Line.** The actor was called 593 times; 493 of those calls carried the motion-trail image and the older frame, 85 were judged a static screen, 14 had too little movement. So the cue was shown in 83% of actor calls and Off Line still ended on 46; it ends on 46 or 47 in 9 of now 14 passes. This settles the open half of F18: the cue fires, and it does not help this game.
- **Coach workload, from the stack's own counters.** Per game the coach was called 39, 55, 35 and 57 times and was busy for 572, 495, 581 and 360 of the 600 seconds. On Off Line and Cavebots a reply therefore takes about 15 seconds. In 6 of 39 calls on Off Line and 10 of 35 on Cavebots the coach ran out of its 2,000-token thinking allowance before answering, and the reply was produced by a second call without thinking. On Asteroid Capitalist that happened once in 57 calls.

**F20. With the day held constant, the levers still do not differ from the base** (run A2; one session, arms alternating base, levers, base, levers).

| Game | Base, 2 passes | Levers, 2 passes | Verdict |
|---|---|---|---|
| Asteroid Capitalist | 0.189, 0.201 | 0.306, 0.184 | no evidence |
| Off Line | 0.059, 0.060 | 0.059, 0.058 | no evidence |

- No agent exception and no refused action in any of the eight games.
- With two passes an arm this could only have shown a large effect, as the protocol said. It shows none.

**F21. The coach trace: controllers already play most of each game, and one whole game lost every controller to a missing label** (run A2, eight games).

| Game, pass (arm) | Score | Controller's share of game time | Distinct controllers the coach wrote | Best value first reached in minute |
|---|---|---|---|---|
| Asteroid Capitalist 0 (base) | 0.189 | 0% | 17 written, none started | 3 |
| Asteroid Capitalist 1 (levers) | 0.306 | 95% | 20 | 4 |
| Asteroid Capitalist 2 (base) | 0.201 | 89% | 13 | 9 |
| Asteroid Capitalist 3 (levers) | 0.184 | 77% | 20 | 10 |
| Off Line 0 (base) | 0.059 | 77% | 19 | 3 |
| Off Line 1 (levers) | 0.059 | 71% | 20 | 1 |
| Off Line 2 (base) | 0.060 | 72% | 24 | 9 |
| Off Line 3 (levers) | 0.058 | 81% | 24 | 3 |

- **Controllers are not short of playing time.** In seven of eight games a coach-written controller made 71% to 95% of the decisions. The score does not follow that share: 0.184 at 77%, 0.201 at 89%, 0.306 at 95%, and 0.189 with no controller at all. This weakens F17: the link there rested on the number of decisions, which also counts controller-played games that scored low.
- **Nothing was stopped by a "scene change".** The stops recorded in eight games are "frozen screen" (16), "no command for five seconds" (19) and "the coach said none" (7). `ctl_resume` only acts after a scene-change stop, so on these two games it has nothing to resume. Run B3 was already playing when this was read; it should show no resumes, which makes it a second measurement of the same configuration, not a test of the lever.
- **The coach rewrites its controller about every 20 seconds.** It wrote 13 to 24 different controllers a game, a new one at a median of 15 to 22 seconds. The best value was reached in the first four minutes in five of eight games and was not beaten afterwards.
- **On Off Line the controllers play and lose.** The game scores time spent on the line, a hit ends the life and the count starts again. In the pass we read in full, the coach's later controllers dodge and collect, die at 11 to 14, and the 45 from an early life stays the best. More controller time cannot fix that; better dodging at five decisions a second would.
- **A defect in the stack: a controller without the `CODE:` label is dropped without a word.** In Asteroid Capitalist pass 0 the coach wrote a controller in 17 of its 32 replies, each as a Python block straight after the `ACT:` line, never with `CODE:` in front. The parser looks for that label, finds none and returns, with no event and no note to the coach. The coach's replies show it believed the controller was running ("player detection works"). The actor played the whole game alone (983 decisions instead of about 2,700). In the other seven games all 182 controller replies carried the label. The same parser lines are in all ten public notebooks we surveyed. One of them, wangtonghe's, repairs the reply before it reaches the parser (`_team_recover_code`); the other nine, the base included, do not.
- **How often.** One game in eight here. Across all 18 `model` passes of Asteroid Capitalist so far, three have about 900 to 1,100 decisions, the signature of an actor-only game (the two earlier ones were not traced, so their cause is not confirmed).
- **What it costs is not measured.** Actor-only Asteroid passes scored 0.19 to 0.23, inside the range of controller-played ones (0.15 to 0.42). The case for the fix is that the stack is not doing what it and the coach intend, and that on a hidden fast game an actor replying about twice a second is the weaker player by design.

**F22. Run B3 never played: on that machine the model took far too long to load** (`gga-research-b` v3).

- **What happened.** The model server began loading weights 3 minutes after the notebook started. Eight minutes later it had read 3 of 38 weight files, each taking about 3 minutes. Our scoring section waits 20 minutes for the server, found it still starting, printed "model scoring skipped" and let the notebook finish. No game was played and nothing was scored.
- **How unusual.** In our seven other runs the same load took 176 to 403 seconds for all 38 files. This one was on course for close to two hours. Nothing differs between the notebooks at that point; the difference is the machine or its storage.
- **Why it matters for a submission.** The stack starts serving 13.5 minutes after start whether the model is ready or not, because the competition allows 15. Until the model is up, the general agent sends a fixed cycle of probe inputs. If a scoring run landed on a machine like this one, the first nine or ten games would be played that way. The scripted sample games would not be affected. We have seen this once in eight starts and cannot say how often the scoring machines do it; it is one more source of the spread between identical submissions.
- **The question B3 was for is answered by F21 instead:** with no scene-change stops in eight traced games, `ctl_resume` has nothing to act on in these two games. The run is not repeated today. Whether the lever does anything needs a game where controllers are stopped by scene changes, which the trace can now find.

### A third run, added after F21: a fix for the missing label

- **Lever `code_unlabelled`** (`tools/levers.py`, switch `CODE_UNLABELLED`, not in the notebook's default set; the idea is wangtonghe's, the code is ours and smaller): when a coach reply has no `CODE:` label but contains `def control`, the code block holding it is passed to the same compile, trial and start path as a labelled one. Switched off, the base's behaviour.
- **Check without a GPU:** the lever's replacement text, run on the 17 real replies of that game, hands a complete code block to the next step in 13. The other four replies were cut off in mid-code by the reply length limit; those go to the existing "controller rejected" path, which tells the coach.
- **Run A3, protocol written before any result:** the four levers plus `code_unlabelled`, `model` only, Asteroid Capitalist and Cavebots, games of 3 minutes instead of 10, six passes, trace on. Short games because the question is not the score but how often the label is missing and whether a controller then starts; the coach's first controller arrives 20 to 50 seconds into a game.
- **What would count:** every game in which the trace shows an "unlabelled code" event also shows a controller start (or a reject with a reason). No agent exception in any game. If no game has the event, the run only says the fix does no harm and that the event is rarer than one game in eight.
- **Scores from this run are not comparable** with the 10-minute runs and will not be compared.

### A fourth run, on the slot B3 left free: a trace of the two games not yet traced

- **Run B4, protocol written before any result:** the four levers plus `code_unlabelled`, `model` only, Blarglike and Cavebots, 10 minutes a game, two passes, trace on. No arms and no comparison.
- **Questions:** who plays these two games (controller, actor or turn mode), and what do the coach's replies show about why Blarglike stays at 0.001 to 0.003 while a script scores 1.0 on it?
- **Why this and not a repeat of B3:** the trace has been the one instrument today that produced something we can act on, and it has only been pointed at two of the four games.

**F23. The fix for the missing label does what it should, and the label is missing more often than F21 suggested** (run A3: 12 games of 3 minutes, the fix switched on).

| Asteroid Capitalist game | Coach replies with a controller | Of those, without the label | What the agent did with the unlabelled ones | Controller's share of the game |
|---|---|---|---|---|
| 0 | 12 | 0 | | 89% |
| 1 | 13 | 13 | 11 started, 2 rejected ("type is not allowed") | 97% |
| 2 | 9 | 9 | 8 started, 1 renewed the running controller | 94% |
| 3 | 9 | 0 | | 17% |
| 4 | 7 | 0 | | 92% |
| 5 | 8 | 8 | 8 started | 23% |

- **It is all or nothing within a game.** In games 1, 2 and 5 every controller reply lacked the label, from the first reply to the last; in the other three every one had it. The first reply sets the pattern and the conversation repeats it. Later replies in those games still wrote `CODE: keep` with the label.
- **All 30 unlabelled controllers were taken up.** 27 started a controller, 2 were rejected by the existing checks with the reason passed to the coach, 1 was the same code as the running controller. Under the base, all three games would have been played by the actor alone.
- **Nothing broke.** No agent exception, no action error and no driver error in the 12 games. On Cavebots the coach wrote a controller in one game of six, with the label.
- **How often, all traces together.** In 4 of 10 traced Asteroid Capitalist games the coach left the label off for the whole game (1 of 4 in run A2, 3 of 6 here). In 0 of 4 Off Line games and 0 of 6 Cavebots games. Ten games is few: the true rate on this game could be anywhere from about one in eight to three in four.
- **What it is worth in score is still not measured.** The 3-minute scores of this run are not comparable with anything else. In the 10-minute runs, the three actor-only passes of this game scored 0.19 to 0.23 (mean 0.20; two of the three are inferred from their decision counts) and the other fifteen 0.15 to 0.42 (mean 0.25); the ranges overlap.
- **Decision.** `code_unlabelled` joins the notebook's default set. Reasons: the failure is real and frequent on one of two games where the coach writes controllers, the repair is about a dozen lines behind a switch, and the check found no cost. It is credited to wangtonghe, whose notebook had the repair first.

### Answers to the questions of the second part

1. **Base against levers with the day held constant:** no difference (F20).
2. **How much of a game controllers play and what stops them:** 71% to 95% in seven of eight games; stopped by frozen screens, by returning no command for five seconds and by the coach, never by a scene change in these two games. The score does not follow the controller's share (F21). In one of eight games, and in three of six in the next run, no controller ran because of a missing label (F21, F23).
3. **Controller resume after a flash:** not answered. The run never played (F22), and the trace says the lever has nothing to act on in these two games.

### State at the end of the second part (2026-12-29, 11:00 UTC)

- **Nothing was submitted.** The public score is still 0.357 from version 3.
- **The repository's notebook** is the base plus five levers: the four of the morning and `code_unlabelled`. It has not been uploaded as a version of `gga-submission`; version 4 on Kaggle has the four.
- **GPU used today:** about 8.5 hours (C 2.2, W 2.2, version 4 1.4, A2 1.5, B3 0.4, A3 0.8). With night 1 (about 6), about 14.5 hours this week.
- **New tooling:** arms that alternate inside one session (`SCORE_ARMS`), the coach trace (`SCORE_TRACE`, `tools/trace_report.py`), one arm of a run in `tools/compare_runs.py` (`PATH#arm`).

### Next steps, in order of expected value

1. **Trace the other two sample games** (run B4, not started today). Blarglike scores 0.001 to 0.003 under the model and 1.0 under a script; the trace found a silent failure on the first game it was pointed at, so the same look at a turn-based game is the cheapest next thing.
2. **Keep the best controller.** The coach rewrites its controller every 15 to 22 seconds and the best value comes early in most games (F21). A top-40 team reports a gain from recording what each controller earned and returning to the best one. The coach's own `SCORE:` line gives the number to record. This is the one change with outside evidence behind it and a mechanism our trace supports.
3. **A wider instrument.** Four games, of which one sits at zero and one at the floor, cannot show a gain of the size anyone reports. The practice pack of 14 scorable games (forum notes above) would. It is third-party data and code and has not been downloaded.
4. **`ctl_resume`** needs a game where controllers are stopped by scene changes; the trace on more games will show whether there is one.
5. **The slow model load of F22** needs a count: how often it happens and what the public stack scores when it does.

## Day 2, third part (2026-12-29): version 5 and the second submission

- **Decision by the owner (10:55 UTC):** upload the five-lever notebook as version 5 of `gga-submission` and submit it once it has run.
- **What version 5 is:** the base plus `quiet_tail`, `cover`, `motion_cues`, `dict_points` and `code_unlabelled`, built from commit `2230745`; its code cells are identical to `notebooks/gga_submission/gga-submission.ipynb` at that commit.
- **What to expect, written before the result:** a public score between about 0.33 and 0.39, like any copy of this stack (F14, forum reports). A score above 0.357 would not show that the fix works, and one below would not show that it hurts: one submission cannot separate either from noise.
- **Its ordinary run also traces all four sample games** under the model, which gives the Blarglike and Cavebots trace that run B4 was meant to produce.

| Step | When (UTC) | Result |
|---|---|---|
| Version 5 uploaded | 10:58 | complete 11:47, 47 min |
| Version 5's own check | 11:47 | `router` 1.000, 1.000, 0.992, 1.000, no agent exception or action error. `model` rows skipped: the model server was still loading (F24) |
| Version 5 submitted | 11:48 | ref 60663317. **Public score 0.362** (read at 17:59 UTC). No submissions left today |

**F24. The slow model load happened again, in version 5's own run.** The model server began loading at 11:00 UTC and had read 22 of 38 weight files after 35 minutes, about 95 seconds a file. When the four scripted games were done, 46 minutes after the notebook started, the server was still starting, so the scoring section skipped the `model` games and the notebook finished.

- **Count so far:** two slow loads in the last four starts (09:20 and 11:00 UTC), none in the seven starts before 09:00 UTC. All on the same model files and the same notebook code. It looks like a condition of Kaggle's storage at certain hours or on certain machines, not something in the notebook.
- **What was and was not checked before submitting.** Checked: the notebook version completes, writes its placeholder file, and the scripted solvers score as in versions 3 and 4. Not checked in this version's run: the general agent with all five levers on the four sample games at 10 minutes. The nearest check is run A3 (same agent code, 12 games of 3 minutes, no failure).
- **What it means for this submission.** If the scoring machine loads the model as slowly as this one did, the general agent plays its first four or five games with probe inputs only; at B3's rate, nine or ten. On the public leaderboard that would cost roughly 0.02 to 0.04, about one standard deviation of submission noise. We cannot see which case the scoring run gets. The leaderboard keeps the best score, so 0.357 stands whatever happens.
- **The Blarglike and Cavebots trace is still open**, since the `model` games did not play.

## Day 2, fourth part (2026-12-29): a wider instrument

### Why

Four sample games cannot show a gain of the size anyone reports: under the model one sits at zero (Blarglike), one at the level of random input (Off Line), and the other two swing by a factor of two between identical passes. The owner approved downloading the practice pack to widen the measurement to about 15 games.

### The pack, as inspected before use

- **What:** `dabblingfrancis/gga-practice-pack-fixed` (public Kaggle dataset, 4.9 MB, 383 files), a copy of teddybrown414's GGA Practice Pack with fixes to six games. Fourteen open-licence browser games in twelve genres, each at a pinned upstream commit with its licence file, plus score readers in the harness's own format and a 100-line installer.
- **Checked:** the pack's Python files were read in full: they copy the harness code to `/tmp`, link the game folders, add rows to a copy of `games.json` and register readers; no network, no subprocess, nothing written outside `/tmp`. All 19 hooked game files match their pinned SHA-256. Every patch either exposes an object the game already has, appends a reader function returning `{state, value}`, or removes an external link (fonts, analytics, a CDN copy of jQuery). No patch adds a URL or a network call.
- **Not run on this computer.** The pack's code and the games run only inside Kaggle notebooks.
- **Limits its authors state:** the reference scores are their estimates of good play, not human baselines, so the normalised scores are for comparing agents with each other. Scores from the fixed copy cannot be compared with scores from the original.

### How it is wired in

- `tools/build_submission_notebook.py --practice-pack OWNER/SLUG`, research copies only (the builder refuses it for `gga-submission`, and a test checks the committed submission notebook never mentions the pack). It attaches the dataset and adds one cell before the base's cells that calls the pack's installer; that cell stops the notebook if it ever ran in a competition rerun.
- The agent gets each practice game the way it gets a hidden game: description and controls only, no game id, title or genre. Our scoring cell, trace and tables work unchanged.

### Baseline run P1, protocol written before any result

- **What:** the submission's agent (base plus five levers), `model` kind, the 14 practice games in the pack's order, 10 minutes each, one pass, trace on. `gga-research-a` version 4. The wait for the model server is raised from 20 to 75 minutes so a slow load (F22, F24) does not waste the run.
- **Questions:**
  1. Do all 14 games load, start and report a score under our runner?
  2. Which games are usable for comparing agents, meaning the score is neither stuck at zero nor at the cap?
  3. What does the trace show on each kind of game: who plays, and are there failures of the F21 kind?
- **What one pass cannot say:** how much each game swings between identical passes. That needs a second pass, and decides how many passes a comparison needs.
- **Outside figure to compare with, not a target:** another participant reports 0.360 for the unchanged base on the 11 playable games of the original pack.

### Run P1, results (`gga-research-a` version 4, 12:28 to 15:03 UTC, 2.6 GPU hours)

One pass, so every figure below is a single game. No comparison is drawn from it.

| Game | Genre | Score | Raw best | Who played | Best score first reached |
|---|---|---|---|---|---|
| black_hole_square | Puzzle | 0.500 | 6 | actor, turn by turn | minute 9 |
| g2048 | Puzzle | 0.407 | 3260 | controller 94% | minute 3 |
| canvas_cruiser | Racing | 0.398 | 1.99 | controller 88% | minute 10 |
| canvas_td | Tower defence | 0.396 | 198 | actor | minute 10 |
| bounce_back | Action | 0.250 | 1001 | controller 79% | minute 2 (1000) |
| a_dark_room | Incremental | 0.207 | 62 | controller 59% | minute 10 |
| pulsegrid | Rhythm | 0.202 | 121442 | controller 43% | minute 10 |
| puttlab | Sports | 0.200 | 2 | actor, turn by turn | minute 6 |
| progress_knight | Simulation | 0.142 | 57 | actor | minute 10 |
| zero_volt_x | Shooter | 0.137 | 2730 | controller 81% | minute 3 |
| klondike | Card | 0.077 | 4 | actor, turn by turn | minute 10 |
| elematter | Tower defence | 0.050 | 1 | actor | minute 6 |
| space_huggers | Platformer | 0.048 | 124 | controller 73% | minute 3 |
| radius_raid | Shooter | 0.011 | 430 | controller 89% | minute 10 |
| **Mean of 14** | | **0.216** | | | |

Answers to the three questions:

1. **All 14 games loaded, played 10 minutes and reported a score.** 0 agent exceptions, 0 action errors, 0 driver errors, no reader lost. The model server was ready in time; the first game started 415 s after notebook start.
2. **No game is stuck at zero or at the cap.** Scores run from 0.011 to 0.500, so all 14 can in principle show a gain or a loss. How much each swings between identical passes is not known yet (run P2).
3. **The trace** is in F25 to F27.

The outside figure (0.360 for the unchanged base on 11 games of the original pack) is not comparable: this is the corrected copy, all 14 games count, and it is one pass.

### Findings

- **F25. In four of the eight controller games the score stopped rising by minute 3.** g2048 (3260), zero_volt_x (2730), space_huggers (124) and bounce_back (1000, then +1) reached their final best in the first two or three minutes and gained nothing in the seven that followed. The coach's own notes show why in three of them: the game was lost and restarted, and the later attempts never got back to the first one's level (zero_volt_x: score 615 at 109 s, then "Score 0" in every sampled note from 152 s on; g2048: later runs at 264 to 2112 against a best of 3260; bounce_back: back at level 0 from 185 s). In these games the controller running during the best stretch was replaced and nothing as good was written again. This is what a "keep the best controller" change would act on.
- **F26. Controllers are rewritten constantly in every controller game but one.** Controllers started in 10 minutes: bounce_back 35, space_huggers 34, radius_raid 31, canvas_cruiser 23, zero_volt_x 22, a_dark_room 19, pulsegrid 18, and g2048 3. g2048, the one game where a controller was left alone, has the highest score of the eight. One game is not evidence that leaving controllers alone helps; it is the reason to test it.
- **F27. The missing `CODE:` label (F21) is not an Asteroid quirk, and the repair works here too.** The coach left the label out 10 times in pulsegrid and once in canvas_cruiser; the agent picked up all 11. Without `code_unlabelled`, pulsegrid would have lost 10 of its 18 controllers.
- **Smaller observations, not followed up:**
  - space_huggers had 3 "scene change" stops, the first game seen where `ctl_resume` has something to act on.
  - zero_volt_x had 3 controllers rejected ("type is not allowed": the coach built a stand-in object with `type(...)`).
  - Six games never got a controller: three turn-based ones (black_hole_square, klondike, puttlab) and three the actor played alone (canvas_td, elematter, progress_knight). Their mean (0.228) is no lower than the controller games' (0.207).
  - In g2048 the coach described the board as "paused (dimmed)" in 76 of 91 replies. Not checked whether that is the game-over overlay or something our runner does.

### Next

- **Run P2:** the same notebook again, unchanged (`gga-research-a` version 5), to learn how much each game swings between identical passes. Protocol: nothing is compared with P1 beyond per-game difference and the difference of the two means. It decides how many passes a comparison of two agents needs.
- **Then** the "keep the best controller" change as a lever with a switch, compared in alternating passes on the eight controller games.

### The `keep_best` lever (built 2026-12-29, not measured)

- **What it acts on:** F25 and F26. The coach replaces its controller every 15 to 22 s whether or not the last one was earning points.
- **What it does when on:**
  1. Each coach reply carries a `SCORE:` line read off the screen. The points gained since the previous reading are credited to the controller that played in between, split by time when the controller changed in that interval. A falling score (a new run) earns nothing.
  2. The best controller is the one with the most points per second over at least 12 s of play.
  3. When the controllers that replaced it have played 60 s and earned less than a quarter of its rate, the agent puts it back, holds it for 30 s against new code from the coach, and tells the coach why in the controller status. `CODE: none` and the base's own stops (frozen screen, scene change, errors) still end it.
  4. If it earns nothing in that second run it stops being "the best", so it is not put back again and again.
- **Where it is:** `tools/levers.py` (`KEEP_BEST`, ours), in the default build but **switched off** (`KEEP_BEST = False`), so the submission notebook plays as before. Five tests cover the score parser, the crediting, the return, the hold and the dismissal on a stand-in agent.
- **A bug the tests caught before any run:** a dismissed controller was crowned again at once from its old record.
- **Limits known before measuring:**
  - It needs a number in the coach's `SCORE:` line. In space_huggers the coach wrote "Level 1, Enemies 11, Lives 6", which reads as a constant 1, so the lever would do nothing there.
  - A misread score credits the wrong controller.
  - The best controller of an early, easy phase may be wrong for a later one; the hold then costs up to 30 s per return.
- **How it will be measured:** one session, arms `{"base": {"KEEP_BEST": False}, "keep": {"KEEP_BEST": True}}` alternating over repeats on the eight controller games of the practice pack, after run P2 has shown how much those games swing between identical passes. Not started.


### End state, 2026-12-29 evening

- **On hold by the owner's decision:** no Kaggle GPU runs until the public score of submission 60663317 is in. Nothing is queued or running.
- **Waiting for a go-ahead, in this order:**
  1. Run P2, the identical second pass, on the eight controller games of the practice pack (about 1.5 GPU hours).
  2. The `keep_best` on/off comparison on the same eight games.
- **Submission 60663317: public score 0.362** (complete by 17:59 UTC). The first submission, the unchanged base, scored 0.357. The expectation written before submitting was 0.33 to 0.39. A difference of 0.005 is inside the spread of repeat submissions of one notebook (about 0.02 to 0.03), so this is one more read of the base's level and no evidence for or against the five levers.

## Day 2, fifth part (2026-12-29 evening): the first comparison on the wider instrument

The owner lifted the hold on GPU runs for this one run after the second submission's score came in (0.362).

### Run K1, protocol written before any result

- **Question:** does `keep_best` change the score on the eight controller games of the practice pack?
- **What:** `gga-research-a` version 5. The submission's agent (base plus the five levers that are on), `model` kind. Games, in this order: g2048, radius_raid, zero_volt_x, space_huggers, bounce_back, a_dark_room, canvas_cruiser, pulsegrid. 10 minutes each, trace on.
- **Arms, alternating in one session:** pass 0 `base` (`KEEP_BEST = False`), pass 1 `keep` (`True`), pass 2 `base`, pass 3 `keep`. Four passes of eight games, about 5.5 GPU hours.
- **Decision rule, unchanged from day 1:**
  - Per game: the arms differ only if the two scores of one arm do not overlap the two of the other.
  - For the eight-game mean: the arms differ only if the gap is more than twice the pooled standard deviation of the pass means.
  - Anything else is "no evidence".
- **What would make it a submission candidate:** the mean rule met in favour of `keep`, and no game where `keep` is lower by the per-game rule. Otherwise the lever stays off.
- **Mechanism checks, whatever the scores say:**
  1. How often the lever acted in the `keep` passes ("best back", "held", "best dismissed" events), and in which games.
  2. That it never acted in the `base` passes.
  3. Agent exceptions, action errors, and any `keep_best error` line in the log.
  4. For each return: what the score did in the 30 s after it.
- **What this run cannot say:** two passes per arm give a rough spread only. P1's scores (one earlier pass of the base arm in another session) are context, not part of the rule.
- **Expectation, stated now:** most likely "no evidence". The lever can only act where the coach writes a plain number as the score; from P1's notes that is g2048, radius_raid, zero_volt_x and pulsegrid, and perhaps bounce_back.

### Run K1, results (`gga-research-a` version 5, 18:01 to 23:38 UTC, 5.6 GPU hours)

- **Health:** all 32 games scored. 0 agent exceptions, 0 action errors, 0 driver errors, no `keep_best error` line. The first game ended 955 s after the start, so the model was ready in time.
- **Verdict by the rule: no evidence. The lever stays off and is not a submission candidate.**
  - Eight-game mean: `keep` 0.222 (passes 0.267, 0.177), `base` 0.168 (passes 0.171, 0.166). Gap 0.053, pooled sd 0.045, so the gap is under the bar of 0.090.
  - canvas_cruiser is lower with `keep` by the per-game rule, which alone rules the lever out as a candidate.

| game | base, pass 0 | keep, pass 1 | base, pass 2 | keep, pass 3 | per-game rule |
|---|---|---|---|---|---|
| g2048 | 0.642 | 0.350 | 0.300 | 0.391 | no evidence |
| radius_raid | 0.013 | 0.023 | 0.022 | 0.035 | keep higher |
| zero_volt_x | 0.050 | 0.055 | 0.050 | 0.127 | keep higher |
| space_huggers | 0.046 | 0.220 | 0.046 | 0.046 | no evidence |
| bounce_back | 0.251 | 0.251 | 0.252 | 0.000 | no evidence |
| a_dark_room | 0.047 | 1.000 | 0.363 | 0.390 | keep higher |
| canvas_cruiser | 0.199 | 0.165 | 0.199 | 0.136 | keep lower |
| pulsegrid | 0.120 | 0.069 | 0.094 | 0.289 | no evidence |
| **mean** | **0.171** | **0.267** | **0.166** | **0.177** | no evidence |

### Mechanism checks: the lever hardly acted, and never raised a score

1. **How often it acted:** in 2 of the 16 `keep` games, both in pass 3: zero_volt_x and pulsegrid, two returns each. In the other 14 it did nothing at all.
2. **In the `base` passes:** never, as intended.
3. **Errors:** none (see health).
4. **What each of the four returns did:**
   - zero_volt_x, 302 s: the returned controller earned nothing and was dismissed at 340 s. The game's best (2545) had been reached in minute 3, before the lever first acted.
   - zero_volt_x, 556 s: one reading of 1000 afterwards, then 0. The best did not move.
   - pulsegrid, 186 s: readings of 0 afterwards, dismissed at 226 s. The game's best (173542) came in minute 5 from a controller the coach wrote after the dismissal.
   - pulsegrid, 521 s: readings between 3049 and 16022 afterwards, far under the best.
- **So the per-game "keep higher" verdicts are not the lever's doing.**
  - a_dark_room: no controller was started in any of its four games, so the lever had nothing to act on. The 1.000 came from a game the coach chose to play in turn mode.
  - radius_raid: the lever never acted.
  - zero_volt_x: the higher score was reached before it acted.
  - The same holds for "keep lower" in canvas_cruiser: the lever never acted there, and pass 3 had no controller at all.

### Why it acted so rarely

Counted from the coach's `SCORE:` lines in the 16 `keep` games:

- **No rising number to credit (7 games):** bounce_back (a constant "0" or "1000"), space_huggers ("Level 1, 8 kills, Lives 6", read as a constant 1), canvas_cruiser ("?" or one constant), zero_volt_x pass 1 (3 rises in 10 minutes).
- **No controller to put back (2 games):** a_dark_room, played by the actor or in turn mode.
- **The controller was already kept (2 games):** g2048 started 2 controllers per game and the coach kept renewing them.
- **Successors kept earning (2 games):** radius_raid, where the score rose in 59 and 73 of the readings, so no controller fell under a quarter of the best one's rate.
- **Conditions met (2 of the remaining 3):** zero_volt_x pass 3 and pulsegrid pass 3; pulsegrid pass 1 had rises but no return.

### Findings

- **F28. `keep_best` as built does not help.** It needs a rising on-screen number, several controllers and a slump, and that came together in 2 of 16 games. Where it did act, the old controller earned nothing twice and little twice. In both games the score resets to 0 at each death, so "points per second" mostly measured where in a run a controller happened to play, not how good it was.
- **F29. This instrument is noisier than P1 suggested.** Since the lever was inert in 14 of 16 `keep` games and raised nothing in the other 2, the four passes are close to four passes of one agent. Their means are 0.171, 0.267, 0.166, 0.177: sd 0.048. One game gives most of that: a_dark_room ranged from 0.047 to 1.000 (sd 0.40). Without it the pass means are 0.189, 0.162, 0.138, 0.146 (sd 0.022).
- **F30. What that means for measuring:** with a pass-to-pass sd of 0.048, a real gain of 0.03 on this eight-game mean would need about 20 passes per arm (some 50 GPU hours) to show. Two passes per arm can only show gains of about 0.1 or more. The two `base` passes agreeing to 0.005 was luck, not precision.
- **F31. Single games swing on one early choice.** a_dark_room: live mode gave 0.047 and 0.363, turn mode 0.390 and 1.000 (n = 2 each, not a tested difference). bounce_back: three games stopped at 1003 to 1009 points, the fourth scored 0 after the agent walked into a side room and never reached the first portal. space_huggers: 123 points three times, 210 once.
- **F32. The coach's score reading is often wrong or not a score.** bounce_back pass 3: it wrote "1000" for 10 minutes while the real score was 0. space_huggers: it writes kills and lives. canvas_cruiser: "?" in most replies. Any lever that steers by the coach's `SCORE:` line inherits this.
- **F33. A repeated coding slip.** In bounce_back pass 3 the agent rejected six controllers in a row for `AttributeError: 'tuple' object has no attribute 'x'`: the coach set the player to a plain `(500, 500)` and then used it as a blob. The reject reason went back to the coach each time and it repeated the slip.

### Next

- **`keep_best` stays in the notebook switched off.** Nothing here argues for a new `gga-submission` version or a submission.
- **Candidates this run points to, none built:**
  1. A scoring signal the agent measures itself instead of the coach's reading (F32). The harness's own score is not available to the agent in the competition, so this would have to come from the screen.
  2. Telling the coach in the prompt that `s.me()` and `s.find()` return blobs and that positions it invents must be blobs too, or accepting tuples in the helper functions (F33).
  3. For measuring: drop a_dark_room from the comparison set or treat it separately (F29), and prefer trace counts over scores for deciding whether a mechanism works, as on day 2.
- **GPU runs are on hold again:** the go-ahead covered this one run.

## Day 3 (2026-12-30): where the 46 traced practice games stall

No GPU and no download: this reads the traces of runs P1 (14 games) and K1 (32 games) that are already on disk. For each game it takes the minute of the last gain from `best_by_minute`, the time the harness's reader spent in each game state, the mode timeline, the controller events, and the coach's `SCREEN`, `SCORE`, `LEARNED` and `PLAN` lines around and after the last gain. The cause of each stall is my reading of those lines; the counts beside it are from the trace.

### The sort

| cause | games | plays | mean score | what the trace shows |
|---|---|---|---|---|
| **A. Cannot get around the level** | space_huggers, bounce_back, canvas_cruiser | 15 | 0.17 | The coach writes "stuck", "pinned", "wedged" or "blocked" in 17% to 61% of its replies (2% in the one play where it only repeated itself, F38). The camera follows the player, so the player is always near (500, 490) and the controller cannot tell where it is or whether it moves. |
| **B. Plays a fixed pattern, dies, starts over** | zero_volt_x, radius_raid, pulsegrid, g2048 | 20 | 0.17 | The score resets with each run. Restarting works. No later run beats an early good one because the controller does not react to what is on screen. |
| **C. Too few moves per minute** | klondike, black_hole_square, puttlab, a_dark_room, progress_knight, canvas_td | 10 | 0.33 | Turn-based and idle games. The score climbs to the last minute; the agent is correct but slow. |
| **D. Wrong belief about the score** | elematter | 1 | 0.05 | The coach decided the score was "locked at max" and waited; the real score was 1 of 20. |

### Findings

- **F34. A stall is not a missed restart.** The reader's own clock shows more than 10 s outside the `playing` state in one game only: g2048, 17 to 54 s per play. The idea that games sit on a game-over screen is wrong for these 14 games.
- **F35. "Best by minute 3" (F25) is mostly an early lucky run, not a blocker.** 9 of 46 plays had their final best by minute 3; 7 of the 9 are group B games, where each death resets the score. zero_volt_x is the clearest: its points come as rare 1,000-point kills, and four of five plays never beat their minute-3 best.
- **F36. Group A, navigation, is the same failure in three games.**
  - space_huggers: four of five plays end at 123 or 124 (level 1). The player ends up on a pillar, under a ladder it cannot climb, or one tier below the last enemies. One controller aimed at the player's own helmet.
  - bounce_back: four of five plays end on level 1 with 1 to 9 coins. The player is caught in bushes or never finds the portal.
  - canvas_cruiser: in all five plays the car leaves the road and is pushed into the boundary, often for minutes ("controller keeps sending ArrowUp pushing car into wall").
  - The one space_huggers play that reached level 2 (0.220) was played by the actor for 84% of the time, not by controllers.
- **F37. Group B is a skill ceiling, not a stall.**
  - g2048: the controller alternates Down and Left without reading the board. Runs end between 1,000 and 5,000.
  - pulsegrid: a rhythm game. Hitting notes needs finer timing than a 5 Hz controller has, so the coach falls back to pressing all four keys.
  - radius_raid: the score climbs at 25 to 30 points per 6 s, steadily. The pack's reference is about 39,000, so the best play reached 3.5%.
  - zero_volt_x: see F35.
- **F38. The coach sometimes sends the same reply again and again.** In 4 of 46 plays it repeated its whole reply, word for word, for 100 s or more: canvas_cruiser 417 s (37 of 44 replies identical, the same `ACT` 41 times), 162 s and 103 s; bounce_back 221 s (the play that scored 0). The repeated replies are short and vague, with no coordinates.
- **F39. Group C is limited by how fast the agent moves, and that can be counted.**
  - Share of game time in `turn-wait`: klondike 96%, black_hole_square 94%, puttlab 72%, a_dark_room 76% and 83% in its two turn-mode plays.
  - black_hole_square: 27 coach replies in 10 minutes, one every 22 s; 6 puzzles solved, each reply playing at most 3 clicks.
  - klondike: 106 replies, 4 points. (Corrected in F43: klondike is held back by failed inputs, not by pace.)
- **F40. The agent's own "unstick" probes disturb games that are meant to stand still.** a_dark_room's worst play (0.047) spent 18% of the game in unstick probes; a "restart the game?" dialog and a sound dialog appeared in it, and the reader's last value and best were both 0, which points to a restarted page. Other plays with unstick time: a_dark_room 9%, canvas_td 8%, progress_knight 6%.
- **F41. Other blocking screens, each seen once:** bounce_back sat 40 s on "Game Over! Press Escape" while its controller clicked at enemies; canvas_cruiser froze with the race clock stopped at 414 s, first reported 466 s into the game and still frozen at the end, after the agent had tried Escape, P and R; a_dark_room ended one play on an event dialog with "all clicks failing".
- **F42. The coach's `SCORE:` line is not the score in 5 of 14 games** (extends F32): elematter (waves; the reader counts something else), canvas_cruiser ("?" or lap and position), space_huggers (kills and lives; the reader counts 100 per level plus kills), a_dark_room (wood), bounce_back in one play ("1000" while the reader showed 0).

### What follows from the sort

Ordered by how much of the lost score each cause covers and how checkable a fix is without a noisy score:

1. **Break the repeated reply (F38).** When the coach's reply is identical to its last three and the screen has not changed, say so in the next prompt and drop the old plan. Deterministic, testable on a stand-in agent, and the count of repeated replies in a trace shows whether it works. It affects 4 of 46 plays, up to 70% of a game.
2. **Keep "unstick" out of still games (F40).** Do not probe when the coach has chosen turn mode or has just described a static screen as normal. Checkable by the unstick share in the trace.
3. **More moves per minute in turn mode (F39).** Longer batches per reply and a shorter wait. Moves per minute is a count; the score in these games rises with it.
4. **Give controllers a sense of movement (F36).** A helper that reports how far the screen scrolled since the last call, and a ready-made "blocked: try another direction" routine, for games where the camera follows the player. This is the largest group it could help (15 plays, three games) and the largest build.
5. **Group B has no cheap general fix.** Each game needs its own reading of the screen (the 2048 board, the rhythm lanes). This is probably where the leaders' margin comes from, and it is the open question for the forum reading.

None of this is built. Items 1 to 3 are small and can be built and unit-tested on CPU; measuring them on real games needs a GPU run and a go-ahead.

## Day 3, second part (2026-12-30): three levers from the stall sort, built switched off

No GPU run. Built on CPU, unit-tested on stand-ins for the agent, and added to the notebook with their switches off, so the notebook plays as before.

### A correction first

- **F43. Pace is the limit in fewer turn games than F39 said.** Counted from the coach's replies in the six group C games:

| game (play) | replies | moves per reply | replies reporting a failed input | reply every |
|---|---|---|---|---|
| black_hole_square | 27 | 3.8 | 0 | 22 s |
| klondike | 106 | 1.3 | 43 | 5 s |
| puttlab | 45 | 1.1 | 16 | 11 s |
| a_dark_room, turn mode (2 plays) | 60, 48 | 1.3, 1.1 | 14, 18 | 8 s |

  - black_hole_square is limited by pace: every input works and a reply takes 22 s.
  - klondike and puttlab are limited by inputs that do not land (drags that miss the card or the ball): 41% and 36% of their replies report one. More moves per minute would not fix that.
  - In four of these five plays the coach plays about one move per reply, which is what the pace lever acts on.

### The levers

| lever | acts on | what it does when on | how a trace shows it |
|---|---|---|---|
| `echo_break` | F38 | After 3 replies in a row with the same `SCREEN`, `SCORE`, `PLAN` and `ACT`: the next request carries a warning saying so, and the coach's conversation starts afresh, so the copies are no longer in front of it. Its journal of the game stays, with one copy of the repeated reply. Every further equal reply acts again. | `echo break` events; the count of repeated replies |
| `probe_guard` | F40 | The blind "unstick" clicks and key taps are withheld while the coach's latest reply, at most 75 s old, clicks or drags itself or chose turns mode. The actor plays that step instead. Mouse aim in a shooter (`hold d+Mouse x y`) does not count. | `probe guard` events; the `unstick` share of game time |
| `turn_pace` | F39, F43 | From the third turn reply on, while the coach averages under two moves a reply, its turn-mode status line gives the measured pace and asks for every sure move in one `ACT`. | moves per turn reply |

- **Where they are:** `tools/levers.py` (all three ours), in the default build with `ECHO_BREAK`, `PROBE_GUARD` and `TURN_PACE` set to `False`. `tools/trace_report.py` now prints repeated replies, withheld probes and moves per turn reply for every traced game, lever on or off.
- **Tests:** 9 new tests on the levers and 2 on the trace report. They cover each rule, each "switched off leaves the base's decision" edit, and that the names the levers use exist in the base.

### What the rules would have done on the 46 traced games

These are counts of where each rule's condition was met in games played without the levers. They say the rules aim at the right places; they do not say what the score would have been.

- **`echo_break`:** met in 4 of 46 plays, exactly the four of F38 (first at 63 s, 95 s, 122 s and 171 s into the game), and in no other play.
- **`probe_guard`:** 535 of the 771 unstick probes would have been withheld: a_dark_room 304 of 360, canvas_td 97 of 117, puttlab 47 of 47, canvas_cruiser 30 of 41, progress_knight 27 of 90.
- **`turn_pace`:** the note would have shown in klondike, puttlab and both turn-mode plays of a_dark_room, and not in black_hole_square.

### Limits known before measuring

- **`echo_break`:** the coach samples its replies (temperature 0.6), so the repetition comes from what it has in front of it, and a fresh conversation should break it; whether the new reply is any better is not known. The first request after a break is longer (the brief and journal again) and loses the cached prefix once.
- **`probe_guard`:** on a real menu where the coach's own click keeps missing, the probes no longer come to the rescue until the coach switches to keys. In progress_knight most probes would still run, because the coach's replies there carry no click.
- **`turn_pace`:** it is a sentence in the prompt. The coach may ignore it, or chain moves it is not sure of. It does nothing about failed inputs, the larger problem in klondike and puttlab (F43).

### How they would be measured

One session, one pass each with the lever off and on, on the games where each acts, judged by the trace counts above and not by the eight-game mean (F29, F30):

- `echo_break`: canvas_cruiser and bounce_back. Needs the repetition to occur, which it did in 4 of 10 plays of these two games.
- `probe_guard`: a_dark_room, canvas_td, puttlab.
- `turn_pace`: klondike, puttlab, a_dark_room, black_hole_square.

Not started: it needs a GPU run and a go-ahead. The notebook on Kaggle is unchanged (version 5).

## Day 3, third part (2026-12-30): run S1, the three levers on and off

The owner approved this one run: seven games, four passes, about 4.8 GPU hours.

### Run S1, protocol written before any result

- **Question:** does each lever do what it was built to do, counted in the trace?
- **What:** `gga-research-a` version 6. The submission's agent (base plus the five levers that are on), `model` kind, 10 minutes a game, trace on. Games, in this order: canvas_cruiser, bounce_back, a_dark_room, canvas_td, puttlab, klondike, black_hole_square.
- **Arms, alternating in one session:** pass 0 `base` (`ECHO_BREAK`, `PROBE_GUARD`, `TURN_PACE` all `False`), pass 1 `fix` (all three `True`), pass 2 `base`, pass 3 `fix`. 28 games.
- **Judged by counts, per lever** (the seven-game mean is reported but decides nothing: F29, F30):
  1. **`echo_break`** (canvas_cruiser, bounce_back; 4 `fix` plays). Works if, in every `fix` play with an `echo break` event, no more than 2 further repeated replies follow the first break. If no `fix` play has the event, the verdict is "not observed", which is likely: the repetition occurred in 4 of 10 earlier plays of these games.
  2. **`probe_guard`** (a_dark_room, canvas_td, puttlab; 6 plays per arm). Works if the `unstick` share of game time in `fix` is under a quarter of the `base` share in each of the three games. Harm sign: a `fix` play that sits more than 30 s outside the reader's `playing` state, or scores 0.
  3. **`turn_pace`** (klondike, puttlab, black_hole_square, and a_dark_room plays in turns mode). Works if moves per turn reply are higher in both `fix` plays than in both `base` plays of a game, in at least two games. Harm sign: the share of replies that report a failed input rises the same way.
- **Scores:** per game by the unchanged rule (the arms differ only if their two scores do not overlap). A lever is ruled out if a game it acted in is lower by that rule.
- **What would make a lever a candidate for the submission notebook:** its count criterion met, no harm sign, and no game lower. Switching one on in `gga-submission` and submitting are separate decisions for the owner.
- **What this run cannot say:** the three are on together, so a score change in a game where two of them act (a_dark_room, puttlab) cannot be split between them. Two plays per arm and game give a rough spread only.
- **Expectation, stated now:** `probe_guard` meets its criterion; `echo_break` is not observed or seen once; `turn_pace` is uncertain; no score difference by the rule.

### Run S1 has not started: the account's weekly GPU quota is used up

- **What happened:** the upload at 04:52 UTC on 2026-12-30 was refused with "Maximum weekly GPU quota of 30.00 hours reached". Nothing was uploaded; `gga-research-a` is still version 5 (run K1).
- **Not retried:** a quota refusal does not clear by waiting a few minutes, unlike the two-session limit.
- **Ready to go:** the research copy is built in `runs/notebooks/gga-research-a/` (50 cells, all code cells parse, the three switches `False` with `SCORE_ARMS` turning them on in the `fix` passes). The protocol above stands unchanged for when it runs.
- **What the quota also blocks:** saving a new version of `gga-submission`, since a saved version runs on GPU. Submitting an existing version is done by the competition's own rerun.

## Day 3, fourth part (2026-12-30): every public notebook and the forum

The owner asked whether any public notebook or discussion holds a merge we are missing. The full account is the last section of `docs/PUBLIC_NOTEBOOKS.md`; this part records what it changed here. No GPU was used and nothing was uploaded or submitted.

### Findings

- **F44. The base throws away number-key presses.** Its command list offers the model the keys `1 2 ...`, but `tap 1` is read as a count with no key and yields no command. In our 46 traced plays (5,860 command parts) 61 `tap <digit>` and 4 `tap =` were dropped, all 61 in the tower-defence game, in replies such as `tap 1; click 250 310; click 340 310`: the tower was never selected before the clicks. Five public authors carry a fix. Lever `digit_keys`, **on**. Where it has been read on the leaderboard it shows no gain (goodpjw2008: mean 0.354 over nine reads and over three), so this is a repair, not a claim about the score.
- **F45. The base never calls the harness's drag tool.** It looks for parameters named `x1, y1`; the tool has `x, y`. Every drag is therefore the base's own sequence: six jumps of 30 ms. In our traces drags do not fail more often than clicks (klondike: a failure is reported after 11 of 41 drags and after 28 of 63 clicks), so there is no evidence it costs points. Lever `fine_drag` plays a drag as the harness's tool would; **off**.
- **F46. One public build reads above the family's average, and three changes set it apart.** jiaweiliu159: 0.385, 0.394, 0.393, 0.366, 0.395 (mean 0.387). The nearest build with many reads is goodpjw2008's B2: mean 0.366 over 25. The difference between the two builds is a reasoning allowance by kind of coach call (600 / 1,300 / 2,000 tokens), a prompt paragraph asking for a controller in the first reply of a fast game, and an immediate second request after a failed controller. Different accounts, different days, no control arm, and picked as the best of about two hundred authors' reports: a lead, not a result. Levers `think_tiers`, `controller_first`, `ctl_repair`, all **off**.
- **F47. Our local comparisons played one level per game.** The base's configuration sets the level seed to 0; the evaluation derives one per game from a secret value. Every repeat we have run so far (P1, K1, the night runs) is therefore a repeat of the same level, and the spread we measured leaves out the level-to-level part. New switch `SCORE_SEEDS`: pass k of a comparison plays seed number k, so the arms of one pass share a level and passes differ. `tools/play.py` sets and restores the seed around each game.
- **F48. Nothing else public is shown to beat the base.** Nine sets of repeat reads by eight authors put this family at 0.352 to 0.376. Changes we have built or considered were measured by others and came out flat: a repeat warning (our `echo_break`), a controller ledger with rollback (our `keep_best`), a start-step cap, coach budgets, a model swap, fine-tuning. Our `motion_cues` is the one form of the earlier-frame idea that did not lose in its author's own test.
- **F49. The public score of this family is at least half scripted games.** Solvers alone read 0.196 to 0.254; the agent without them 0.125 to 0.199. The private leaderboard has none of the four sample games.

### What was built

| Lever or switch | State in `gga-submission` | Tests |
|---|---|---|
| `digit_keys` | on | parse of `tap 1`, `tap 1 3`, `hold 2 300`, `tap =`; every other command unchanged; off equals the base |
| `fine_drag` | off | step count and total time inside the 1.5 s commit window; off equals the base |
| `think_tiers` | off | allowance per kind of call; off passes the base's one allowance |
| `controller_first` | off | the paragraph is added to the coach's instructions only when on |
| `ctl_repair` | off | the request is brought forward for 3 s, twice in a row at most, never while a controller runs |
| `SCORE_SEEDS` | `None` (the base's fixed level) | two arms of one pass play the same seed; the seed is restored after the game |

The built notebook has 14 levers, 8 of them switched off. With the switches as built it plays as version 5 (submitted, 0.362) does, except for `digit_keys`.

### What this does not settle

- **No score has been measured for any of it.** The account's weekly GPU quota is used up until Saturday 2027-01-02 00:00 UTC, which blocks both a measurement run and saving a new version of `gga-submission`.
- **Open defect reports we have not checked** (table in `docs/PUBLIC_NOTEBOOKS.md`): the frozen-screen threshold on small sprites, the actor's history of commands that never ran, controllers that cannot find the player, held attack keys.

### Proposed measurement, not started

- **Run J1** (after the quota returns, needs the owner's go-ahead): the three F46 levers on and off, alternating passes in one session, each pass on its own seed, on the games where the coach writes controllers (canvas_cruiser, radius_raid, zero_volt_x, space_huggers, bounce_back). Judged first by counts in the trace: time to the first running controller, and seconds without a controller after a failure.
- **A check of `digit_keys`** on canvas_td in the same session: number keys pressed, towers built.
- **The leaderboard itself is the only measure of a 0.02 difference**, at one read a day: about 15 reads per version (haileycheng's estimate, in line with goodpjw2008's spread).

## Day 6 (2027-01-02): run J1, the three jiaweiliu159 levers on and off

The owner approved this one run on 2026-12-30 for the day the GPU quota returns: the three F46 levers on and off on five controller games, plus the number-key check, about 4 GPU hours. Run S1 (approved earlier, never started) is not part of it.

### Run J1, protocol written before any result

- **Questions:** do `think_tiers`, `controller_first` and `ctl_repair` do what they were built to do, counted in the trace? Does the model use number keys once `digit_keys` lets them through?
- **What:** `gga-research-a` version 6. The agent of `gga-submission` as built today, `model` kind (no sample-game scripts), 10 minutes a game, trace on, practice pack attached.
- **Arms, in this order in one session (six passes, 22 games, 220 game minutes):**

| Pass | Arm | Switches | Games | Seed |
|---|---|---|---|---|
| 0 | `base` | the three levers `False` | canvas_cruiser, radius_raid, zero_volt_x, space_huggers, bounce_back | 0 |
| 1 | `fix` | the three levers `True` | the same five | 0 |
| 2 | `keys_off` | the three `False`, `DIGIT_KEYS = False` | canvas_td | 0 |
| 3 | `keys_on` | the three `False`, `DIGIT_KEYS = True` | canvas_td | 0 |
| 4 | `base` | as pass 0 | the same five | 1 |
| 5 | `fix` | as pass 1 | the same five | 1 |

- **New in the trace for this run:** the game time at which each coach reply was read (so far only the time of the request was kept), and the base's running totals of coach calls, seconds and fallbacks after each game.
- **Baseline from the 25 earlier plays of the five games** (runs P1 and K1, all on seed 0): a controller started in 23 of 25 plays, the first one at 25 s (median; 4 to 53 s). 20 controller failures with no controller running were followed by the next coach request after 12.5 s (median; 1.2 to 41 s), 13 of them in two plays.
- **Judged by counts, a "pair" being the `base` and `fix` play of one game in one pair of passes (10 pairs):**
  1. **The first reply arrives sooner (`think_tiers`).** Works if a game's first coach reply is read earlier in the `fix` play in at least 8 of 10 pairs. Harm sign: more coach fallbacks in the `fix` plays in total, or a first reply with neither an `ACT` nor a `CODE` field.
  2. **A controller runs sooner (`think_tiers` and `controller_first` together).** Works if the first controller starts earlier in the `fix` play in at least 8 of 10 pairs; a play without any controller counts as later than any start. With no effect, 8 or more of 10 happens by chance about once in 18 runs.
  3. **A failed controller is followed up at once (`ctl_repair`).** Works if the `fix` plays hold at least 3 failures with no controller running and the median time to the next coach request is under 4 s. Fewer than 3: "not observed". Harm sign: more than 3 coach requests inside any 10 s.
  4. **Number keys (`digit_keys`).** Reported: how many number-key commands the coach writes in each canvas_td play, and the score. In `keys_off` they are dropped and in `keys_on` played; that is a property of the parser, covered by unit tests. One play an arm decides nothing about the score.
- **Scores:** per game by the unchanged rule (the arms differ only if the ranges of their two plays do not overlap). The five-game mean is reported for each pass.
- **What counts as a measured increase**, for the owner's condition "submit if score increase": the five-game mean of `fix` above `base` in both pairs of passes, and the gap between the arm means larger than twice the pooled standard deviation of the pass means. Anything less is "no evidence", and nothing is submitted on the strength of this run.
- **What this run cannot say:** the three levers are on together, so a score change cannot be split between them. Two plays per arm and game give a rough spread. Practice games are not the hidden games, and the three levers are not jiaweiliu159's whole build. Seeds are passed to the games; whether each practice game uses them is not known.
- **Expectation, stated now:** criterion 1 is met. Criterion 2 is uncertain (6 or 7 of 10). Criterion 3 is not observed, or met on a handful of cases. No score difference by the rule, and no measured increase. The coach writes number keys in both canvas_td plays.

### Run J1, amendment before any result (2027-01-02, 21:15 local)

- **What happened:** version 6 of `gga-research-a` stopped in its first seconds. Kaggle did not attach `dabblingfrancis/gga-practice-pack-fixed`, whose owner has since made it private. No game was played.
- **Change:** version 7 attaches the original, `teddybrown414/gga-practice-pack`, which is still public. Games, arms, order, seeds and rules are unchanged.
- **What the swap affects:** of the six games used here the corrected copy had changed two. Canvas TD only lost an analytics script. In Bounce Back a click exactly on the player freezes the game for good in the original. Both arms are exposed to that, so the five-game mean is also reported without Bounce Back, and "a measured increase" must hold both with and without it.
- **Scores are compared only inside this run**, not with P1 and K1. The count baselines above came from the corrected copy.

## Day 6, second part (2027-01-02): controllers our engine refuses or misreads

While run J1 plays, the open defect reports were checked against our own 46 traced plays (runs P1 and K1).

- **F50. Most of the controllers the engine refuses fail for harmless habits of the coach's code, and the coach repeats the habit.** All 749 distinct controllers in the traces were replayed on synthetic frames by the built notebook's own code (`tools/replay_controllers.py`): 26 are refused, crash, or lose a key.
  - `type('P', (), {'x': 5, 'y': 6})()` as a small record: refused as "type is not allowed". In one Radius Raid play this happened seven times in a row, from 92 s to 172 s.
  - `p.x` where `p = (500, 500)`: "'tuple' object has no attribute 'x'". In one Bounce Back play this refused six controllers in a row, from 66 s to 237 s. That play scored 0; the other four scored 0.25. One play is not proof that the refusals were the cause.
  - `s.dist(f, x, y)` with separate coordinates: refused once.
  - **`hold wd+Mouse 500 300` loses both movement keys without any message**, so the player stands still on every diagonal. Six controllers; the Bounce Back play that scored 0 was one of the plays with it.
- **Lever `ctl_lenient`** (ours, **on**) accepts all four. With it, 10 of the 749 still have a problem: four were only cut short by our trace, five are real mistakes in the coach's code, and one writes a number where a key belongs. **None of the 723 controllers that had no problem changed a single command**, and a call costs the same 2.8 ms. The sandbox still refuses everything else it refused.
- **What this does not show:** a score gain. The refusals happened in 5 of 46 plays, far too few for a run of affordable size to show in a mean.
- **Not a defect here:** the harness refused none of our actions in 46 plays, so the "history of commands that never ran" report does not apply to what we have traced.

### Run J1, second amendment before any result: a wrong baseline (2027-01-02, 21:45 local, the run is playing)

- **The error:** the protocol says a failed controller was followed by the next coach request after 12.5 s (median of 20). That count skipped requests sent in the same step as the failure, and it included failures while another controller was still running. Counted properly there are 10 cases: eight at 0 to 1.2 s, one at 4.2 s, one at 12 s, median 0. **The base already asks again at once.**
- **What follows:** `ctl_repair` has almost nothing to repair, and criterion 3 as written would be met by the base too. Criterion 3 now works only if the `fix` median is under 4 s **and** the `base` median of this run is above it; expected verdict: not met. What costs time after a failure is the coach's thinking and its repeating the same refused habit (F50).
- Criteria 1, 2 and 4 and the score rule are unchanged. The judging script was written and dry-run on old traces before any result.

### Run S1, changes before it starts

S1 was approved on 2026-12-30 (seven games, four passes, about 4.8 GPU hours) and refused by the quota. It starts when J1 has finished, as `gga-research-b`, so that one GPU slot stays free. Protocol as written on 2026-12-30, except:

- The agent is today's: `digit_keys` and `ctl_lenient` are on in both arms.
- The two passes of each arm play seeds 0 and 1, as in J1.
- The original practice pack is attached. In it A Dark Room's score always reads 0, so that game is judged by its counts only and left out of every score statement.

### F51. The player tracker forgets too soon when directions are held long (2027-01-02, CPU only, simulation)

`s.me()` names an object the player only after the movement keys changed three times while it was followed, and it remembers 24 observations (4.8 s). A drawn arena (one player, 12 erratic objects, 30 s, 10 seeds per cell) gave, after the first 10 s:

| Direction held for | Player found, 24 observations | 36 | 48 | Wrong object, 24 / 48 |
|---|---|---|---|---|
| 1 s | 72% | 80% | 86% | 0.4% / 0.1% |
| 2 s | 45% | 61% | 67% | 0.1% / 0.9% |
| 3 s | 0% | 45% | 53% | 0.0% / 0.5% |

With no player on screen an object is still named 5.3% (24) and 2.7% (48) of the time at 1 s a direction, and under 1% at 2 and 3 s. The extra cost is under 1 ms a call (median).

- **New lever `long_track`** (48 observations), **off**. The evidence is a simulation only. Two sample games were recorded locally to check it and could not: Cavebots has no player moved by the keys, and the rounds of Off Line ended within seconds; the tracker found no player in either, with both settings. How long our controllers really hold a direction has not been measured.
- **Fix inside `ctl_lenient`** (on): `hold wd`, which the command parser already reads as w+d, was read as no movement by the tracker. It now reads it the same way.
- An earlier version of the simulation drew the player in scenes that were meant to have none; those numbers were thrown away.

### F52. In turn games the coach is asked while the ball is still rolling (2027-01-02, CPU only)

- **Cause:** the base calls the screen still when the average change of a 96 x 54 picture is under 0.4%. On an 800 x 600 screen an object must be 36 to 56 pixels wide to reach that (drawn discs, three colour pairs); a 12-pixel ball gives 0.02 to 0.05%. It also stops waiting 3 s after the move in any case.
- **Seen in play:** in our one traced Puttlab play (45 coach replies, score 0.2) nine replies describe a ball that is still rolling, and three put a lost shot down to it, for example "Previous drag did nothing (ball was still moving)".
- **New lever `small_motion`**, **off**: in turns mode the next request also waits while any single cell of that picture changes clearly against the one 0.6 s earlier, for at most 7 s after the move. Cells that keep changing (a clock, a light) are ignored, and after two turns in a row at the limit it stops waiting. In drawn scenes the request comes after the ball stops instead of at about 1 s; with no ball, or with a clock, it comes as early as before.
- **Cost if it is wrong:** up to 4 s more per turn in a scene with harmless small motion.
- The traces now record each turn request with "still moving" or "at rest", with the lever on or off.

### Run S1, third change before it starts: `small_motion` joins the `fix` arm

Written while J1 is playing and before S1 exists on Kaggle. Its own count criterion, for puttlab (two plays per arm):

4. **`small_motion`** works if the share of turn requests marked "still moving" is under a quarter of the `base` share in both `fix` plays. If the `base` share is under 10%, the verdict is "nothing to fix here". Harm sign: in klondike or black_hole_square the median wait after a move is more than 1.5 s longer in `fix` than in `base`.

It changes the number of turns per minute, so `turn_pace`'s criterion stays on moves per turn reply, which a longer wait does not change directly. Puttlab's score cannot be split between `probe_guard`, `turn_pace` and `small_motion`.
