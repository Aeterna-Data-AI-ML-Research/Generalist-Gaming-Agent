"""The levers are text edits to another author's notebook: check they apply cleanly or not at all."""
import ast
import json
import sys
from collections import deque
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
        home = "https://github.com/Aeterna-Data-AI-ML-Research/" if lever.who == "ours" else "https://www.kaggle.com/code/"
        assert lever.who and lever.source.startswith(home) and lever.summary
        assert lever.edits and all(old and old != new for old, new in lever.edits)
        # the switch is introduced by the lever itself, so switching it off needs nothing else
        built = "False" if name in levers.BUILT_OFF else "True"
        assert any(f"\n{lever.switch} = {built}" in new for _, new in lever.edits)
    assert set(levers.BUILT_OFF) <= set(levers.DEFAULT)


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
        built = "False" if lever.name in levers.BUILT_OFF else "True"
        assert code.count(f"\n{lever.switch} = {built}") == 1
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



class _FakeController:
    def __init__(self, fn, src, el):
        self.fn, self.src, self.t0, self.on = fn, src, el, True


def _kb_agent():
    """An object with the lever's own methods and start-of-game state (none of the base's code runs here)."""
    import re
    lever = levers.LEVERS["keep_best"]
    env = {"re": re, "Controller": _FakeController, "KEEP_BEST": True}
    exec(next(new for _, new in lever.edits if "KEEP_BEST_HOLD_S = " in new).split("\n", 2)[2], env)  # the switches
    env["KEEP_BEST"] = True
    exec("class Agent:\n" + levers._KEEP_BEST_METHODS, env)
    agent = env["Agent"]()
    agent.ctl, agent.ctl_events, agent.last_elapsed = None, [], 0.0
    start = next(new for old, new in lever.edits if old.startswith("        self.ctl = None "))   # the edit to _new_game
    state = [ln.strip() for ln in start.splitlines() if ln.strip().startswith("self.kb_")]
    assert len(state) == 2
    exec("\n".join(state), {"self": agent})
    return agent


def _kb_play(agent, scores, start, swaps=()):
    """Coach replies every 6 s: a reading at t, its reply at t + 5.5 s, when a new controller may start."""
    for i, score in enumerate(scores):
        read = start + 6.0 * i
        agent.last_elapsed = read + 5.5
        agent._kb_score(f"{score} (BEST 99999)", read, True)
        if i in swaps:                                   # what the lever's edit in _ctl_advice does
            agent.kb_swap = (agent.ctl, agent.last_elapsed)
            agent.ctl = _FakeController(None, swaps[i], agent.last_elapsed)
    return start + 6.0 * len(scores)


def test_keep_best_reads_the_score_field():
    number = _kb_agent()._kb_number
    assert number("2256 (BEST 2256)") == 2256 and number("~954 last run (BEST 3260)") == 954
    assert number("BEST 390, now 70") == 70 and number("12,450 points") == 12450 and number("1.5 laps") == 1.5
    assert number("Level 1, 22 enemies left") == 1
    assert number("?") is None and number("") is None and number(None) is None


def test_keep_best_puts_the_best_controller_back_when_its_successors_earn_nothing():
    agent = _kb_agent()
    # A plays 60 s and earns 2400; then the game is lost and B, C, D earn nothing for over a minute
    t = _kb_play(agent, [0], 0.0, {0: "A"})
    t = _kb_play(agent, [300 * i for i in range(1, 9)], t)
    a = agent.ctl
    t = _kb_play(agent, [2400, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], t, {0: "B", 3: "C", 6: "D"})
    assert agent.kb_champ is a and agent.ctl.src == "D", "one minute of patience first"
    # A started 5.5 s into the first 6 s interval, so it gets 0.5 / 6 of that interval's 300 points and all the rest
    assert round(a.kb_gain) == 2125 and round(a.kb_secs) == 54, "points go to the controller that played"
    assert not hasattr(agent.ctl, "kb_gain") or agent.ctl.kb_gain == 0, "the newest controller earned nothing"
    t = _kb_play(agent, [0, 0, 0], t)
    back = [e for e in agent.ctl_events if e.startswith("best back")]
    assert len(back) == 1 and agent.ctl.src == "A" and agent.ctl is agent.kb_champ and agent.ctl is not a
    assert agent.kb_hold == pytest.approx(agent.ctl.t0 + 30.0)
    assert "put your best controller so far back" in agent._kb_note(agent.ctl.t0 + 5)
    assert agent._kb_note(agent.kb_hold + 1) == ""
    # back in play it earns nothing either: after the hold it is no longer "the best", and nothing is put back again
    t = _kb_play(agent, [0] * 8, t, {7: "E"})
    assert agent.kb_champ is None and any(e.startswith("best dismissed") for e in agent.ctl_events)
    _kb_play(agent, [0] * 20, t)
    assert agent.ctl.src == "E" and len([e for e in agent.ctl_events if e.startswith("best back")]) == 1


