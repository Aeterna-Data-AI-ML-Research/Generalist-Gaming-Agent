# Public notebooks: what is in them, and what is worth taking

Survey date: 2026-12-28. Six of the top-scoring public notebooks were pulled and read. **Every number below is the notebook author's own claim, read from the notebook's text; we have not rerun any of it**, except where a line says "checked by us".

## Conclusion

1. **No public notebook shows a change that beats the base stack by more than submission noise.** The one careful study (goodpjw2008) submitted 19 versions 68 times: mean 0.362, standard deviation 0.019, permutation test p = 0.64 for "any version differs". (Checked by us: these figures are in that notebook's opening cell.)
2. The base's title score, 0.429, is a single best read. A copy should be expected to score about 0.36 to 0.37.
3. So the submission notebook takes the base **unchanged** and adds no further levers. What is missing in the public work is not another prompt tweak but a way to measure one without spending a daily submission. That is what our scoring section provides.

## The base: `ozertuu/gga-agent-0-429`

Qwen3.8-Flash-Next (W4A16) on SGLang with an MTP drafter. Each game goes to one agent:

- the four sample games go to scripted pixel solvers (huikang);
- every other game goes to a start step that clicks through title screens in code, then to the model agent: a thinking "coach" in the background (every 15 s, or 6 s while a controller plays), a fast "actor" (one 1024 px image, greedy, 56 tokens), and Python controllers the coach writes that play from pixels at 5 Hz.

Settings worth knowing (read from the code): context 64k; actor slot 0.25 s; coach budget 2000 thinking tokens plus 1000 reply tokens; coach replies older than 75 s are dropped; programs commit for up to 1.5 s; turn mode settles for 0.8 to 3.0 s; the server is relaunched at most twice; serving starts at 13.5 min whether or not the model is ready.

There is no game-over handler. A large screen change triggers a re-plan, and scripted "unstick" probes run when the screen is frozen.

Two things to know before relying on it:

- **Python 3.12.** The server needs a CPython 3.12 and the notebook raises at startup if none is found. The base pins a Docker image in its metadata; our build copies that pin. If Kaggle retires the image, attach a python-build-standalone 3.12 build as the base's error message describes.
- **The server cache** (`ozertuu/gga-0-414-sglang-cache-builder` output) is found by file name. Without it the base installs from the wheelhouse and compiles at launch: it still runs, but starts slower, and past 13.5 min it serves without the model and plays probes.

## The others, relative to the base

| Notebook | Relation | What it has that the base lacks | Evidence it gives |
|---|---|---|---|
| kindasomethin, "GGA 0.415" | Ancestor | Nothing; the base is a superset. Differences are values (settle times, warm-up size, thread count). | Title only |
| goodpjw2008, "Many Versions, No Clear Gain" | Descendant | Six small flagged changes ("B2"); "looks" (appearance-based object tracking for controllers, about 330 lines); "the lab" (a third model stream that tests a controller on a recording, about 2,100 lines) | B2: 25 submissions, mean 0.366, range 0.337 to 0.414; the author's own verdict is "maybe a little". Looks: 2 submissions, 0.385 and 0.379. Lab: 7 submissions, mean 0.371 |
| lightningv08, "0.401, Fixes Its Code Mid-Game" | Descendant | Actor slot 0; an input ledger and controller check; a discovery step; a one-call controller revision; flight memory; a "pulse" that releases held attacks | Practice runs on single games only; no leaderboard table |
| lopure, "Variance 0.332-0.409" | Large descendant (5,474-line agent cell) | Receipt fixes, repeated-input and plateau hints, a controller nudge | No numbers in the notebook; the range is in the title |
| ozertuu, "0.414+ SGLang Cache Builder" | Sibling; builds the server cache | Motion cues for the actor on keyboard shooter games (an earlier frame plus a change map) | Won 4 of 4 paired 10-minute runs on one game; the broad variant lost 8 of 15 |

## Negative results reported by others

From goodpjw2008's table, each against a pooled mean of 0.362:

| Change | Leaderboard reads |
|---|---|
| Coach thinking budget 3500 / 2000 / 1200 / 700 tokens | 0.349 / 0.365 / 0.364 / 0.360 |
| Coach memory 60k tokens, 4 pairs kept | 0.363 |
| Score-stagnation nudge | 0.364, 0.379, 0.347 |
| Another author's controller coder | 0.379, 0.346 |
| Stall recovery using the coach's action | 0.351 |
| Turn mode off | 0.341 (one run) |
| lightningv08's newest code | mean 0.354 over 9 |
| dosjannazirbayev's code | mean 0.359 over 3 |

From the base's own text (inherited from an earlier author): a restart handler that learns game-over screens made no difference locally; a smaller, faster model scored far lower; reading the score from a crop was worse than from the full frame; on a real-time game, a perfect scripted player loses most of its score when its actions are delayed by 0.4 s.

## If we port anything later

In this order, each behind its own switch, each measured with the `model` rows of the scoring section over several repeats before it costs a submission:

1. goodpjw2008's two plain fixes: the case- and bold-tolerant field parse, and the longer quiet time before a silent controller is stopped.
2. "Looks", because controllers that cannot find the player is a failure the author observed directly (the player was not identified once in about 22 requests).
3. The selective motion cue, on real-time keyboard games only.

None of these has evidence of a leaderboard gain. They are candidates to measure, not improvements to assume.
