"""The notebook builders: the output is a valid notebook whose code cells parse and carry our current files."""
import ast
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _code_cells(notebook: dict):
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            yield "".join(cell["source"])


def _check_cells_parse(notebook: dict) -> int:
    count = 0
    for source in _code_cells(notebook):
        body = source.split("\n", 1)[1] if source.startswith("%%writefile ") else source
        if source.startswith("%%writefile ") and not source.split("\n", 1)[0].endswith(".py"):
            continue
        ast.parse(body)
        count += 1
    return count


def test_scoring_notebook_builds(tmp_path, monkeypatch):
    builder = _load("build_scoring_notebook")
    monkeypatch.setattr(builder, "OUT", tmp_path)
    monkeypatch.setattr("sys.argv", ["build_scoring_notebook.py"])
    builder.main()
    notebook = json.loads((tmp_path / "gga-local-scoring.ipynb").read_text())
    assert notebook["nbformat"] == 4
    assert _check_cells_parse(notebook) >= 8
    sources = list(_code_cells(notebook))
    for path, _ in builder.EMBED:                      # the notebook carries the files as they are now
        text = (REPO / path).read_text().rstrip("\n")
        assert any(text in s for s in sources), path
    assert not any("GGAInferenceServer" in s for s in sources), "the scoring notebook must not be submittable"
    meta = json.loads((tmp_path / "kernel-metadata.json").read_text())
    assert meta["is_private"] is True and meta["enable_internet"] is False and meta["enable_gpu"] is False


def test_committed_scoring_notebook_is_current():
    committed = REPO / "notebooks" / "gga_local_scoring" / "gga-local-scoring.ipynb"
    if not committed.exists():
        pytest.skip("not built")
    builder = _load("build_scoring_notebook")
    sources = list(_code_cells(json.loads(committed.read_text())))
    for path, _ in builder.EMBED:
        text = (REPO / path).read_text().rstrip("\n")
        assert any(text in s for s in sources), f"{path} changed: run `make notebooks`"


def test_committed_submission_notebook_is_well_formed():
    committed = REPO / "notebooks" / "gga_submission" / "gga-submission.ipynb"
    if not committed.exists():
        pytest.skip("not built")
    notebook = json.loads(committed.read_text())
    assert _check_cells_parse(notebook) >= 10
    text = "\n".join("".join(c["source"]) for c in notebook["cells"])
    assert "GGAInferenceServer().run()" in text
    assert "## Credits" in text and "## Competition rules" in text
    meta = json.loads((committed.parent / "kernel-metadata.json").read_text())
    assert meta["is_private"] is True and meta["enable_internet"] is False