def test_keep_best_leaves_successors_alone_when_they_earn_too():
    agent = _kb_agent()
    t = _kb_play(agent, [0], 0.0, {0: "A"})
    t = _kb_play(agent, [300 * i for i in range(1, 9)], t, {7: "B"})
    # B earns a third of A's rate: above the quarter that would bring A back
    _kb_play(agent, [2400 + 100 * i for i in range(1, 30)], t)
    assert agent.ctl.src == "B" and not [e for e in agent.ctl_events if e.startswith("best back")]


def test_keep_best_does_nothing_without_a_readable_score_or_a_controller():
    agent = _kb_agent()
    for i in range(30):
        agent.last_elapsed = 6.0 * i + 5.5
        agent._kb_score("?" if i % 2 else "Level 1", 6.0 * i, True)
    assert agent.ctl is None and agent.kb_champ is None and not agent.ctl_events


def test_keep_best_holds_the_returned_controller_against_new_code():
    import textwrap
    import types
    new = next(new for old, new in levers.LEVERS["keep_best"].edits if old == "        self.ctl = Controller(fn, code, el)\n")
    src = "def install(self, fn, code, el):\n" + textwrap.indent(textwrap.dedent(new), "    ")

    def run(switch_on, el):
        env = {"Controller": _FakeController, "KEEP_BEST": switch_on}
        exec(src, env)
        best = _FakeController(None, "best", 20.0)
        agent = types.SimpleNamespace(ctl=best, kb_champ=best, kb_hold=50.0, kb_swap=None, ctl_events=[])
        env["install"](agent, None, "new", el)
        return agent, best

    agent, best = run(True, 40.0)
    assert agent.ctl is best and agent.ctl_events[0].startswith("held 40.0s"), "inside the hold the coach's code waits"
    agent, best = run(True, 51.0)
    assert agent.ctl.src == "new" and agent.kb_swap == (best, 51.0) and not agent.ctl_events
    agent, best = run(False, 40.0)
    assert agent.ctl.src == "new" and agent.kb_swap is None, "switched off, the base's behaviour"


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


# ---- levers after the stall sort (research log F34 to F43): echo_break, probe_guard, turn_pace ---------------------
class _FakeConvo:
    def __init__(self):
        self.turns = 0


def _fake_parse(text):
    """Stand-in for the base's parse_program: one op per ';' part, named by its first word."""
    body = text.split(":", 1)[1] if text.upper().startswith("ACT:") else text
    return [{"op": part.split()[0].lower()} for part in body.split(";") if part.split()]


def _stall_agent(name, methods, prefix, **env):
    """An object with one lever's own methods, its switches (turned on) and its start-of-game state."""
    import re
    lever = levers.LEVERS[name]
    env = {"re": re, "CoachConvo": _FakeConvo, "parse_program": _fake_parse, "UNSTICK_AFTER": 6, **env}
    switches = next(new for old, new in lever.edits if old == levers._SWITCH_ANCHOR)
    exec(switches[len(levers._SWITCH_ANCHOR):], env)
    assert env[lever.switch] is False, "built switched off"
    env[lever.switch] = True
    exec("class Agent:\n" + methods, env)
    agent = env["Agent"]()
    state = [ln.strip() for old, new in lever.edits if "def " not in new                 # the edit to _new_game
             for ln in new.splitlines() if ln.startswith(f"        self.{prefix}")]
    assert len(state) == 1, state
    exec(state[0], {"self": agent})
    agent.ctl_events, agent.journal, agent.last_elapsed, agent.convo = [], [], 0.0, _FakeConvo()
    return agent


def _edit_as_function(lever, starts, head, tail="", **env):
    """One edit's new text, wrapped in a function, so a test can run it with the switch on and off."""
    import textwrap
    new = next(new for old, new in levers.LEVERS[lever].edits if old.startswith(starts))
    exec(head + textwrap.indent(textwrap.dedent(new), "    ") + tail, env)
    return env["f"]


def _coach_reply(agent, fields, t):
    """What the base's _read_advice does around the echo_break edit: journal first, then the lever."""
    agent.last_elapsed = t
    agent.journal.append((t, dict(fields)))
    agent._echo_seen(fields)


def test_echo_break_acts_on_the_third_equal_reply_and_keeps_the_game_memory():
    agent = _stall_agent("echo_break", levers._ECHO_BREAK_METHODS, "echo_")
    first = {"SCREEN": "Race started", "SCORE": "?", "PLAN": "accelerate", "ACT": "hold ArrowUp"}
    same = {"SCREEN": "The car is on the grass.", "SCORE": "?", "PLAN": "Steer left", "ACT": "hold ArrowUp+ArrowLeft"}
    convo = agent.convo
    _coach_reply(agent, first, 6.0)
    _coach_reply(agent, same, 12.0)
    _coach_reply(agent, dict(same, SCREEN="the car  is on the GRASS."), 18.0)      # spacing and case do not matter
    assert agent.echo_n == 2 and agent.echo_warn == 0 and agent.convo is convo and not agent.ctl_events
    _coach_reply(agent, same, 24.0)
    assert agent.echo_warn == 3 and agent.convo is not convo, "the conversation with the copies in it is dropped"
    assert [f["SCREEN"] for _, f in agent.journal] == ["Race started", "The car is on the grass."], "one copy stays"
    assert agent.ctl_events == ["echo break 24.0s: 3 replies in a row were the same"]
    note = agent._echo_note()
    assert "your last 3 replies were word for word the same" in note and agent.echo_warn == 0, "said once"
    # a fourth equal reply acts again at once; a different one ends it
    _coach_reply(agent, same, 30.0)
    assert agent.echo_warn == 4 and len(agent.ctl_events) == 2
    _coach_reply(agent, dict(same, SCREEN="The car is back on the road."), 36.0)
    assert agent.echo_n == 1 and len(agent.ctl_events) == 2


