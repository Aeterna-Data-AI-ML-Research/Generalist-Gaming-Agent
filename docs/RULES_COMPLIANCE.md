# Competition rules: what they require and how this repo meets them

Checked against the [competition rules page](https://www.kaggle.com/competitions/generalist-gaming-agent/rules) on 2026-12-28. Section numbers are the rules' own. This is our reading, not legal advice; the rules page is the authority and can change.

## Summary

| Rule | What it requires | Status here |
|---|---|---|
| B.2 Submission limits | 1 submission per day, 2 final selections | Nothing in this repo submits. Submitting is a manual step. |
| B.4.b Data security | Do not redistribute the competition data to non-participants | The dataset is never committed (`data/` is git-ignored). See "Competition data" below. |
| B.5, C.6.b Licence | Submission and its source code licensed under MIT (winners), an OSI licence that does not limit commercial use | **Open item.** See "Licence" below. |
| B.6 External data and models | Allowed if public and free to all participants, or reasonable in cost | The model, drafter and server wheelhouse are public Kaggle models and datasets. See "External models and tools". |
| C.4.b No hand labelling of test data | No human labels or predictions for the test set | See "Game-specific code" below. |
| C.5.a One account | One Kaggle account per person | One account is used. |
| C.5.d, C.6.a No private sharing | Code may be shared only inside the team, or publicly with all participants on the forums | **Action needed.** See "This public repository" below. |
| C.14.a Original work, no infringement | Right to submit and to grant the licences | Every reused notebook is credited in [CREDITS.md](../CREDITS.md) with its licence. |
| Overview page: runtime limits | No internet, 15 min startup, 90 s per decision, 9 h notebook | The submission notebook has internet off and inherits the base notebook's startup guard. Not yet measured on Kaggle hardware. |

## This public repository

Rule C.5.d: "No private sharing outside of Teams. [...] It's okay to share code if made available to all Participants on the forums." Rule C.6.a repeats it for competition code.

This repository is public, so it is not private sharing. To meet the "made available to all Participants on the forums" condition, **post a link to the repository in the competition's Discussion forum** (or publish the notebooks as public Kaggle notebooks). Until that is done, treat the repository as not yet compliant with C.5.d. Anyone with push access who is not on the Kaggle team must also be covered by that public post, because sharing work in progress with them privately is what the rule forbids.

## Competition data

Rule B.4.b: "You agree not to transmit, duplicate, publish, redistribute or otherwise provide or make available the Competition Data to any party not participating in the Competition." The same section licenses the data under MIT, which would allow redistribution. We take the stricter reading:

- The dataset (harness, game bundles, offline kit) is downloaded by each user from Kaggle and lives in `data/`, which is git-ignored.
- Our score readers contain no game code. Each names a game file by path and SHA-256, and carries JavaScript we wrote that reads the running game's own variables. One reader carries a 19-character anchor string from a game file, needed to locate the patch point.
- Tests that need the dataset are skipped in CI.

## Licence

- **Kaggle public notebooks** are released by their authors under Apache 2.0. The submission notebook is built on such notebooks, so it carries their Apache 2.0 terms and credits.
- **This repository** is Apache 2.0.
- **The rules** ask every participant to license the submission and its source under the licence on the competition page (MIT), and require winners to grant MIT (B.5.a, C.6.b).

Our own code can be offered under MIT as well as Apache 2.0; that is our choice to make. Code taken from other participants' Apache 2.0 notebooks is not ours to relicense. Every team that builds on public notebooks is in this position, and the hosts have not said how they treat it. **Before a final submission is selected, ask the hosts in the forum**, and be ready to dual-license our own files under MIT.

## External models and tools

| Item | Source | Licence, as stated by its publisher | Cost |
|---|---|---|---|
| Qwen3.8-Flash-Next, W4A16 AutoRound quantization | Kaggle model `dfranzen/intel-qwen3.8-flash-next-w4a16-autoround` | Check the model card before final selection | Free |
| MTP drafter | Kaggle model `dfranzen/albucino-qwen3-8-flash-next-drafter` | Check the model card before final selection | Free |
| SGLang (Pennyroyal fork) wheelhouse | Kaggle dataset `dfranzen/pennyroyal-v253` | Check the dataset card before final selection | Free |
| Server build cache | Kaggle notebook output `ozertuu/gga-0-414-sglang-cache-builder` | Apache 2.0 (public notebook) | Free |

All four are public on Kaggle and free to every participant, which meets B.6.a. We have not yet read the three licence cards; that is a required check before selecting a final submission, because B.5.a exempts incompatible model licences from the MIT grant but C.14.a still requires the right to use them.

## Game-specific code

The submission notebook routes the four public sample games to scripted solvers (Tong Hui Kang's, credited). This is widespread in public notebooks and the hosts have not objected, but note what it is: code written for known games. It affects only the public leaderboard, since the sample games are not in the private set that decides the ranking.

Our score readers are used for local evaluation only. They are not part of the agent and cannot run in the evaluation: the games there are served from the hosts' container, which the agent cannot touch. The agent sees pixels and sends inputs, nothing else.

Rule C.4.b forbids "hand labeling or human prediction of the validation dataset or test data records". The hidden games are the test set. Nothing here encodes knowledge of a hidden game, and nothing should: do not add a solver or a prompt hint for a game identified from leaderboard probing.

## Before each submission

1. Internet is off in the notebook settings.
2. The notebook's inputs are only the competition data and the public models and datasets listed above.
3. The notebook version ran to the end on Kaggle and wrote `submission.parquet`.
4. Credits in the notebook and in `CREDITS.md` match the code actually in the notebook.
5. The submission was approved by the account owner. There is one per day.
