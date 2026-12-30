"""Summarise a notebook run's ``coach_trace.json``: who played each game, and what stopped the controllers.

    python tools/trace_report.py runs/kaggle/gga-research-a_v2/coach_trace.json
    python tools/trace_report.py TRACE.json --show off_line:1          # the coach's words and code for one game

The scoring section of the submission notebook writes one record per ``model`` game: the timeline of
the agent's mode (``ctl`` a coach-written controller, ``act`` the actor model, ``turn`` / ``turn-wait``
turn mode, ``unstick`` scripted probes, ...), every coach reply, and the controller events the agent
keeps (start with source, stop with reason, reject with reason, resume).

The "share" columns are shares of game time, from the mode timeline. They are counts over a whole
game, so they move far less between identical runs than the score does.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path


def mode_shares(modes: list, end_s: float = 600.0) -> dict:
    """Share of game time spent in each mode, from a list of [elapsed_s, mode] change points."""
    if not modes:
        return {}
    spans = Counter()
    for (t, mode), (t_next, _) in zip(modes, modes[1:] + [[max(end_s, modes[-1][0]), ""]]):
        spans[mode or "none"] += max(0.0, float(t_next) - float(t))
    total = sum(spans.values()) or 1.0
    return {mode: span / total for mode, span in spans.most_common()}


def event_kind(event: str) -> str:
    """'start', 'reject', 'resume', 'returned', a keep_best event or 'stop: <reason>' for one event line."""
    head = event.split("\n", 1)[0]
    if head.startswith("start"):
        return "start"
    if head.startswith("reject"):
        return "reject"
    if head.startswith("resume"):
        return "resume"
    if head.startswith("playfield returned"):
        return "returned"
    if head.startswith("unlabelled code"):
        return "unlabelled"
    for kind in ("best back", "best dismissed", "held",            # lever keep_best
                 "echo break", "probe guard"):                    # levers echo_break, probe_guard
        if head.startswith(kind + " "):
            return kind
    match = re.match(r"stop [\d.]+s after (\d+) calls: (.*)", head)
    if match:
        reason = match.group(2)
        for known in ("scene change", "frozen screen", "not renewed", "input refused", "error", "it returned DONE",
                      "no command", "the coach said none"):
            if reason.startswith(known):
                return f"stop: {known}"
        return f"stop: {reason[:30]}"
    return head[:30]


_CODE_LABEL = re.compile(r"(?im)^[ \t*#]*CODE[ \t*]*:")       # what the agent's parser looks for


def unlabelled_controllers(advice: list) -> int:
    """Coach replies that contain a controller but no 'CODE:' label (the base drops those; F21)."""
    return sum(1 for a in advice if "def control" in a.get("text", "") and not _CODE_LABEL.search(a["text"]))


_FIELD = re.compile(r"(?m)^\s*(SCREEN|SCORE|PLAN|MODE|ACT)\s*:\s*(.*)$")


def reply_fields(text: str) -> dict:
    """The coach reply's one-line fields, last one winning, as the agent reads them."""
    return {k: v.strip() for k, v in _FIELD.findall(text or "")}


def repeated_replies(advice: list) -> int:
    """Replies whose SCREEN, SCORE, PLAN and ACT equal the reply before (F38); the lever echo_break acts on these."""
    keys = [" | ".join(re.sub(r"\s+", " ", f.get(k, "")[:300]).strip().lower() for k in ("SCREEN", "SCORE", "PLAN", "ACT"))
            for f in (reply_fields(a.get("text", "")) for a in advice)]
    return sum(1 for prev, key in zip(keys, keys[1:]) if key == prev and key.strip(" |"))


def turn_pace(advice: list) -> tuple:
    """(replies that chose turns mode, moves in their ACT lines); waits are not moves (F39)."""
    replies = moves = 0
    for f in (reply_fields(a.get("text", "")) for a in advice):
        if f.get("MODE", "").lower().startswith("turn"):
            replies += 1
            moves += sum(1 for op in f.get("ACT", "").split(";") if op.strip() and not op.strip().lower().startswith("wait"))
    return replies, moves


