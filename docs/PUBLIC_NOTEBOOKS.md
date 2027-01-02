# Public notebooks: the ten highest-scoring, their levers, and what we merged

**Update 2026-12-30:** a second survey covers all 557 public notebooks and the forum. It is the last section of this page.

Survey date: 2026-12-29. The ten notebooks with the highest "Public Score" on the competition's code tab were pulled and their code compared, cell by cell, with the notebook we build on. **Statements about what a lever is worth are the notebook author's own, read from the notebook's text, unless a line says "measured by us".** Our measurements are in `docs/RESEARCH_LOG.md`.

## Conclusion

1. **All ten are one agent.** Same model (Qwen3.8-Flash-Next W4A16 on SGLang with an MTP drafter), same four scripted sample-game solvers, same coach-and-actor design. Eight are the base or the base with additions; one is an ancestor; one is a byte-for-byte copy of that ancestor; one is a sibling missing several of the base's parts.
2. **The scores in the list (0.409 to 0.429) are best reads, not typical ones.** Repeat submissions of this stack spread by about 0.02 to 0.03 (goodpjw2008: 68 submissions, mean 0.362, sd 0.019; our estimate from repeated local passes: about 0.03). Our own submission of the top notebook, unchanged, scored **0.357**. A notebook showing 0.42 should be expected to score about 0.36 when resubmitted.
3. **No author shows a lever that beats that spread.** Evidence is a single leaderboard read, a comparison on one game, or nothing.
4. **What we merged:** five small changes, each behind its own switch (`tools/levers.py`): four on the first pass, and one repair added after our own trace showed the failure it repairs. What we measured is in the last two sections.

## The ten notebooks

Lines added and removed are code lines against the base (`ozertuu/gga-agent-0-429`, 5,626 lines).

| # | Notebook | Shown score | Against the base | What it adds | Evidence its author gives | What we did |
|---|---|---|---|---|---|---|
| 1 | ozertuu, "GGA Agent 0.429+" | 0.429 | the base | | Title only | Our base. Submitted unchanged: 0.357 (measured by us) |
| 2 | goodpjw2008, "Many Versions, No Clear Gain" | 0.428 | +2,617 / -14 | Six small flagged fixes ("B2"); "looks" (appearance tracking for controllers); "the lab" (a third model stream that tests controllers on a recording) | 68 submissions of 19 versions: mean 0.362, sd 0.019, "no version distinguishable" | Measured by us on the sample games with the lab off (night 1, run B): not better, lower on Asteroid Capitalist. Not merged |
| 3 | shaoyuantang, "gga-baseline-v1" | 0.422 | +210 / -7 | "Cover": a short timed key hold at the end of a program runs on until the next reply. Actor sees one earlier frame and a change map. A one-minute self-test cell | Code comments only: an earlier variant with four extra frames "was -0.108: latency wall" | Cover merged. Motion taken in ozertuu's narrower form (#7) |
| 4 | dennis6886, "Qwen actor and background coach" | 0.420 | +34 / -2 | "Quiet tail": in turn mode, ask the coach 0.45 s sooner when the board shows only weak motion | "A single score cannot establish the effect of timing"; an earlier version with the shorter wait on every turn "reached 0.420" | Merged |
| 5 | flexonafft, "Qwen, You Have 10 Minutes" | 0.416 | sibling: +1,080 / -754 | Looks (after goodpjw2008); stalled-tactic review; alternating-command detector; stall frame; controller resume after a flash; pending-press guard; turn wait cap; start cap; points as dicts | None | Dict points merged. The rest not: see below |
| 6 | kindasomethin, "GGA 0.415" | 0.415 | ancestor: +74 / -256 | Nothing the base lacks; differences are values | Title only | Nothing to take |
| 7 | ozertuu, "0.414+ SGLang Cache Builder" | 0.414 | +171 / -4 | Motion cues for the actor (an earlier frame and a two-interval change map), only on games whose own description says keyboard steering plus shooting or dodging. Also builds the server cache every notebook here attaches | Selective variant "won four of four 600-second pairs on a keyboard shooter"; the variant applied to all games "lost eight of fifteen" | Merged (the selective variant) |
| 8 | wangtonghe, "GGA FlashNext V8" | 0.411 | +1,679 / -6 | Seventeen changes in two appended cells: memory across games, a Python tool for the coach, appearance tracking, a control "contract" that filters inputs, bigger context (96k) and reply budgets, a longer coach prompt, a smaller mirror of the same model, and smaller fixes | None for any of them | Measured by us as a whole (run W, below). Not merged piecemeal: the cells override the same five methods together |
| 9 | shoryakumarmishra, "GGA rebuild 0.399 credited" | 0.410 | identical to #6 | | | Nothing to take |
| 10 | lopure, "Variance 0.332-0.409" | 0.409 | +3,599 / -87 | Action-receipt checks, short-lived input evidence, strategic coaching, a previous screenshot during stalls | None in the notebook; the title is the author's own spread, 0.332 to 0.409 | Not merged: large, no evidence |