def test_echo_break_ignores_empty_replies_and_changing_scores():
    agent = _stall_agent("echo_break", levers._ECHO_BREAK_METHODS, "echo_")
    for i in range(6):
        _coach_reply(agent, {}, 6.0 * i)
    assert agent.echo_n == 0 and not agent.ctl_events
    for i in range(6):                                           # a controller game going well: the score moves
        _coach_reply(agent, {"SCREEN": "Run climbing", "SCORE": str(100 * i), "PLAN": "keep", "ACT": "tap ArrowDown"}, 6.0 * i)
    assert agent.echo_n == 1 and not agent.ctl_events


def test_echo_break_switched_off_adds_nothing_to_the_request():
    import types
    for switch_on, want in ((False, ["time"]), (True, ["time", "NOTE"])):
        f = _edit_as_function("echo_break", "        w = self._warnings(", "def f(self, text, refused, _screen_key):\n",
                              "    return text\n", ECHO_BREAK=switch_on)
        agent = types.SimpleNamespace(echo_warn=3, prev_small=None, _echo_note=lambda: "NOTE", _warnings=lambda r, k: "")
        assert f(agent, ["time"], "", lambda small: 0) == want


def test_probe_guard_reads_who_is_steering():
    agent = _stall_agent("probe_guard", levers._PROBE_GUARD_METHODS, "pg_")
    for fields, on in (({"MODE": "live", "ACT": "click 487 100; wait 300; click 487 130"}, True),
                       ({"MODE": "live", "ACT": "drag 100 100 300 300"}, True),
                       ({"MODE": "turns", "ACT": "tap Enter"}, True),
                       ({"MODE": "live", "ACT": "hold d+Mouse 600 300"}, False),     # mouse aim in a shooter
                       ({"MODE": "live", "ACT": "tap Enter"}, False),
                       ({"MODE": "live"}, False)):
        agent.last_elapsed = 40.0
        agent._pg_seen(fields)
        assert agent.pg_on is on and agent.pg_t == 40.0, fields


def test_probe_guard_withholds_only_while_the_reply_is_fresh():
    agent = _stall_agent("probe_guard", levers._PROBE_GUARD_METHODS, "pg_")
    agent.frozen = 6
    assert agent._pg_holds(10.0) is False and agent.pg_n == 0, "nothing known about the coach yet"
    agent.last_elapsed = 10.0
    agent._pg_seen({"MODE": "live", "ACT": "click 487 100"})
    assert agent._pg_holds(16.0) is True and agent.pg_n == 1
    assert agent.ctl_events == ["probe guard 16.0s: blind probes withheld, the coach is using the mouse or turns"]
    agent.frozen = 8
    assert agent._pg_holds(17.0) is True and agent.pg_n == 2 and len(agent.ctl_events) == 1, "one line per still spell"
    assert agent._pg_holds(10.0 + 75.0 + 1.0) is False, "a coach that has gone quiet no longer holds the probes back"
    agent.last_elapsed = 90.0
    agent._pg_seen({"MODE": "live", "ACT": "tap Space"})
    assert agent._pg_holds(92.0) is False and agent.pg_n == 2


def test_probe_guard_switched_off_leaves_the_base_decision():
    import types
    head = "def f(self, el, coach_reads_menu):\n"
    tail = "        return True\n    return False\n"
    for frozen, menu, base in ((6, True, True), (7, True, False), (4, True, False), (6, False, False), (64, False, True)):
        calls = []
        agent = types.SimpleNamespace(frozen=frozen, notes="", _pg_holds=lambda el, calls=calls: calls.append(el) or True)
        off = _edit_as_function("probe_guard", "        if (self.frozen >= UNSTICK_AFTER", head, tail,
                                PROBE_GUARD=False, UNSTICK_AFTER=6)
        assert off(agent, 1.0, lambda notes, menu=menu: menu) is base and not calls, "off: the base's rule, the lever never asked"
        on = _edit_as_function("probe_guard", "        if (self.frozen >= UNSTICK_AFTER", head, tail,
                               PROBE_GUARD=True, UNSTICK_AFTER=6)
        assert on(agent, 1.0, lambda notes, menu=menu: menu) is False
        assert len(calls) == (1 if base else 0), "the lever is asked only when the base would probe"


