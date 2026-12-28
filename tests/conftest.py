"""Test setup.

The competition's harness (the `gga` package) is not in this repo: the rules
forbid redistributing competition data. With GGA_ROOT set to an unpacked copy
of the dataset the tests import the real harness; without it they import a
small stand-in for the three names our readers use, so the reader definitions
and the notebook builders are still checked in CI.
"""
from __future__ import annotations

import os
import sys
import types
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

_root = os.environ.get("GGA_ROOT") or str(REPO / "data" / "gga_dataset")
HAVE_HARNESS = (Path(_root) / "gga" / "protocol.py").is_file()

if HAVE_HARNESS:
    sys.path.insert(0, _root)
else:
    @dataclass(frozen=True)
    class Hook:
        path: str
        sha256: str
        replace: tuple = ()
        append: str = ""
        transform: object = None

    @dataclass(frozen=True)
    class Reader:
        game: str
        hooks: tuple
        pins: tuple = ()
        supplements: tuple = ()
        aggregation: str = "max"
        note: str = ""

    state = types.ModuleType("gga.state")
    state.Hook, state.Reader = Hook, Reader
    state.reader_js = lambda body: f"globalThis.__ggaGroundTruthRead=()=>{{{body}}};"
    package = types.ModuleType("gga")
    package.state = state
    sys.modules.update({"gga": package, "gga.state": state})


def pytest_collection_modifyitems(config, items):
    if HAVE_HARNESS:
        return
    skip = pytest.mark.skip(reason="needs the competition dataset: set GGA_ROOT")
    for item in items:
        if "harness" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def harness_root() -> Path:
    return Path(_root)
