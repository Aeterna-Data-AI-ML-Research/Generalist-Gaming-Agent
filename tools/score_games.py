"""Score an agent on several games, one after another, and print a table.

    python tools/score_games.py --agent agents/my_agent.py --minutes 10
    python tools/score_games.py --selftest          # checks the readers

Each game runs in its own process through tools/play.py (one game at a time:
two games sharing a machine would change reply timing). Results go to
--out-dir: one JSON per game and repeat, plus summary.json.

--selftest plays every sample game with our scripted probe agent, using an
opening that is known to start that game, and prints the raw value next to
the value the same run gave on our development machine. The probe replies at
once with inputs that depend only on the frame number, so a matching value
means the reader and the game behave the same here.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SAMPLE_GAMES = ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]   # the evaluation's order

# game -> (probe settings, minutes, raw value measured on the development machine 2026-12-28)
SELFTEST = {
    "off_line": ({"PROBE_MODE": "script", "PROBE_OPEN": "Space,Enter,click"}, 1.0, 3),
    "blarglike": ({"PROBE_MODE": "taps", "PROBE_OPEN": "wait@1000,Space"}, 1.5, 2),
    "cavebots": ({"PROBE_MODE": "idle", "PROBE_OPEN": "wait@1000,click@800:297"}, 2.0, 90),
    "asteroid_capitalist": ({"PROBE_MODE": "fire", "PROBE_OPEN": "wait@1000,click@800:622"}, 1.5, 960),
}


def play(game: str, agent: str, minutes: float | None, out: Path, env: dict[str, str]) -> dict:
    cmd = [sys.executable, str(REPO / "tools" / "play.py"), "--game", game, "--agent", agent, "--out", str(out)]
    if minutes:
        cmd += ["--minutes", str(minutes)]
    t0 = time.monotonic()
    done = subprocess.run(cmd, env={**os.environ, **env}, capture_output=True, text=True)
    if out.exists():
        row = json.loads(out.read_text())
    else:                                           # the run died before it could report
        row = {"game": game, "score": None, "raw_best": None, "error": (done.stderr or done.stdout)[-800:]}
    row["wall_s"] = round(time.monotonic() - t0, 1)
    return row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", default=None, help="path to an agent.py")
    ap.add_argument("--games", default=",".join(SAMPLE_GAMES), help="comma separated game ids")
    ap.add_argument("--minutes", type=float, default=None, help="default: each game's own (10)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if not args.selftest and not args.agent:
        ap.error("--agent is required (or use --selftest)")

    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.out_dir) if args.out_dir else REPO / "runs" / f"score_{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    games = [g.strip() for g in args.games.split(",") if g.strip()]
    rows = []
    for rep in range(args.repeats):
        for game in games:
            if args.selftest:
                env, minutes, expected = SELFTEST[game]
                agent = str(REPO / "agents" / "probe_agent.py")
            else:
                env, minutes, expected, agent = {}, args.minutes, None, args.agent
            row = play(game, agent, minutes, out_dir / f"{game}_r{rep}.json", env)
            row["repeat"], row["expected_raw"] = rep, expected
            rows.append(row)
            late = sum(n for k, n in (row.get("lag") or {}).items() if k != "1")
            score = "  none" if row.get("score") is None else f"{row['score']:.4f}"
            check = ""
            if expected is not None:
                check = "  matches" if row.get("raw_best") == expected else f"  DIFFERS (development machine: {expected})"
            print(f"{game:22s} rep {rep}  score {score}  raw {row.get('raw_best')!s:>8}  "
                  f"state {(row.get('reading') or {}).get('state')!s:9s} steps {row.get('steps')!s:>5} "
                  f"late replies {late:>4}{check}" + (f"  ERROR {row['error'][-200:]}" if row.get("error") else ""),
                  flush=True)

    per_game = {g: [r["score"] or 0.0 for r in rows if r["game"] == g] for g in games}
    means = {g: statistics.fmean(v) for g, v in per_game.items()}
    summary = {"games": games, "repeats": args.repeats, "minutes": args.minutes, "selftest": args.selftest,
               "per_game_mean": means, "mean": statistics.fmean(means.values()), "rows": rows}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print(f"\nmean over {len(games)} games: {summary['mean']:.4f}   (a game with no score counts 0)")
    print(f"results: {out_dir}")


if __name__ == "__main__":
    main()