def test_turn_pace_speaks_up_only_when_the_coach_plays_one_move_a_reply():
    agent = _stall_agent("turn_pace", levers._TURN_PACE_METHODS, "tp_")
    agent.turn_moves = 0
    assert agent._tp_note(5.0) == ""
    for i in range(4):                                           # four replies, one click each, 30 s apart
        agent.turn_moves += 1
        agent._tp_played(_fake_parse("click 10 10; wait 300"), 30.0 * i)
        note = agent._tp_note(30.0 * i + 30.0)
        assert bool(note) is (agent.turn_moves >= 3), "not before the third turn reply"
    assert agent.tp_ops == 4 and agent.tp_t0 == 0.0
    assert note.startswith(" Pace: 4 moves in 4 replies, 2 moves a minute.") and "one ACT, separated by ;" in note
    # the coach starts chaining: at two moves a reply on average the note stops
    agent.turn_moves += 1
    agent._tp_played(_fake_parse("click 1 1; click 2 2; click 3 3; drag 1 1 2 2; click 4 4; click 5 5"), 150.0)
    assert agent.tp_ops == 10 and agent._tp_note(160.0) == ""


def test_turn_pace_switched_off_leaves_the_status_line():
    import types
    base = "MODE turns: the game since your last reply."
    for switch_on, want in ((False, base), (True, base + " PACE")):
        f = _edit_as_function("turn_pace", "                 'the game since your last reply.')",
                              "def f(self, el):\n    t = ('MODE turns: '\n", "    return t\n", TURN_PACE=switch_on)
        assert f(types.SimpleNamespace(_tp_note=lambda el: " PACE"), 1.0) == want


@needs_base
def test_stall_levers_use_names_the_base_defines():
    cells = base_cells()
    levers.apply(cells, ["echo_break", "probe_guard", "turn_pace"])
    code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    for name in ("class CoachConvo", "def parse_program(", "UNSTICK_AFTER = ", "self.ctl_events = [", "self.journal = [",
                 "self.turn_moves", "self.last_elapsed = ", "def _plan_request(self, info, el, refused)"):
        assert name in code, name


# ---- levers from the survey of all public notebooks (research log F44, F45) ---------------------------------
def _digit_args(part, switch_on):
    import re
    f = _edit_as_function("digit_keys", "        verb = toks[0]",
                          "def f(part):\n    toks = re.sub(r'[,()=]', ' ', part).split()\n",
                          "    return verb, args, nums\n",
                          re=re, DIGIT_KEYS=switch_on, _NUM=re.compile(r"^-?\d+(?:\.\d+)?$"))
    return f(part)


def test_digit_keys_reads_a_lone_digit_as_the_key():
    assert _digit_args("tap 1", True) == ("tap", ["Digit1"], [])
    assert _digit_args("tap 1 3", True) == ("tap", ["Digit1", "3"], [3.0]), "key 1, three times"
    assert _digit_args("hold 2 300", True) == ("hold", ["Digit2", "300"], [300.0])
    assert _digit_args("press 0", True)[1] == ["Digit0"]
    assert _digit_args("tap =", True) == ("tap", ["="], []), "'=' is stripped as punctuation before the lever"
    assert _digit_args("tap = 2", True) == ("tap", ["=", "2"], [2.0])


def test_digit_keys_leaves_every_other_command_alone():
    for part in ("click 250 310", "clicks 480 520 15", "tap Space 3", "tap w", "hold ArrowRight 500", "wait 300",
                 "tap 10", "hold 500", "drag 1 2 3 4", "scroll 5 5 300", "tap", "hold", "tap (", "hold ="):
        assert _digit_args(part, True) == _digit_args(part, False), part


def test_digit_keys_switched_off_is_the_base_parse():
    assert _digit_args("tap 1", False) == ("tap", ["1"], [1.0]), "the base: a count and no key, so no command"
    assert _digit_args("tap =", False) == ("tap", [], [])


def _drag_steps(x1, y1, x2, y2, switch_on):
    import math
    steps = []
    f = _edit_as_function("fine_drag", "                add([], [], 30, (x1, y1))",
                          "def f(x1, y1, x2, y2):\n", "",
                          add=lambda keys, buttons, ms, pos=None: steps.append((tuple(buttons), ms, pos)),
                          _math=math, _clamp=lambda v, lo, hi: max(lo, min(hi, v)),
                          FINE_DRAG=switch_on, FINE_DRAG_PX=20, FINE_DRAG_MAX=24)
    f(x1, y1, x2, y2)
    return steps


