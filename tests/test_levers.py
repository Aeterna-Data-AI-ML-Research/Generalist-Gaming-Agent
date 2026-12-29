"""The levers are text edits to another author's notebook: check they apply cleanly or not at all."""
import ast
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import levers  # noqa: E402

BASE = REPO / "data" / "public_notebooks" / "ozertuu_gga-agent-0-429" / "gga-agent-0-429.ipynb"
needs_base = pytest.mark.skipif(not BASE.exists(), reason="the base notebook is not in data/ (not redistributed)")


def cell(src):
    return {"cell_type": "code", "source": src.splitlines(keepends=True)}


def base_cells():
    return json.loads(BASE.read_text())["cells"]


def test_default_levers_exist_and_are_described():
    assert levers.DEFAULT, "the submission notebook is built with at least one lever"
    for name in levers.DEFAULT:
        lever = levers.LEVERS[name]
        assert lever.who and lever.source.startswith("https://www.kaggle.com/code/") and lever.summary
        assert lever.edits and all(old and old != new for old, new in lever.edits)
        # the switch is introduced by the lever itself, so switching it off needs nothing else
        assert any(f"\n{lever.switch} = True" in new for _, new in lever.edits)


def test_apply_replaces_exactly_one_occurrence():
    lever = levers.Lever("demo", "DEMO", "someone", "https://www.kaggle.com/code/x/y", "demo", [("a = 1\n", "a = 2\n")])
    levers.LEVERS["demo"] = lever
    try:
        cells = [cell("a = 1\nb = 3\n"), {"cell_type": "markdown", "source": ["a = 1\n"]}]
        assert levers.apply(cells, ["demo"]) == [lever]
        assert "".join(cells[0]["source"]) == "a = 2\nb = 3\n"
        assert cells[1]["source"] == ["a = 1\n"], "markdown is never patched"
        with pytest.raises(ValueError, match="found 0"):
            levers.apply(cells, ["demo"])                       # already applied: the text is gone
        with pytest.raises(ValueError, match="found 2"):
            levers.apply([cell("a = 1\n"), cell("a = 1\n")], ["demo"])
    finally:
        del levers.LEVERS["demo"]


def test_unknown_lever_is_refused():
    with pytest.raises(ValueError, match="unknown lever"):
        levers.apply([cell("x = 1\n")], ["no_such_lever"])


@needs_base
@pytest.mark.parametrize("names", [[n] for n in levers.LEVERS] + [list(levers.LEVERS)])
def test_levers_apply_to_the_base_alone_and_together(names):
    cells = base_cells()
    before = ["".join(c["source"]) for c in cells]
    applied = levers.apply(cells, names)
    after = ["".join(c["source"]) for c in cells]
    assert [lv.name for lv in applied] == names
    changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
    assert changed, "a lever that changes nothing is a mistake"
    for i in changed:
        assert cells[i]["cell_type"] == "code"
        ast.parse(after[i])
        assert len(after[i]) > len(before[i]), "levers add code; the base's own lines stay reachable"
    code = "\n".join(after)
    for lever in applied:
        assert code.count(f"\n{lever.switch} = True") == 1
        assert len([ln for ln in code.splitlines() if lever.switch in ln]) >= 2, "the switch must be used"


@needs_base
def test_serve_cell_is_never_touched():
    cells = base_cells()
    serve = "".join(cells[-1]["source"])
    levers.apply(cells, list(levers.LEVERS))
    assert "".join(cells[-1]["source"]) == serve


def _unlabelled_pick(switch_on: bool):
    """The lever's own replacement text, wrapped as a function (none of the base's code runs here)."""
    import re
    import textwrap
    import types
    _, new = levers.LEVERS["code_unlabelled"].edits[1]
    src = "def pick(self, out):\n" + textwrap.indent(textwrap.dedent(new), "    ") + "    return rest\n"
    env = {"re": re, "CODE_UNLABELLED": switch_on}
    exec(src, env)
    agent = types.SimpleNamespace(ctl_events=[], last_elapsed=12.0)
    return agent, lambda out: env["pick"](agent, out)


def test_code_unlabelled_takes_a_controller_written_without_the_label():
    code = "```python\ndef control(s):\n    return 'hold d'\n```"
    agent, pick = _unlabelled_pick(True)
    assert pick("SCREEN: x\nACT: hold d\nCODE: keep") == " keep", "a labelled reply is read as before"
    assert not agent.ctl_events
    rest = pick("SCREEN: x\nMODE: live\nACT: hold d\n" + code)
    assert rest.startswith("```python\ndef control(s):") and agent.ctl_events == ["unlabelled code at 12.0s"]
    assert pick("ACT: hold d\ndef control(s):\n    return ''").startswith("def control(s):")
    assert pick("SCREEN: x\nACT: hold d") is None, "no label and no controller: nothing to do"
    agent, pick = _unlabelled_pick(False)
    assert pick("ACT: hold d\n" + code) is None and not agent.ctl_events, "switched off, the base's behaviour"



def test_practice_pack_is_for_research_copies_only(tmp_path):
    """--practice-pack attaches the dataset and installs it before any cell of the base; never in the submission."""
    import subprocess
    if not BASE.exists():
        pytest.skip("the base notebook is not pulled (data/ is not in the repository)")
    build = [sys.executable, str(REPO / "tools" / "build_submission_notebook.py"), "someone"]
    refused = subprocess.run(build + ["--practice-pack", "a/pack"], capture_output=True, text=True)
    assert refused.returncode != 0 and "research copies" in refused.stderr
    out = tmp_path / "copy"
    subprocess.run(build + ["--name", "gga-research-x", "--out", str(out), "--practice-pack", "a/pack",
                            "--set", 'SCORE_GAMES=["g2048"]'], check=True, capture_output=True)
    meta = json.loads((out / "kernel-metadata.json").read_text())
    assert meta["dataset_sources"][-1] == "a/pack" and meta["id"] == "someone/gga-research-x"
    code = ["".join(c["source"]) for c in json.loads((out / "gga-research-x.ipynb").read_text())["cells"]
            if c["cell_type"] == "code"]
    install = next(i for i, src in enumerate(code) if "_practice_install(" in src)
    first_harness_use = next(i for i, src in enumerate(code) if "from gga." in src or "rglob('gga/protocol.py')" in src)
    assert install < first_harness_use, "the practice games are installed before the harness is first imported"
    assert "KAGGLE_IS_COMPETITION_RERUN" in code[install] and "SystemExit" in code[install]
    committed = (REPO / "notebooks" / "gga_submission" / "gga-submission.ipynb").read_text()
    assert "gga_practice" not in committed, "the submission notebook never touches the practice pack"