Two things the table shows about the scores themselves: #6 and #9 are the same file and show 0.415 and 0.410; #10's title records one notebook reading from 0.332 to 0.409.

## What the levers are, by kind

| Kind | Levers | Where |
|---|---|---|
| Less idle time between replies | Cover; quiet tail; actor slot 0 | #3, #4, lightningv08 (outside the ten) |
| Motion for the actor | One earlier frame and a change map; selective motion cues | #3, #7 |
| Help for coach-written controllers | Looks / OBJECTS tracking; numpy and cv2 in controllers; best-controller recovery; controller trial; dict points; resume after a flash | #2, #5, #8 |
| Noticing being stuck | Stalled-tactic review; alternating-command detector; stall frame; score-stagnation nudge | #2, #5, #10 |
| Coach memory | 96k context; later trimming; memory across games; append-only notes | #8 |
| Coach tools | A Python tool the coach runs on the live frame; the lab | #2, #8 |
| Turn-mode timing | Settle times, wait caps, turn-to-live fallback | #4, #5, #6 |
| Serving | Prebuilt server cache; a smaller model mirror | #7, #8 |
| Measurement | One-minute self-test on the sample games. It takes its score from the harness, and the dataset's harness has no score readers, so we expect its score column to be empty (inferred from the code, not run) | #3 |

The strategy that most plausibly explains a 0.42 next to a notebook is not in its code: one submission a day of a stack whose score moves by 0.03 either way, with the best read shown.

## Why the rest was not merged