def test_fine_drag_moves_in_short_steps_and_ends_inside_the_commit_window():
    for x2, moves in ((100 + 60, 6), (100 + 300, 15), (100 + 480, 24), (100 + 1500, 24)):
        steps = _drag_steps(100, 200, x2, 200, True)
        held = [s for s in steps if s[0] == ("left",)]
        assert steps[0] == ((), 50, (100, 200)) and held[0] == (("left",), 100, (100, 200)), "press where it starts"
        path = [s[2][0] for s in held[1:-1]]
        assert len(path) == moves and path[-1] == x2 and path == sorted(path)
        assert held[-1] == (("left",), 50, (x2, 200)) and steps[-1] == ((), 50, None), "release where it ends"
        assert all(s[1] >= 50 for s in steps), "every step lasts a frame"
        assert sum(s[1] for s in steps) <= 1500, "inside COMMIT_MAX_S, so no reply replaces it half way"
    short = [s[2][0] for s in _drag_steps(100, 200, 400, 200, True) if s[0] == ("left",)][1:-1]
    assert max(b - a for a, b in zip([100] + short, short)) <= 20


def test_fine_drag_switched_off_is_the_base_drag():
    steps = _drag_steps(100, 200, 700, 200, False)
    assert [s[1] for s in steps] == [30, 60, 30, 30, 30, 30, 30, 30, 60, 30]
    assert [s[2][0] for s in steps[2:8]] == [200, 300, 400, 500, 600, 700]


@needs_base
def test_survey_levers_use_names_the_base_defines():
    cells = base_cells()
    levers.apply(cells, ["digit_keys", "fine_drag"])
    code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    for name in ("import math as _math", "def _clamp(", "_NUM = re.compile(", "COMMIT_MAX_S = 1.5", "def norm_key(",
                 "elif re.fullmatch(r'digit\\d', low):", "Keys: single characters (w a s d r 1 2 ...)"):
        assert name in code, name


# ---- the three changes from jiaweiliu159's build (research log F46) --------------------------------------------
def _think_for(switch_on, *, turns=0, ctl_on=False, turn_hold=False, frozen=0, looping=False, refused=False):
    """The allowance _plan_request passes on, and the request text, for one call."""
    import types
    f = _edit_as_function("think_tiers", "        self._convo_trim(info, el)\n", "def f(self, info, el, refused, text):\n",
                          "    return _think, text\n", THINK_TIERS=switch_on, THINK_FIRST=600, THINK_ROUTINE=1300)
    agent = types.SimpleNamespace(_convo_trim=lambda info, el: None, convo=types.SimpleNamespace(turns=turns),
                                  ctl=types.SimpleNamespace(on=ctl_on) if ctl_on is not None else None,
                                  turn_hold=turn_hold, frozen=frozen, _looping=lambda: looping)
    return f(agent, {}, 1.0, refused, ["time"])


def test_think_tiers_gives_the_first_reply_a_short_allowance_and_a_going_game_a_medium_one():
    think, text = _think_for(True)
    assert think == 600 and len(text) == 2 and text[1].startswith("FIRST REPLY: answer quickly")
    think, text = _think_for(True, turns=3, ctl_on=True)
    assert think == 1300 and "keep your reasoning short" in text[1]
    assert _think_for(True, turns=3, turn_hold=True)[0] == 1300
    assert _think_for(True, turns=3, ctl_on=None, turn_hold=True)[0] == 1300, "turns mode without any controller"
    # something is wrong, or nothing is going: the base's full allowance and no extra sentence
    for wrong in ({"frozen": 3}, {"looping": True}, {"refused": True}):
        assert _think_for(True, turns=3, ctl_on=True, **wrong) == (None, ["time"]), wrong
    assert _think_for(True, turns=3) == (None, ["time"])


def test_think_tiers_switched_off_is_the_base_allowance():
    for kw in ({}, {"turns": 3, "ctl_on": True}):
        assert _think_for(False, **kw) == (None, ["time"])
    for switch_on, think, want in ((False, 600, 3000), (True, None, 3000), (True, 600, 1600), (True, 1300, 2300)):
        f = _edit_as_function("think_tiers", "'max_tokens': COACH_THINK", "def f(think, max_new):\n    return {\n",
                              "    }['max_tokens']\n", THINK_TIERS=switch_on, COACH_THINK=2000)
        assert f(think, 1000) == want


def test_controller_first_adds_its_paragraph_to_the_coach_instructions_only_when_on():
    lever = levers.LEVERS["controller_first"]
    env = {}
    exec(next(new for old, new in lever.edits if old == levers._SWITCH_ANCHOR)[len(levers._SWITCH_ANCHOR):], env)
    para = env["_CTL_FIRST"]
    assert env["CONTROLLER_FIRST"] is False and para.startswith("\nCONTROLLER FIRST: in a fast real-time game")
    assert "CODE controller in your first reply" in para and para.endswith("CODE: none.")
    for switch_on, want in ((False, "BASE"), (True, "BASE" + para)):
        f = _edit_as_function("controller_first", "        return (SYSTEM_PLAN", "def f(imgs):\n", "    )\n",
                              SYSTEM_PLAN="BASE", _CTL_FIRST=para, CONTROLLER_FIRST=switch_on)
        assert f([(0.0, "frame")]) == (want, ["frame"])


