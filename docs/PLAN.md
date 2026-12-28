# Generalist Gaming Agent — plan to win

Competition: https://www.kaggle.com/competitions/generalist-gaming-agent
Plan written 2026-12-28. Organised by milestones, each with an exit test. A milestone is done when its exit test passes, not when time has passed.

Fixed external constraints (the only dates in this plan):

- Entry and team-merger deadline: 22 Feb 2027
- Final submission deadline: 1 Mar 2027, 23:59 UTC
- 1 submission per day (cut from 5 on 22 Dec), each takes about 6 hours to score, 2 final selections

---

## 1. What decides the result

Facts from the competition pages, forum and public notebooks:

| Fact | Consequence |
|---|---|
| 32 games, 10 minutes each, one agent instance plays all back to back. 4 sample games are public, 28 are hidden. | Nothing game-specific can be prepared for the 28. |
| Public LB = 16 games **including the 4 sample games**. Private LB = the **other 16, all hidden**. Private decides the rank. | Scripted solvers for the sample games add about 0.25 to the public score and **zero** to the final rank. |
| Score per game is capped at 1 (human baseline) and floored at 0 (doing nothing). Final score is the plain mean. | Breadth beats depth. Moving a game from 0 to 0.3 is worth the same as 0.7 to 1.0, and is far easier. |
| The game runs at 20 fps with a decision point every 200 ms and never waits. | A perfect scripted player delayed by 0.4 s falls from 0.825 to 0.259 (public measurement). A VLM cannot be the hand on the controls. |
| Games are deterministic. Variance comes from the agent (sampling, reply timing). | Variance is ours to reduce. |
| The same notebook resubmitted moves by about ±0.035 on the public LB (many teams measured spreads of 0.03 to 0.07). | One submission cannot tell two variants apart unless they differ by more than about 0.05. The LB is a poor search tool. |
| Hardware: one RTX Pro 6000 (96 GB), no internet, 15 min startup limit, 90 s per decision, 9 h total. | Model server must be up in under about 13 min. SGLang startup has been measured at 554 to 937 s. |
| External data and pretrained models are allowed if freely available or reasonably priced. Winners must release code under MIT. | Fine-tuning on our own gameplay data is allowed. |

### Where the field stands

Public LB on 28 Dec 2026 (3,861 teams):

| Position | Public score | Implied mean on hidden games* |
|---|---|---|
| 1st (Daniel Franzen) | 0.588 | about 0.45 |
| 2nd (Preferred Gaming Agent) | 0.574 | about 0.43 |
| 5th (prize boundary) | 0.512 | about 0.35 |
| Best public notebook, best single run | 0.429 | about 0.24 |
| Same public stack, mean of repeats | about 0.37 to 0.385 | about 0.16 to 0.18 |

\* `(16 × LB − 4) / 12`, assuming the four sample games are solved by script. This is an inference: I have not seen the leaders' code.

Reading: hundreds of teams run the same public stack (Qwen3.8-Flash-Next on SGLang, a "coach" that thinks in the background, a fast "actor", and a coach-written Python controller). They sit at about 0.17 on hidden games. The prize zone needs about 0.35 and first place about 0.45 or more, and both will rise. The gap is roughly 2 to 3 times the public stack on hidden games. Prompt tweaks on the public stack will not close it.

### Strategy in five points

1. **Measurement first.** With 1 noisy submission a day, the team with a trustworthy local benchmark iterates far faster than everyone else. This is the main edge and it comes before any agent work.
2. **The LLM writes the player; code plays.** Control runs as a closed-loop program on pixels at 20 Hz. The model's job is to understand the game, write and repair that program, and judge whether it is working.
3. **Fix zeros before chasing high scores.** Rank work by how many games it lifts off the floor.
4. **Train the model, not just the harness.** Fine-tune the local model on good game-analysis and controller-writing traces from hundreds of open games. Public notebooks do not do this, and it is the most plausible source of a 2x gain.
5. **Lower variance and choose finals on means.** A deterministic agent plus selection on replicated means is how to survive the public-to-private shake-up.

---

## 2. Milestones

Dependencies: M0 → M1 → M2 gate everything. M3, M4, M5 follow in order. M6 starts as soon as M2 passes and runs alongside M3 to M5, because data generation has a long lead time. M7 needs M4. M8 runs continuously from M1 and must pass before M9.

### M0 — Verified understanding of the harness

