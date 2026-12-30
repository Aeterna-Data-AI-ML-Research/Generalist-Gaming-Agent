"""Play one game locally WITH a score, using our readers (local_readers/).

    python tools/play.py --game off_line --agent agents/probe_agent.py --minutes 1

Same turn loop as the harness's own `python -m gga.game` (it calls the same
functions), plus: our score readers are installed first, and the result
carries the normalized score, the raw best value, the last reading with its
details and the best value at each game minute.

Two ways to give the agent:

  --agent path/agent.py   the agent runs in its own process, as in the harness's
                          local runner (90 s decision limit enforced).
  play(game, agent=obj)   from Python: an agent object that already lives in this
                          process, e.g. one built in a notebook around a model
                          server. The 90 s limit is not enforced here; the result
                          reports the slowest decision instead.

Environment: GGA_ROOT (default data/gga_dataset next to this repo), GGA_HEADLESS
(default 1 on a Mac; on Linux set DISPLAY to an Xvfb display instead), plus whatever
the agent reads (GGA_TRACE_DIR, ...).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GGA_ROOT = Path(os.environ.get("GGA_ROOT", REPO / "data" / "gga_dataset"))
if sys.platform == "darwin":                 # no Xvfb on a Mac; on Linux run headed under Xvfb, as the evaluation does
    os.environ.setdefault("GGA_HEADLESS", "1")
for _p in (str(REPO), str(GGA_ROOT)):        # the harness first, then this repo
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)


def setup() -> None:
    """Install our readers. The harness finds its own files from its location, so the
    current folder is left alone (on Kaggle the harness folder is read-only)."""
    import local_readers
    local_readers.install()


def _restore_seed(seed, before) -> None:
    """Put GGA_SEED back as play() found it."""
    if seed is None:
        return
    if before is None:
        os.environ.pop("GGA_SEED", None)
    else:
        os.environ["GGA_SEED"] = before


def play(game_id: str, *, agent_path: str | None = None, agent=None, minutes: float | None = None,
         video_dir: str | None = None, seed: int | None = None) -> dict:
    """One scored episode. Give agent_path (own process) or agent (this process). Call setup() first.

    seed: the page seed for this episode (the harness reads GGA_SEED once per browser). None leaves the
    environment as it is (the submission notebook sets GGA_SEED to 0 for ordinary runs; without it
    the harness uses its one public default seed), so every repeat plays the same level. The
    evaluation seeds each game from a secret salt.
    """
    from gga import lockstep as ls
    from gga.agent_worker import DECISION_LIMIT_S, AgentError, AgentSession, AgentTimeout
    from gga.game import Game
    from gga.protocol import Action, EpisodeEnded
    from gga.runner import _end_frame, _notice, _turn

    if (agent_path is None) == (agent is None):
        raise ValueError("give exactly one of agent_path and agent")
    session = None
    if agent_path is not None:
        session = AgentSession(agent_path)
        try:
            worker = session.ready()
        except (AgentError, AgentTimeout) as exc:
            print(getattr(exc, "traceback", "") or "", file=sys.stderr)
            raise RuntimeError(f"the agent failed to load: {exc}") from exc

    seed_before = os.environ.get("GGA_SEED")
    if seed is not None:
        os.environ["GGA_SEED"] = str(int(seed))
    try:
        game = Game(game_id, video_dir=video_dir)
    except BaseException:
        _restore_seed(seed, seed_before)
        raise
    steps, report, errors, think, agent_errors = 0, {}, [], [], 0
    try:
        end = _end_frame(game_id, minutes)
        game.initialize({"minutes": minutes} if minutes else {})
        tools = game.tools()
        while not game.is_terminal():
            try:
                obs = game.get_observation()
            except EpisodeEnded:
                break
            observed = time.monotonic()
            if obs.info.get("remaining_s") == 0.0:
                break
            if end is not None and obs.frame is not None and obs.frame + ls.CADENCE > end:
                continue
            if session is not None:
                action, cause, seen, worker = _turn(session, worker, obs, tools, observed + DECISION_LIMIT_S, report)
                if action is None:
                    break
                notice = _notice(cause, action)
            else:
                try:
                    action = agent.step(obs, tools)
                    if not hasattr(action, "tool"):
                        raise TypeError(f"step returned {type(action).__name__}, not an Action")
                except Exception as exc:                       # as the gateway does: the turn is skipped
                    agent_errors += 1
                    if agent_errors <= 3:
                        print(f"agent.step failed: {exc!r}", file=sys.stderr, flush=True)
                    action = Action("skip", {})
                notice, seen = None, True
            think.append(time.monotonic() - observed)
            result = game.handle_tool(action.tool, action.params, notice, seen)
            steps += 1
            if not result.get("ok") and result.get("error") != "episode is stopped":
                errors.append({"step": steps, "tool": action.tool, "error": result.get("error")})
    finally:
        if session is not None:
            session.close()
        game.stop()
        _restore_seed(seed, seed_before)

    stats = game.render_stats or {}
    think.sort()
    return {
        "game": game_id,
        "agent": agent_path or type(agent).__name__,
        "minutes": minutes,
        "seed": seed,                            # None: whatever GGA_SEED the environment holds
        "steps": steps,
        "score": game.get_score(),               # normalized [0, 1], None if the reader never read
        "raw_best": game.best_value,
        "reading": game.reading,
        "best_by_minute": stats.get("best_by_minute"),
        "state_s": stats.get("state_s"),
        "speed": stats.get("speed"),
        "lag": game.cadence_stats.get("lag"),
        "decision_s": ({"median": round(think[len(think) // 2], 3), "p95": round(think[int(len(think) * 0.95)], 3),
                        "max": round(think[-1], 3)} if think else None),
        "agent_exceptions": agent_errors,
        "action_errors": errors[:5],
        "action_error_count": len(errors),
        "driver_error": game.driver_error,
        "reader_lost": game.reader_lost,
        "observer_failures": game.observer_failures,
        **report,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True)
    ap.add_argument("--agent", required=True, help="path to an agent.py")
    ap.add_argument("--minutes", type=float, default=None, help="default: the game's own (10)")
    ap.add_argument("--video-dir", default=None)
    ap.add_argument("--out", default=None, help="also write the result JSON to this file")
    args = ap.parse_args()

    out_file = Path(args.out).resolve() if args.out else None
    video_dir = str(Path(args.video_dir).resolve()) if args.video_dir else None
    agent_path = str(Path(args.agent) if Path(args.agent).is_absolute() else REPO / args.agent)
    setup()
    try:
        out = play(args.game, agent_path=agent_path, minutes=args.minutes, video_dir=video_dir)
    except RuntimeError as exc:
        sys.exit(str(exc))
    out["agent"] = args.agent
    line = json.dumps(out)
    print(line)
    if out_file:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(line + "\n")


if __name__ == "__main__":
    main()
