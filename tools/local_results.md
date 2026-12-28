Local runs on a laptop (Apple M3 Pro, CPU only, headless Chromium), public harness v0.1.3-266, 2026-12-28. Scores come from our readers. One run per row unless stated: treat single runs as indications.

| Agent | Off Line | Blarglike | Cavebots | Asteroid Capitalist | Mean |
|---|---|---|---|---|---|
| No input at all | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| The public scripted solvers (huikang), 10 min each | 1.00 (raw 2,167; reference 781) | 1.00 (raw 8,932; reference 902) | 0.71 (428 s of 600), 4 runs of 4 | 1.00 in a clean run (7,580 dollars; reference 5,760); 0.73 in a run with many late replies | 0.93 with the clean Asteroid Capitalist run |

- **The Cavebots solver loses at 7 minutes 8 seconds in every 10-minute run here** (4 of 4). The recording shows the game's own Defeat screen with "Game duration 00:07:08". Its notebook says "at or near 1.0". One slower 8-minute run survived past that point, so the outcome depends on timing and may differ on Kaggle.
- **The Asteroid Capitalist solver is sensitive to late replies**: 1.00 with 1 late reply, 0.73 with 156 (other work was running on the laptop). One run each way, so this is the likely cause, not a proven one.
- These four games are 4 of the 16 on the public leaderboard, so each tenth of a point on one of them is worth about 0.006 there. They are not on the private leaderboard.