- **Looks / OBJECTS tracking** (#2, #5, #8): the only version with numbers is goodpjw2008's (two submissions, 0.385 and 0.379, inside the spread), and our run B, which had it on, was not better than the base.
- **Stuck detectors and nudges** (#2, #5, #10): goodpjw2008's stagnation nudge read 0.364, 0.379, 0.347. Our recordings (night 1, finding F11) show the base is not stuck: it restarts quickly and loses the same way.
- **flexonafft's other changes**: several replace code the base has since changed (the controller trial, the stale-reply guard, the commit skip), so each needs a merge by hand, and none has evidence.
- **wangtonghe's cells**: measured whole rather than split, because they change the same methods together. Its memory across games also makes a game's result depend on which games came before it.
- **Value changes** (settle times, thread counts, serve time): goodpjw2008's table of such changes shows no effect (coach thinking budget 3500 / 2000 / 1200 / 700 tokens: 0.349 / 0.365 / 0.364 / 0.360; turn mode off: 0.341, one run).

## What we merged

Each is a text edit to the base, applied at build time by `tools/build_submission_notebook.py`, with a switch in the agent cell; with the switch off the base's code path runs as it did. `--levers none` builds the base unchanged.

| Lever | From | What it changes | Which games it can affect | Switch |
|---|---|---|---|---|
| `quiet_tail` | dennis6886 (#4) | Turn mode: the coach is asked for its next move after four quiet decision points and 2.55 s, instead of waiting out the 3.0 s limit | Turn-based games with a small idle animation | `QUIET_TAIL` |
| `cover` | shaoyuantang (#3) | Real-time play: a timed hold of one key that ends the actor's program becomes open-ended (at least 0.6 s), so the game is not idle while the model thinks | Real-time keyboard games | `COVER` |
| `motion_cues` | ozertuu (#7), after shaoyuantang | The actor also gets an earlier frame and a change map when the game's description mentions keyboard steering and shooting or dodging, and no mouse aiming, jumping, puzzles, cards, strategy or building | Keyboard shooters and dodgers. Of the four sample games: Off Line only | `MOTION_CUES` |
| `dict_points` | flexonafft (#5) | Controller geometry helpers accept `{'x': .., 'y': ..}` as a point instead of raising | Any game where the coach writes a controller | `DICT_POINTS` |
| `code_unlabelled` | wangtonghe (#8) for the idea; our code | A controller the coach writes without the `CODE:` label is used instead of dropped (see "A defect nine of the ten share" below) | Any game where the coach writes a controller | `CODE_UNLABELLED` |

On the public leaderboard the four sample games are played by scripts, so the levers can only act on the other twelve public games and on the sixteen private ones.

## A defect nine of the ten share

Seen on 2026-12-29 in a trace of the coach's replies in our own run (research log, F21).

- **What happens.** The coach is asked to put its controller after a `CODE:` label. The parser (`_ctl_advice`) looks for that label and returns when it is missing. In 4 of the 10 games of Asteroid Capitalist we traced, the coach wrote its controller as a Python block straight after the `ACT:` line in every reply that had one (17 replies in the first such game). Every controller was dropped, nothing was logged, and the coach was not told; its replies show it believed the controller was running. The slower actor played the whole game.
- **Where.** The lines `m = re.search(r'(?im)^[ \t*#]*CODE[ \t*]*:', out)` and `if not m: return` are in all ten notebooks above.
- **Who already repairs it.** wangtonghe's notebook (#8) does: its `_team_recover_code` adds the label to a reply that has exactly one Python block with `def control`, a single `MODE:` line saying live, and nothing after the block. It was one of the seventeen changes we listed without evidence. The other nine have no repair. Our trace is the first evidence we know of that the failure happens, and of how much it removes when it does.
- **Our change.** Lever `code_unlabelled` (switch `CODE_UNLABELLED`), credited to wangtonghe for the idea and written separately: with no label, the code block that holds `def control` goes down the same compile, trial and start path as a labelled one. Checked on Kaggle in 12 short games: all 30 unlabelled controllers were taken up (27 started, 2 rejected with a reason, 1 renewed the running one) and nothing failed (research log, F23). It is in the notebook's default set since 2026-12-29.
- **What it is worth is not measured.** It restores what the stack intends in the games where the label is missing. We have no evidence yet that those games then score more.

## What we measured

Two runs on Kaggle's RTX Pro 6000 on 2026-12-29, three passes each on the four sample games with the scripts bypassed, compared with the base's four passes from night 1 under the decision rule fixed that night. Full detail: `docs/RESEARCH_LOG.md`, day 2.

| Game | Base (4 passes) | Run C: base + four levers (3) | Run W: wangtonghe's notebook (3) |
|---|---|---|---|
| Off Line | 0.074 (0.060 to 0.113) | 0.059 (0.059 to 0.060) | 0.062 (0.059 to 0.068) |
| Blarglike | 0.001 (0.001 to 0.002) | 0.002 (0.001 to 0.003) | 0.003 (0.001 to 0.003) |
| Cavebots | 0.592 (0.295 to 0.893) | 0.572 (0.442 to 0.775) | 0.454 (0.422 to 0.503) |
| Asteroid Capitalist | 0.208 (0.193 to 0.226) | 0.317 (0.167 to 0.424) | 0.288 (0.200 to 0.373) |
| Mean per pass | 0.219 (sd 0.072) | 0.237 (sd 0.069) | 0.202 (sd 0.012) |

- **Neither differs from the base by the rule**: every game's ranges overlap, and the gaps between means (+0.018 for C, -0.017 for W) are a quarter of the spread between identical passes.
- **Run C ran cleanly**: no agent exceptions, no refused actions, and 1,650 to 2,190 late replies a pass against the base's 2,150 to 2,480.
- **Asteroid Capitalist was higher in four of the six passes of both runs** (0.29 to 0.42) than in any base pass (0.19 to 0.23). The two runs share no lever, and the base was run a day earlier, so this is as likely a day-to-day difference or chance as an effect of either. It needs a base run on the same day before it means anything.
- **`motion_cues` showed nothing on the one sample game it applies to**: Off Line read 46, 47 and 46 points, the value the base and a random-input agent also land on. The run did not record how often the cue was actually shown; the lever now prints that count.

**Decision.** The first four levers stay in the submission notebook, switched on: the owner asked for the merge, they cost nothing we could measure, and each can be switched off. They are not an improvement we can show. wangtonghe's bundle is not taken. The expected public score is unchanged: about 0.33 to 0.39.

## Second survey (2026-12-30): every public notebook and the forum

The first survey read ten notebooks. This one asks a narrower question about everything that is public: **is there a change we should have merged and have not?** As above, numbers are the authors' own unless a line says "ours".

### What was read

- **Notebooks:** all 557 public notebooks of the competition (198 authors; 349 have no votes), downloaded on 2026-12-30. One came back empty. A script compared each one's code with our base: 241 belong to the coach-and-actor family, in 492 distinct code bodies.
- **Write-ups:** the text of every notebook, reduced to what at most two authors carry (forks copy each other's paragraphs): 138 authors with text of their own, about 750,000 characters, plus the 190 paragraphs that three or more authors share. Read for measured comparisons, defects, other approaches, repeat reads of unchanged code, and observations about the evaluation.
- **Forum:** 58 topics listed, 32 read. The rest are questions about rules and accounts.
- **Limits:** a notebook's text was cut at 7,000 characters and an author's at 40,000, so the end of a few long write-ups was not read (kishormorol's per-change results and the end of arizalfirdaus123's noise table among them). Nothing from these notebooks was run.

### Conclusion

1. **Nobody has published a change that is shown to raise this agent family's leaderboard score.** One build is a lead and no more (next point). Everything else is a single read, a local result that did not carry over, or a measured null.
2. **One lead: jiaweiliu159.** Five reads of one build average 0.387, against 0.366 for the nearest build that was read 25 times by someone else. Three changes separate the two; all three are now in our notebook, switched off.
3. **Two defects of the base that we had missed**, both now built: number-key presses are dropped (fixed, on), and drags never use the harness's drag tool (alternative built, off).
4. **Our local measurements played one level per game.** The base fixes the level seed; the evaluation does not. `SCORE_SEEDS` now lets the passes of a comparison play different levels.
5. **Every independent repeat puts the family at about 0.36**, whatever a notebook's title says. Our 0.357 and 0.362 are that average.
6. **At least half of that 0.36 is the four scripted sample games**, which the private leaderboard does not have.

### Repeat reads of unchanged code

| Who | Code | Reads | Mean |
|---|---|---|---|
| goodpjw2008 | 19 versions on 5 code bases | 68 | 0.362, sd 0.019; no version differs from the rest (permutation p = 0.64) |
| goodpjw2008 | their "B2": the base (version 21) plus six flagged changes | 25 | 0.366 (0.337 to 0.414) |
| alexchilton | private copies of pages listed at 0.36 to 0.43 | several | read 0.335 to 0.410; ten reads of one code line average 0.356; the 0.429 page read 0.358 |
| evgendvorkin | the 0.429 notebook | 0.385, 0.354, 0.384, 0.357 | 0.370 |
| kishormorol | the 0.429 notebook | 0.362, 0.389, 0.354 | 0.368 |
| ghazarosbarseghyan91 | the 0.429 notebook | 4 | 0.359 |
| mansiaggarwal88 | the 0.429 notebook | 0.353, 0.350 | 0.352 |
| dariushafshar | the 0.388 notebook | 0.371, 0.344, 0.362, 0.367 | 0.361 |
| several | dosjannazirbayev's 0.401 code | 0.384, 0.370, 0.372, 0.369, 0.385 | 0.376 |
| ours | the 0.429 notebook; then with five levers | 0.357; 0.362 | |
| **jiaweiliu159** | **their build (below)** | **0.385, 0.394, 0.393, 0.366, 0.395** | **0.387, sd 0.011** |

- haileycheng's estimate from these spreads: showing a true gain of 0.02 takes about 15 submissions per version, a gain of 0.01 about 57.

### The one lead: jiaweiliu159's build

[GGA 0.429+ | Generic Fixes](https://www.kaggle.com/code/jiaweiliu159/gga-0429-p0-s3f) is our base plus 142 lines.

- **What it shares with goodpjw2008's B2 (mean 0.366 over 25 reads):** an earlier frame for the actor while stalled, failure notes after a game over, the number-key fix, a second pass for field names in bold, controller resume after a flash, and a longer life for a quiet controller.
- **What it adds:** (1) the coach's reasoning allowance by kind of call, 600 tokens for the first reply, 1,300 for routine ones, 2,000 otherwise; (2) a paragraph telling the coach to write a controller in its first reply of a fast game; (3) asking the coach again within 3 s when a controller is dropped or rejected.
- **How strong the evidence is:** five reads against 25 gives a nominal difference of about three standard errors. But the two sets come from different accounts and different days, there is no control arm, and this is the best-looking of some two hundred authors' reports. goodpjw2008 notes that all of their own reads above 0.40 fell on one day. Others who changed coach reasoning budgets alone found nothing (goodpjw2008: 3,500 / 1,200 / 700 flat).
- **Our port:** levers `think_tiers`, `controller_first` and `ctl_repair` (`tools/levers.py`), credited to jiaweiliu159, written against our build, unit-tested, **switched off**. We do not have their failure notes or their stalled-frame variant, so switching the three on does not reproduce their build exactly.

### What others measured and found flat or worse

These are the reason we did not build the matching change, or why ours stays off.

- **Another model.** Qwen4-35B in place of Qwen3.8: 0.352 against 0.369, 0.358 against 0.384, and 0.328 on a 0.388 base (alexchilton and another team).
- **Fine-tuning.** A 4B LoRA actor: 0.199 lower on 10 held-out games, two seeds each. A full fine-tune of the 35B model: 0.143 lower on held-out games (alexchilton).
- **A tracker's box given to the coach.** Five reads, mean 0.362 against 0.376 (alexchilton).
- **Prompt additions**, one read each, all at or below their base: a retry without thinking, loop reflection, a dead-click signature, carried reasoning, a window list, motion arrows, a 12 s controller lease (alexchilton).
- **A warning when the coach repeats itself** changed the next reply (28 of 40, 17 of 19, 11 of 11) "and the score did not follow" (alexchilton). This is what our `echo_break` does; it stays off.
- **A controller ledger with rollback** did not pass kishormorol's paired test on 34 practice games, and read 0.369 against 0.356 once for skarin. This is our `keep_best`; our own run K1 found no evidence either.
- **A cap on the start step:** 0.354 over three reads against 0.354 over nine (goodpjw2008).
- **An earlier frame for the actor in every game** lost eight of fifteen comparisons (ozertuu) and lowered a practice mean from 0.723 to 0.600 (kalidenaiarys). Limited to keyboard shooting and dodging games it won four of four on one game. Our `motion_cues` is that limited form.
- **Coach reasoning off: 0.374; controllers off: 0.367**, each one read against a base of 0.352 (mansiaggarwal88). No part of the coach machinery has been shown to add score.
- **Search without a model** (random prefixes, novelty search, Go-explore): at or near random play (alexchilton).
- **Local gains that did not carry over:** a four-game local mean rising from 0.199 to 0.296 while the leaderboard went from 0.122 to 0.103 (caii87); a six-game local set rising from 55% to 77% while the leaderboard read 0.358 to 0.370 (evgendvorkin's archive); the same for puneetgani and arsen123.

### Defects others reported, and where our build stands

| Defect | Reported by | Our build |
|---|---|---|
| `tap 1`, `hold 2 300` are read as a count without a key and dropped | goodpjw2008, kalidenaiarys, dennis6886, pablodiegoo | Confirmed (ours): 61 number-key presses lost in our traced tower-defence plays. Fixed by `digit_keys`, on |
| Drags never use the harness's drag tool; each is six jumps of 30 ms | dosjannazirbayev | Confirmed in the code. No sign in our traces that it costs points. `fine_drag`, off |
| A coach's point written as a dict makes a controller fail its check, twice a minute apart | orel1986, lightningv08 | Already covered by `dict_points` (first survey) |
| Field names in bold or another case are lost | goodpjw2008, kalidenaiarys | The base's pattern already accepts both; 0 cases in our 2,610 traced replies. Not built |
| "ACT:" is found inside a longer word (`IMPACT:`) | dennis6886 | The coach's reply is split into fields first, so only the actor's one line is exposed; 1 case in 2,610 replies. Not built |
| `x3` counts, `300ms` suffixes, spaces around `+` | dennis6886 | 0, 0 and 1 cases in 5,860 traced command parts. Not built |
| More than 8 keys in a step makes the harness refuse the reply | zhitaozou, via piloli (3 of 121 runs) | 0 refused actions in our 46 traced plays. Not built |
| The frozen-screen threshold (0.004 on a 96 by 54 thumbnail) calls a small moving sprite a frozen screen | kalidenaiarys, wangtonghe | Applies to our base as written. Not looked for in our traces. Open |
| The start step keeps probing when the play screen looks like the opening | goodpjw2008, dosjannazirbayev | Applies. Their fix read the same on the leaderboard (0.354 against 0.354). Not built |
| A coach reply up to 75 s old is still acted on | jisngprk, areebbb, ahmedcherif19111998 | Applies. Single reads of 0.383 against 0.358; dariushafshar's two runs with the guard were below all four without. Not built |
| The actor's history records commands that never ran (refused or skipped) | kuantumknight | Not checked in play. Open |
| Controllers cannot find the player: `s.me` named it in none of about 22 requests | goodpjw2008 | Applies to the base's helpers. Their tracker finds it 147 of 158 times; that build read 0.385 and 0.379. Open, and the largest piece of work here |
| A held attack key scores only once where a game counts key presses | lightningv08 (14, 14, 28 against 162, 42, 56 points on one game) | Not checked. Open |
| One coach request at a time delays the next game's first plan | wangtonghe | Not seen (ours): a game's first coach request went out at 6.5 s median, 10.2 s at most, in 46 plays |

### What the public material says about the evaluation

- **Timing.** A reply acts at the next decision point only if it arrives within about 130 to 150 ms; otherwise one point (200 ms) later. Scripted players lose most of their score to a delay they do not know about and little to one they do: on Off Line at 0.4 s, 245 points when the script plans for the frame its move lands on, 41 when it does not (lucifer19; spicyohi13 finds the same over 66 games). The harness reports that frame in every observation.
- **Machine.** The same model-free agent read 0.198 when submitted from a CPU notebook and 0.254 from the RTX Pro 6000 notebook (dariushafshar). We submit from the GPU notebook.
- **Seeds.** The evaluation derives each game's level from a secret value; the base fixes it to 0 for local runs. A deterministic bot scored 83, 90 and 125 on three seeds of one game (forum).
- **What the public score is made of.** The four scripted solvers alone read 0.196 to 0.254. The agent with the solvers switched off read 0.169 (mansiaggarwal88), 0.165 and 0.199 (alexchilton) and 0.125 to 0.156 (pablodiegoo). A 0.326 entry submitted on the hidden games alone read 0.068 (dariushafshar's probe, quoted by chenshiyo). So the twelve hidden public games contribute roughly 0.1 to 0.2 each on average, and the private leaderboard, which has no sample games, should be expected to read far below the public one for every notebook of this family.
- **The top of the leaderboard** (0.588, 0.575, 0.521 on 2026-12-30) is far outside anything public. No notebook or post explains it.

### Licences (Kaggle staff, forum)

- A winner's own new or modified code must be released under MIT. Unmodified runtimes such as SGLang count as generally available software.
- Apache-2.0 code from public notebooks cannot simply be relabelled MIT; keeping it as clearly separated Apache-2.0 components with their notices is "generally acceptable".
- A straight or minimal copy of a public notebook is not prize-eligible. A public notebook without a licence statement grants nothing.
- Still open with the hosts: whether sample-game solvers affect eligibility, and whether the Qwen weights fall under the pretrained-model allowance.
- This repository is Apache-2.0 today. That is a decision for the owner before any prize matters.
