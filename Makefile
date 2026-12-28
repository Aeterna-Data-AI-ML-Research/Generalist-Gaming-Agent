# Common tasks. PY is the interpreter with the dependencies installed.
PY ?= python
KAGGLE_USER ?= KAGGLE_USERNAME

.PHONY: help install test lint notebooks selftest score

help:
	@echo "install    install dependencies and the Chromium build Playwright drives"
	@echo "test       unit tests (tests that need the competition data are skipped without it)"
	@echo "lint       ruff"
	@echo "notebooks  rebuild the Kaggle notebooks from the files in this repo"
	@echo "selftest   check the score readers against stored values (needs the data, about 8 minutes)"
	@echo "score      AGENT=path/agent.py: score an agent on the four sample games, 10 minutes each"

install:
	$(PY) -m pip install -e ".[dev]"
	$(PY) -m playwright install chromium

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .

notebooks:
	$(PY) tools/build_scoring_notebook.py $(KAGGLE_USER)
	$(PY) tools/build_submission_notebook.py $(KAGGLE_USER)

selftest:
	$(PY) tools/score_games.py --selftest

score:
	$(PY) tools/score_games.py --agent $(AGENT) --minutes 10