def _repair_due(switch_on, el, *, note="your last controller was rejected: x", repairs=1, note_t=10.0, ctl_on=False):
    import types
    f = _edit_as_function("ctl_repair", "                     or (self._looping()", "def f(self, el, since, T):\n    return (False\n",
                          CTL_REPAIR=switch_on, CTL_REPAIR_S=3.0, CTL_REPAIR_TRIES=2)
    agent = types.SimpleNamespace(_looping=lambda: False, ctl_note=note, ctl_repairs=repairs, ctl_note_t=note_t,
                                  ctl=types.SimpleNamespace(on=True) if ctl_on else None)
    return bool(f(agent, el, 1.0, lambda name: 99.0))


def test_ctl_repair_asks_again_soon_after_a_failed_controller_and_not_for_ever():
    assert _repair_due(True, 11.0) and _repair_due(True, 12.9)
    assert not _repair_due(True, 13.0), "only within three seconds of the failure"
    assert _repair_due(True, 11.0, repairs=2) and not _repair_due(True, 11.0, repairs=3), "two tries in a row"
    assert not _repair_due(True, 11.0, ctl_on=True), "an earlier controller is still playing"
    assert not _repair_due(True, 11.0, note=""), "nothing failed"
    assert not _repair_due(False, 11.0), "switched off: the base's conditions alone"


def test_ctl_repair_counts_failures_and_starts_again_with_a_working_controller():
    import types
    lever = levers.LEVERS["ctl_repair"]
    agent = types.SimpleNamespace(ctl_cur=1, ctl_prev=1)
    start = next(n for o, n in lever.edits if "told to the coach" in o)
    dropped = next(n for o, n in lever.edits if "f'your last controller was dropped" in o)
    rejected = next(n for o, n in lever.edits if "f'your last controller was rejected" in o)
    taken = next(n for o, n in lever.edits if o.startswith("        self.ctl_note = ''\n        self.ctl_cur"))
    import textwrap

    def run(text, **names):
        exec(textwrap.dedent(text), {"self": agent, **names})

    run(start)
    assert (agent.ctl_note, agent.ctl_repairs) == ("", 0) and agent.ctl_note_t < -1e8
    run(dropped, why="3 errors", el=20.0)
    run(rejected, err="no control()", el=27.0)
    assert agent.ctl_repairs == 2 and agent.ctl_note_t == 27.0 and agent.ctl_note.endswith("rejected: no control()")
    run(taken)
    assert agent.ctl_repairs == 0 and agent.ctl_note == ""


@needs_base
def test_jiaweiliu_levers_use_names_the_base_defines():
    cells = base_cells()
    levers.apply(cells, ["think_tiers", "controller_first", "ctl_repair"])
    code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    for name in ("COACH_THINK = 2000", "def generate(self, system, images, text, prefill, max_new, mode, budget=None, convo=None)",
                 "self.messages, self.turns, self.trims, self.tokens = [], 0, 0, 0", "def _plan_request(self, info, el, refused)",
                 "self.frozen = ", "def _looping(self)", "CTL_PLAN_EVERY_S", "upper().startswith('DONE')",
                 "parts.append('CONTROLLER: none' + (f' ({self.ctl_note})' if self.ctl_note else ''))"):
        assert name in code, name
    plan = code[code.index("    def _plan_request(self, info, el, refused)"):]
    plan = plan[:plan.index("\n    def ", 10)]
    assert "_think, self.convo)" in plan and "_CTL_FIRST if CONTROLLER_FIRST" in plan, "both edits sit in _plan_request"
    stop = code[code.index("            self.ctl_note = f'your last controller was dropped: {why}'") - 900:]
    assert "def _ctl_stop(self" in stop[:900] and " el" in stop[:900].split("def _ctl_stop(self")[1].split("):")[0]


# ---- ctl_lenient: harmless habits of coach-written controllers (research log F50) ------------------------------
def _lenient_cell(switch_on):
    """The built agent cell's controller sandbox: definitions of ctl_compile and what it uses, from the base + lever."""
    import builtins
    import math
    import random
    import re
    import types
    cells = base_cells()
    levers.apply(cells, ["ctl_lenient"])
    src = next(s for s in ("".join(c["source"]) for c in cells) if "def ctl_compile(src)" in s)
    env = {"_builtins": builtins, "_math": math, "math": math, "_random": random, "_re": re, "re": re, "_ast": ast,
           "_sys": sys, "CTL_LENIENT": switch_on, "CTL_MAX_LINES": 20000, "CTL_SRC_MAX": 3000}
    want = {"_SAFE_BUILTINS", "_BAD_NAMES", "_BAD_NODES", "_MATH_NAMES", "_IMPORT_OK", "_CTL_FILE", "_make_point", "Blob",
            "_Budget", "_limited", "_Record", "_record_type", "_axis", "_CtlLenient", "ctl_compile"}
    for node in ast.parse(src).body:
        names = {getattr(node, "name", None)} | {t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)}
        if names & want:
            exec(compile(ast.Module([node], []), "cell", "exec"), env)
    state = next(n for n in ast.parse(src).body if getattr(n, "name", "") == "CtlState")
    state.body = [n for n in state.body if getattr(n, "name", "") in ("_xy", "dist", "nearest")]
    exec(compile(ast.Module([state], []), "cell", "exec"), env)
    return types.SimpleNamespace(**{k: env[k] for k in ("ctl_compile", "CtlState", "Blob", "_make_point")})