**Status: done 2026-12-28.** Results in `HARNESS_FACTS.md`; tracer and viewer in `agents/` and `tools/`. Two items moved to M1 because they can only be measured on Kaggle: transport overhead per decision and model server startup time.

Work:
- Join the competition and accept the rules (needs the account owner). Download the 774 MB dataset.
- Read `gga/protocol.py` and `gga/game.py` end to end. Run the four sample games locally (`playwright==1.60.0`, Python 3.11+).
- Test by experiment, not by reading: how game time relates to wall-clock time, what exactly a late reply costs, how `sequence` behaves when replaced, what `obs.info` contains for a non-sample game, whether game order is fixed, whether memory may persist across games.
- Build a tracer: video of the game with actions, model inputs and outputs, and latency on one timeline.

Exit test:
- A short "harness facts" note in which every claim has an experiment behind it.
- Any run can be replayed in the tracer and a failure located to the second.

### M1 — Baseline reproduced on our hardware and on Kaggle

Work:
- Fork the public notebook with the best **mean** over repeats (not the best single score). Run it unchanged on a 96 GB GPU of the same class, and submit it unchanged.
- Keep the sample-game solvers in so the public score stays comparable with other teams, but always report the implied hidden-game score.

Exit test:
- End-to-end run on our hardware and on Kaggle with startup under 13 min.
- One public score inside the known band for that stack (0.35 to 0.43).

### M2 — Local benchmark we can trust

**Progress 2026-12-28:** score readers for the four sample games are written and checked (`local_readers/`, `tools/score_games.py --selftest`). A Kaggle notebook that runs the same scoring is built at `notebooks/gga_local_scoring/` and has not been run on Kaggle yet. Still to do: more games, human baselines, dev and holdout split, noise floor.

