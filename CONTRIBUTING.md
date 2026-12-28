# Contributing

## Ground rules

1. **Competition rules come first.** Read [docs/RULES_COMPLIANCE.md](docs/RULES_COMPLIANCE.md). Never commit the competition dataset, a Kaggle token, or anything derived from a hidden game.
2. **Submitting is not automated.** There is one submission a day. Nothing in this repo submits, and no script or CI job may be added that does.
3. **A claim needs a measurement.** A change that is meant to raise the score comes with the runs that show it: which games, how many repeats, the numbers. One leaderboard read is not evidence: resubmitting identical code moves the public score by about 0.035. Write down null results too ([docs/HARNESS_FACTS.md](docs/HARNESS_FACTS.md), [docs/PLAN.md](docs/PLAN.md)).
4. **Credit what you reuse.** Code taken from a public notebook keeps its source comment and gets a row in [CREDITS.md](CREDITS.md) in the same change.

## Setup

```bash
python -m venv .venv && . .venv/bin/activate
make install
```

Then download the competition data (you must have joined the competition) and unpack it so that `data/gga_dataset/gga/protocol.py` exists, or set `GGA_ROOT` to wherever you unpacked it.

## Before you open a pull request

```bash
make lint
make test
make notebooks
```

- `make test` skips the tests marked `harness` unless the dataset is present. Run them locally: they check each reader's pinned file hashes against the game files.
- If you touched a reader, also run `make selftest` (about 8 minutes). Every line must say `matches`, or the stored values in `tools/score_games.py` must be updated with a note on why they moved.
- The notebooks under `notebooks/` are build outputs. Edit the sources (`local_readers/`, `tools/`, `agents/`), then `make notebooks`, and commit both.

## Adding a score reader for a new game

1. Find the score in the game's source (`tools/ctx.py` searches minified files).
2. Add a `Reader` to `local_readers/__init__.py`: pin the file by SHA-256, append JavaScript that defines `globalThis.__ggaGroundTruthRead()` returning `{state, value}`.
3. Check the value against the number the game shows on screen, in a traced run (`GGA_TRACE_DIR`), and record how it was checked in the reader's comment.
4. Add the game to the self-test with a scripted opening that starts it.

## Style

Python 3.12, `ruff` with the settings in `pyproject.toml`, 120 columns. Scripts carry a docstring that starts with one line on what the script does and shows how to run it.