_HABITS = {
    "a record made with type()": "def control(s):\n    p = type('P', (), {'x': 500, 'y': 80, 'hp': 3})()\n"
                                 "    b = s.nearest([p], 1, 1)\n    return f'hold Mouse {b.x} {b.y} {p.hp}'",
    "x of a tuple": "def control(s):\n    p = (500, 80)\n    return f'hold Mouse {p.x} {p.y} {3}'",
    "x of a dict": "def control(s):\n    p = {'x': 500, 'y': 80}\n    return f'hold Mouse {p.x} {p.y} {3}'",
    "dist with separate coordinates": "def control(s):\n    d = int(s.dist((3, 4), 0, 0) + s.dist(0, 0, (3, 4)) + s.dist(0, 0, 3, 4))\n"
                                      "    return f'hold Mouse 500 {65 + d} 3'",
}


@needs_base
@pytest.mark.parametrize("habit", list(_HABITS))
def test_ctl_lenient_accepts_the_habit_and_the_base_does_not(habit):
    on, off = _lenient_cell(True), _lenient_cell(False)
    fn, err = on.ctl_compile(_HABITS[habit])
    assert err == "" and fn(on.CtlState()) == "hold Mouse 500 80 3"
    fn, err = off.ctl_compile(_HABITS[habit])
    if fn is not None:
        with pytest.raises((AttributeError, TypeError)):
            fn(off.CtlState())
    else:
        assert err == "type is not allowed"


@needs_base
def test_ctl_lenient_keeps_the_sandbox_and_real_errors():
    on = _lenient_cell(True)
    for src, why in (("def control(s):\n    return str(type(s))", "type is not allowed"),
                     ("def control(s):\n    return s._cur", "attribute _cur is not allowed"),
                     ("def control(s):\n    return (1, 2).__class__.x", "attribute __class__ is not allowed"),
                     ("def control(s):\n    return eval('1')", "eval is not allowed")):
        assert on.ctl_compile(src) == (None, why)
    fn, _ = on.ctl_compile("def control(s):\n    return None .x")
    with pytest.raises(AttributeError, match="'NoneType' object has no attribute 'x'"):      # the coach still reads this
        fn(on.CtlState())
    fn, _ = on.ctl_compile("def control(s):\n    b = Blob(7, 8, 2, 3, 1, 7, 8, 8, 10)\n    b.x += 1\n    return f'{b.x} {b.w} {b.h}'")
    assert fn(on.CtlState()) == "8 2 3"


def test_ctl_lenient_reads_letters_written_together_as_several_keys():
    import re
    new = next(new for old, new in levers.LEVERS["ctl_lenient"].edits if old.startswith("                for w in words:"))
    for on, word, want in ((True, "wd", "w d"), (True, "WS+Mouse", "W S Mouse"), (True, "was", "w a s"), (True, "w+d", "w d"),
                           (True, "dd", "dd"), (True, "space", "space"), (True, "a", "a"), (False, "wd", "wd")):
        got = []
        import textwrap
        exec(textwrap.dedent(new) + "        got.append(k)\n", {"re": re, "CTL_LENIENT": on, "words": [word], "got": got})
        assert " ".join(got) == want, word


@needs_base
def test_player_tracker_reads_letters_written_together_as_the_parser_does():
    import math
    import re
    cells = base_cells()
    levers.apply(cells, ["ctl_lenient"])
    src = next(s for s in ("".join(c["source"]) for c in cells) if "def ctl_keys_dir(cmd)" in s)
    for on, want in ((True, (0.71, -0.71)), (False, None)):
        env = {"_re": re, "_math": math, "CTL_LENIENT": on}
        for node in ast.parse(src).body:
            if getattr(node, "name", "") == "ctl_keys_dir" or any(getattr(t, "id", "") == "_DIRS" for t in getattr(node, "targets", [])):
                exec(compile(ast.Module([node], []), "cell", "exec"), env)
        got = env["ctl_keys_dir"]("hold wd+Mouse 500 300")
        assert (got and tuple(round(v, 2) for v in got)) == want
        assert tuple(round(v, 2) for v in env["ctl_keys_dir"]("hold w+d")) == (0.71, -0.71)
        assert env["ctl_keys_dir"]("hold add") is None


