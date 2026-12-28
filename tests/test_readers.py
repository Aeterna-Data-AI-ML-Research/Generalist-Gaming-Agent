"""The score readers: well formed everywhere, and matching the game files where the dataset is present."""
import hashlib
import re

import pytest

import local_readers

SAMPLE_GAMES = {"off_line", "asteroid_capitalist", "blarglike", "cavebots"}


def test_one_reader_per_sample_game():
    assert set(local_readers.READERS) == SAMPLE_GAMES
    for game, reader in local_readers.READERS.items():
        assert reader.game == game
        assert reader.aggregation == "max"
        assert reader.note


def test_hooks_are_pinned_and_expose_the_reader_function():
    for reader in local_readers.READERS.values():
        assert reader.hooks
        for hook in reader.hooks:
            assert re.fullmatch(r"[0-9a-f]{64}", hook.sha256), hook.path
            assert "__ggaGroundTruthRead" in hook.append
            for anchor, replacement in hook.replace:
                assert anchor and anchor in replacement      # a replacement only adds to its anchor
        for _path, digest in reader.pins:
            assert re.fullmatch(r"[0-9a-f]{64}", digest)


def test_appended_javascript_is_balanced():
    for reader in local_readers.READERS.values():
        for hook in reader.hooks:
            js = hook.append
            for left, right in ("()", "{}", "[]"):
                assert js.count(left) == js.count(right), f"{reader.game}: unbalanced {left}{right}"


@pytest.mark.harness
def test_hooks_match_the_game_files(harness_root):
    """Every pinned file has the pinned hash and every anchor occurs exactly once."""
    assets = harness_root / "assets"
    for reader in local_readers.READERS.values():
        for hook in reader.hooks:
            data = (assets / hook.path).read_bytes()
            assert hashlib.sha256(data).hexdigest() == hook.sha256, hook.path
            patched = hook.apply(data)
            assert patched != data
        for path, digest in reader.pins:
            assert hashlib.sha256((assets / path).read_bytes()).hexdigest() == digest, path


@pytest.mark.harness
def test_install_registers_readers_and_the_pause_stand_in():
    import gga.readers as harness_readers

    local_readers.install()
    assert SAMPLE_GAMES <= set(harness_readers.READERS)
    from gga.readers import pause

    reader = local_readers.READERS["off_line"]
    assert pause.without_pause(reader) is reader
    assert pause.pause_input_script("off_line") is None