Work:
- Collect at least 60 open-licence browser games across the 10 genres. Starting points already shared on the forum: the 14-game practice pack (3 of them are broken and always score 0: bounce_back, pulsegrid, a_dark_room), the 41-game practice arena, the open jam test-set runner, the lookalike-game tracker, QuickGameBench.
- For each game: a score reader, a do-nothing floor, and a human baseline from our own 10-minute play. M0 finding: the public dataset ships no score readers, so local runs are unscored until we write one per game (JavaScript injected through the harness's own `gga.state.Reader` mechanism). Start with the four sample games.
- Score readers must report the best value reached during the run, as the evaluation does.
- Split into **dev** (about 40) and **holdout** (about 20). Holdout is never used for tuning or debugging, only for go / no-go decisions.
- Runner that plays one game per GPU at a time (sharing a GPU changes latency and invalidates the result), with paired seeds, repeats and a paired significance test. Short episodes for screening, full 10-minute episodes to confirm.

Exit test:
- Noise floor known: repeats of the baseline give a standard error of the suite mean of 0.015 or less.
- Ordering check: at least 3 public notebooks with known LB means rank in the same order locally.
- Every baseline failure on dev games is labelled with a cause (input to M3).

Note: absolute local scores do not transfer (one team's pack read about 0.13 above the implied hidden mean). Only paired differences are used.

### M3 — Every game off the floor

Work:
- Label each failing game: never started, wrong perception, wrong plan, right plan but bad execution, died and did not restart, stuck in a loop.
- Fix causes in order of how many games they affect. Likely first: getting past title and menu screens, restart after game over, loop breaking, coordinates and game-area crop.

Exit test:
- At least 85% of dev games score above 0.05, confirmed on holdout.
- No dev game drops by more than the noise floor.

### M4 — Real-time engine: controllers written by the model

Work:
- CPU perception toolkit under 20 ms per frame: game-area crop, motion segmentation, blob tracking, grid detection, finding the player by correlating our inputs with what moves, HUD score reading as a reward signal, game-over detection based on score reset or loss of control (not on a static screen).
- The coach writes controllers against that toolkit. Controllers are trialled against each other on score per minute, with rollback to the best earlier one.
- The fast actor is the fallback only when no controller is running.

Exit test:
- On real-time dev games, a code controller is in charge for at least 70% of game time.
- Median action latency is one decision point (200 ms) or less.
- Real-time subset mean up by at least 0.08 over M3 in paired runs, confirmed on holdout.

### M5 — Games that wait: puzzle, turn-based, strategy

Work:
- Reliable test for "the world waits for me" by active probing (stay idle, see whether anything other than animation changes). Public attempts based on passive detection reached 63%.
- Deliberate mode for those games: explicit state tracking, longer thinking, and search where the rules can be induced (for grid puzzles, the coach writes a small simulator and searches it).

Exit test:
- Mode classifier at least 95% correct on dev and holdout.
- Puzzle and turn-based subset mean up by at least 0.08 in paired runs, with no loss on the real-time subset.

### M6 — A better model through distillation and fine-tuning (gated bet)

Work:
- Before spending: ask on the forum whether training data produced by paid frontier models meets the rules' "reasonableness" standard.
- On several hundred open games outside the holdout, run a strong teacher with unlimited thinking time (game stepped or paused) to produce traces: frames and brief → game analysis → controller code → repairs. Keep only traces that scored well.
- Fine-tune the local model for the coach role, and a small fast model for the actor role. Re-test alternative base models as they are released.

Exit test:
- Fine-tuned model beats the base model by at least 0.03 suite mean on holdout in paired runs, at equal or lower latency, with startup still under 13 min.
- If the test fails after two training rounds, drop the bet and keep the base model.

### M7 — Learning across the 32 games

Work:
- One agent instance plays all games in sequence, so later games can benefit from earlier ones. Keep an in-run skill library: perception snippets, controller templates that worked, timing calibration, lessons such as how games in this run start.
- Ship a generic library built offline from dev games, keyed only by what the screen and brief look like, never by game identity.

Exit test:
- Order-swap experiment: the same games score at least 0.02 higher when played late than when played first.
- Holdout score does not drop when the shipped library is enabled.

### M8 — Robustness and low variance

Work:
- Greedy decoding, fixed seeds, timing guards. Reply deadline well inside the 90 s limit. Any exception falls back to a safe action. Model server restart if it dies. Startup fallback that plays degraded until the model is ready.
- Full 32-game back-to-back rehearsals at full length (about 5.5 h), watching memory and latency drift.

Exit test:
- 5 consecutive full rehearsals with no crash and no timeout.
- Standard deviation of the suite mean across repeats of 0.015 or less.
- Startup under 13.5 min in every rehearsal.

### M9 — Final selection

Work:
- Final A: best mean on holdout and on repeated LB reads.
- Final B: a deliberately different candidate (lower variance, or a different model) as a hedge against the 16 private games behaving differently.

Exit test:
- Both finals chosen on the mean of at least 3 local holdout repeats and at least 2 LB reads each, with the evidence written down. Never chosen on a best single score.

---

## 3. Rules for using the leaderboard

- The LB calibrates the local benchmark. It is not used to search for improvements.
- A change is submitted only after it passes its local gate on holdout.
- No candidate is trusted on one LB read. Two reads minimum.
- Submissions cannot be banked. Once M1 passes, a day with nothing new to test is spent on a repeat of the current best, which tightens our estimate of its mean.
- Always track the implied hidden-game score, not the raw public score.

## 4. Dead ends others have already measured

Do not repeat without a new reason:

- Pixel reflexes that override a healthy model: −0.06.
- Game-over detection from a static screen plus automatic restart: fell to about 0.22 (false positives on slow and puzzle games).
- A smaller, faster model in place of the large one: much worse (0.036 vs 0.091).
- Hand-written solvers for local practice games: local score up 18 points, LB unchanged or down.
- Lumine2 zero-shot and lightly fine-tuned: mostly blank actions.
- Tuning controllers in a synthetic arena: did not transfer to real games.
- Cutting the coach's thinking budget to 1,500 tokens: controller code got truncated.
- Reading the score from a model-chosen crop: worse than the full frame.

## 5. Risks

| Risk | Response |
|---|---|
| Shake-up: private is 16 different games and single-run noise is large | Low-variance agent, breadth-first scoring, finals chosen on means, two different finals |
| Leaders are far ahead and include the author of the serving stack everyone uses | M6 is the bet that can close a 2x gap. If M4 and M6 both miss their exit tests, realistic target becomes a medal, not a prize |
| Local benchmark does not resemble the hidden games | Ordering check in M2, repeated at every LB read. Rebuild the suite if order disagrees |
| GPU cost of one-game-per-GPU evaluation | Short screening episodes, full episodes only for confirmation |
| Rules on teacher-generated training data | Ask the hosts before M6 spending |
| Startup overruns 15 min on Kaggle | Prebuilt caches, degraded-play fallback, margin tested in M8 |

## 6. Open decisions

- Solo or team (up to 5; merger deadline 22 Feb 2027).
- GPU budget for local evaluation and fine-tuning.
- Whether to use paid frontier models as teachers in M6 (pending host answer).