@needs_base
def test_long_track_finds_a_player_who_holds_each_direction_for_three_seconds():
    """The base's own tracker on a drawn scene: one square follows the keys, three drift."""
    np = pytest.importorskip("numpy")
    sys.path.insert(0, str(REPO / "tools"))
    import replay_controllers
    ns = replay_controllers.load_engine()
    held = {"d": (1, 0), "s": (0, 1), "a": (-1, 0), "w": (0, -1)}
    found = {}
    for on in (False, True):
        ns["LONG_TRACK"] = on
        tracker, x, y, cmd, hits = ns["CtlTracker"](), 60.0, 30.0, None, 0
        drift = [[20.0 + 50 * i, 90.0, 0.7 + 0.3 * i] for i in range(3)]
        for k in range(100):
            view = np.full((120, 200, 3), 18, np.int16)
            for d in drift:
                d[0] = (d[0] + d[2]) % 190
                view[int(d[1]):int(d[1]) + 5, int(d[0]):int(d[0]) + 6] = (220, 60, 50)
            view[int(y):int(y) + 6, int(x):int(x) + 6] = (60, 200, 240)
            tracker.update(view, 0.2 * k, cmd)
            blob = tracker.me()
            hits += blob is not None and abs(blob.x - (x + 3) * 5) < 25 and abs(blob.y - (y + 3) * 1000 / 120) < 30
            key = "dsaw"[k // 15 % 4]
            cmd, x, y = f"hold {key}", x + 4 * held[key][0], y + 3 * held[key][1]
        found[on] = hits
    assert found[False] == 0 and found[True] >= 25, found


def _mini_golf(switch_on, seconds=20.0, ball=True, clock=False, stops_at=5.0, turns=1):
    """Drawn mini-golf seen through the base's small picture: when is the coach asked after each shot?"""
    import types
    np = pytest.importorskip("numpy")
    image = pytest.importorskip("PIL.Image")
    draw = pytest.importorskip("PIL.ImageDraw")
    env = {"np": np, "SMALL_MOTION": switch_on, "SMALL_MAX_S": 7.0, "SMALL_STEPS": 3, "SMALL_CELL": 0.06,
           "SMALL_BUSY_S": 15.0, "SMALL_BUSY_N": 3, "SMALL_BUSY_SHARE": 0.3, "SMALL_CAPS": 2}
    exec("class A:\n" + levers._SMALL_MOTION_METHODS, env)
    a = env["A"]()
    vars(a).update(vars(types.SimpleNamespace(sm_hist=deque(maxlen=3), sm_masks=deque(), sm_t=None, sm_caps=0,
                                              sm_turn=None, ctl_events=[], turn_t=0.0, turn_until=None)))
    asked, prev, still, shot = [], None, 0, 1.0
    a.turn_t, a.turn_until = shot, shot + 0.8
    for k in range(int(seconds * 5)):
        el = 0.2 * k
        im = image.new("L", (800, 600), 110)
        d = draw.Draw(im)
        if ball:
            u = min(max(el - shot, 0.0), stops_at) / stops_at
            x = 60 + 40 * len(asked) + 400 * (2 * u - u * u)           # slows down and stops
            d.ellipse((x, 300, x + 14, 314), fill=240)
        if clock:
            d.rectangle((700, 20, 708 + 8 * (int(el) % 3), 40), fill=240)
        small = np.asarray(im.resize((96, 54), image.BILINEAR), dtype=np.float32) / 255.0
        still = still + 1 if prev is not None and np.abs(small - prev).mean() < 0.004 else 0
        prev = small
        a._small_look(small, el)
        if len(asked) < turns and el >= a.turn_until and (still >= 3 or el >= a.turn_until + 3.0) and not a._small_wait(el):
            asked.append(round(el - shot, 1))
            shot = el + 1.0
            a.turn_t, a.turn_until = shot, shot + 0.8
    return asked, a


def test_small_motion_waits_until_a_small_ball_has_stopped():
    off, a = _mini_golf(False)
    assert off[0] <= 1.2 and "still moving" in a.ctl_events[0], "the base asks while the ball rolls"
    on, a = _mini_golf(True)
    assert 4.0 <= on[0] <= 5.6 and "at rest" in a.ctl_events[0], on


def test_small_motion_ignores_a_clock_and_gives_up_on_a_scene_that_never_rests():
    still, _ = _mini_golf(True, ball=False)
    assert still[0] <= 1.2, "nothing moves: no delay"
    clock, _ = _mini_golf(True, seconds=60.0, ball=False, clock=True, turns=8)
    assert all(t <= 1.4 for t in clock[3:]) and len(clock) == 8, clock
    restless, a = _mini_golf(True, seconds=60.0, stops_at=30.0, turns=3)
    assert all(7.0 <= t <= 8.2 for t in restless[:2]) and restless[2] <= 1.4, restless


@needs_base
def test_small_motion_is_wired_into_the_turn_request():
    cells = base_cells()
    levers.apply(cells, ["quiet_tail", "turn_pace", "small_motion"])
    code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    i, j = code.index("self._small_wait(el)"), code.index("self.coach_reply_can_act = True\n            self.pending_plan")
    assert 0 < j - i < 300 and code.index("need_plan = self._turn_due(") < i
    assert "from collections import deque" in code and code.count("self._small_look(small, el)") == 1
