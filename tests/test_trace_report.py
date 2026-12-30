"""The trace summary: mode shares from change points, and controller events sorted by kind."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import trace_report as tr  # noqa: E402


def test_mode_shares_use_the_time_until_the_next_change():
    shares = tr.mode_shares([[0, "act"], [60, "ctl"], [360, "act"]], end_s=600)
    assert round(shares["ctl"], 3) == 0.5 and round(shares["act"], 3) == 0.5
    assert tr.mode_shares([]) == {}


def test_events_are_sorted_by_kind_and_stop_reason():
    events = ["start 12.0s:\ndef control(s):\n    return 'hold right'",
              "stop 40.2s after 141 calls: scene change",
              "resume 46.0s",
              "playfield returned at 41.0s",
              "reject 50.0s: SyntaxError\ndef control(",
              "stop 90.0s after 200 calls: error: boom",
              "stop 99.0s after 3 calls: not renewed by the coach"]
    row = {"game": "g", "repeat": 0, "arm": "a", "score": 0.25, "raw_best": 10, "ctl_events": events,
           "modes": [[0, "act"], [12, "ctl"], [40.2, "act"]], "advice": [{"t": 5, "text": "SCREEN: x"}]}
    s = tr.summarise(row)
    assert s["events"] == {"start": 1, "stop: scene change": 1, "resume": 1, "returned": 1, "reject": 1,
                           "stop: error": 1, "stop: not renewed": 1}
    assert s["ctl_calls_per_run"] == [141, 200, 3] and s["coach_replies"] == 1
    text = tr.report([row])
    assert "scene change x1" in text and "resumed after a flash 1" in text
    assert "SCREEN: x" in tr.show([row], "g", 0) and "no record" in tr.show([row], "g", 3)


def test_controllers_without_the_label_are_counted():
    advice = [{"t": 1, "text": "SCREEN: x\nACT: hold d\n```python\ndef control(s):\n    return ''\n```"},
              {"t": 2, "text": "SCREEN: x\nACT: hold d\nCODE:\n```python\ndef control(s):\n    return ''\n```"},
              {"t": 3, "text": "SCREEN: x\nACT: hold d\nCODE: keep"}]
    row = {"game": "g", "repeat": 0, "arm": None, "score": 0.1, "raw_best": 1, "modes": [[0, "act"]],
           "advice": advice, "ctl_events": ["unlabelled code at 1.0s", "start 1.0s:\ndef control(s):\n    return ''"]}
    s = tr.summarise(row)
    assert s["unlabelled"] == 1 and s["events"]["unlabelled"] == 1
    assert "without the CODE: label 1, of which the agent picked up 1" in tr.report([row])


def test_keep_best_events_are_counted():
    row = {"game": "g", "repeat": 1, "arm": "keep", "score": 0.1, "raw_best": 5, "modes": [[0, "ctl"]], "advice": [],
           "ctl_events": ["start 5.0s:\ndef control(s): ...", "best back 90.0s: the controllers after it earned +0 in 61 s",
                          "held 95.5s: new code ignored while the best controller is back",
                          "best dismissed 125.0s: it earned nothing when put back"]}
    events = tr.summarise(row)["events"]
    assert events["best back"] == 1 and events["held"] == 1 and events["best dismissed"] == 1 and events["start"] == 1
    assert "best controller put back 1, new code held off 1, dismissed after earning nothing 1" in tr.report([row])


def _reply(screen, act, mode="live", score="5"):
    return {"t": 0.0, "text": f"SCREEN: {screen}\nSCORE: {score}\nPLAN: go on\nMODE: {mode}\nACT: {act}\nCODE: none"}


def test_repeated_replies_and_the_levers_that_act_on_them_are_counted():
    advice = [_reply("car on grass", "hold ArrowUp")] * 5 + [_reply("car on road", "hold ArrowUp")]
    row = {"game": "g", "repeat": 0, "arm": "echo", "score": 0.1, "raw_best": 1, "modes": [[0, "act"]], "advice": advice,
           "ctl_events": ["echo break 40.0s: 3 replies in a row were the same",
                          "probe guard 80.0s: blind probes withheld, the coach is using the mouse or turns"]}
    s = tr.summarise(row)
    assert s["repeated"] == 4 and s["events"]["echo break"] == 1 and s["events"]["probe guard"] == 1
    text = tr.report([row])
    assert "repeated its previous reply 4 times; echo_break acted 1 times" in text
    assert "blind probes withheld in 1 still spells" in text
    quiet = dict(row, advice=advice[-2:], ctl_events=[])
    assert "repeated its previous reply" not in tr.report([quiet]) and "probe_guard" not in tr.report([quiet])


def test_turn_pace_counts_moves_per_turn_reply():
    advice = [_reply("board", "click 10 10; wait 300; click 20 20; drag 1 1 2 2", mode="turns"),
              _reply("board", "click 10 10", mode="turns"), _reply("board", "click 5 5", mode="Turns"),
              _reply("board", "tap a; tap b", mode="live")]
    assert tr.turn_pace(advice) == (3, 5)
    row = {"game": "g", "repeat": 0, "arm": None, "score": 0.1, "raw_best": 1, "modes": [[0, "turn-wait"]],
           "advice": advice, "ctl_events": []}
    assert "turns mode: 3 replies, 1.7 moves per reply" in tr.report([row])