def summarise(row: dict) -> dict:
    shares = mode_shares(row.get("modes") or [])
    kinds = Counter(event_kind(e) for e in row.get("ctl_events") or [])
    calls = [int(m.group(1)) for e in row.get("ctl_events") or []
             for m in [re.match(r"stop [\d.]+s after (\d+) calls", e)] if m]
    return {"game": row.get("game"), "repeat": row.get("repeat"), "arm": row.get("arm"),
            "score": row.get("score"), "raw_best": row.get("raw_best"),
            "ctl_share": shares.get("ctl", 0.0), "shares": shares, "events": dict(kinds),
            "coach_replies": len(row.get("advice") or []),
            "unlabelled": unlabelled_controllers(row.get("advice") or []),
            "repeated": repeated_replies(row.get("advice") or []),
            "turn_pace": turn_pace(row.get("advice") or []),
            "ctl_calls_per_run": calls, "motion_counts": row.get("motion_counts")}


def report(rows: list) -> str:
    out = []
    for s in sorted((summarise(r) for r in rows), key=lambda s: (str(s["game"]), str(s["arm"]), s["repeat"] or 0)):
        score = "none" if s["score"] is None else f"{s['score']:.3f}"
        others = ", ".join(f"{m} {v:.0%}" for m, v in s["shares"].items() if m != "ctl" and v >= 0.02)
        stops = ", ".join(f"{k.split(': ', 1)[1]} x{n}" for k, n in sorted(s["events"].items()) if k.startswith("stop"))
        out.append(f"{s['game']:20s} rep {s['repeat']} {str(s['arm'] or ''):8s} score {score} raw {s['raw_best']!s:6} | "
                   f"controller {s['ctl_share']:.0%} of the game; {others}")
        out.append(f"{'':20s} coach replies {s['coach_replies']}; controllers started {s['events'].get('start', 0)}, "
                   f"rejected {s['events'].get('reject', 0)}, resumed by coach {s['events'].get('resume', 0)}, "
                   f"resumed after a flash {s['events'].get('returned', 0)}; stops: {stops or 'none'}")
        if s["unlabelled"]:
            out.append(f"{'':20s} controllers written without the CODE: label {s['unlabelled']}, "
                       f"of which the agent picked up {s['events'].get('unlabelled', 0)}")
        if any(k in s["events"] for k in ("best back", "best dismissed", "held")):
            out.append(f"{'':20s} keep_best: best controller put back {s['events'].get('best back', 0)}, "
                       f"new code held off {s['events'].get('held', 0)}, "
                       f"dismissed after earning nothing {s['events'].get('best dismissed', 0)}")
        if s["repeated"] >= 2 or "echo break" in s["events"]:
            out.append(f"{'':20s} the coach repeated its previous reply {s['repeated']} times; "
                       f"echo_break acted {s['events'].get('echo break', 0)} times")
        if "probe guard" in s["events"]:
            out.append(f"{'':20s} probe_guard: blind probes withheld in {s['events']['probe guard']} still spells")
        if s["turn_pace"][0] >= 3:
            out.append(f"{'':20s} turns mode: {s['turn_pace'][0]} replies, "
                       f"{s['turn_pace'][1] / s['turn_pace'][0]:.1f} moves per reply")
        if s["motion_counts"]:
            out.append(f"{'':20s} motion cues: {s['motion_counts']}")
    return "\n".join(out)


def show(rows: list, game: str, repeat: int, limit: int = 4000) -> str:
    out = []
    for row in rows:
        if row.get("game") != game or int(row.get("repeat", 0)) != repeat:
            continue
        out.append(f"== {game} repeat {repeat} arm {row.get('arm')} score {row.get('score')} raw {row.get('raw_best')}")
        out.append("-- mode timeline (elapsed s, mode): " + " ".join(f"{t:g}:{m}" for t, m in (row.get("modes") or [])[:120]))
        for advice in row.get("advice") or []:
            out.append(f"-- coach at {advice['t']} s:\n{advice['text'][:limit]}")
        for event in row.get("ctl_events") or []:
            out.append(f"-- controller event: {event[:limit]}")
    return "\n".join(out) or f"no record for {game} repeat {repeat}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trace", help="a coach_trace.json written by the notebook's scoring section")
    ap.add_argument("--show", metavar="GAME:REPEAT", help="print the coach's replies and controller events of one game")
    ap.add_argument("--limit", type=int, default=4000, help="characters kept of each reply with --show")
    args = ap.parse_args()
    rows = json.loads(Path(args.trace).read_text())
    if args.show:
        game, _, repeat = args.show.partition(":")
        print(show(rows, game, int(repeat or 0), args.limit))
    else:
        print(report(rows))


if __name__ == "__main__":
    main()
