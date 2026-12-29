# Public notebooks: the ten highest-scoring, their levers, and what we merged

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
