"""Compare scored runs: per-game spread within each run, and a fixed rule for calling two runs different.

Input files are the ``local_scores.json`` a notebook's scoring section writes (a list of rows with
``agent_kind``, ``game``, ``repeat`` and ``score``), or the JSON files ``tools/play.py --out`` writes.

    python tools/compare_runs.py base=runs/kaggle/a/local_scores.json cand=runs/kaggle/b/local_scores.json
    python tools/compare_runs.py base=... cand=... --agent model --markdown

The rule (written down before the first comparison, see docs/RESEARCH_LOG.md):

* one game: the runs differ only if their ranges over the repeats do not overlap;
* the mean over games: the runs differ only if the gap is larger than twice the pooled standard
  deviation of the per-pass means.

Anything else is reported as "no evidence of a difference". A game with no score counts 0, as in the evaluation.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path


def load(path: str | Path, agent: str | None = None) -> list[dict]:
    """Rows of one run, optionally only those played by ``agent`` (the ``agent_kind`` column).

    ``path#arm`` keeps only the rows of one arm of an A/B run (the ``arm`` column).
    """
    path, _, arm = str(path).partition("#")
    data = json.loads(Path(path).read_text())
    rows = data if isinstance(data, list) else [data]
    if agent is not None:
        rows = [r for r in rows if r.get("agent_kind", agent) == agent]
    if arm:
        rows = [r for r in rows if r.get("arm") == arm]
    return [{"game": r["game"], "repeat": int(r.get("repeat", 0)), "score": float(r.get("score") or 0.0)}
            for r in rows]


def summarise(rows: list[dict]) -> dict:
    """Per-game statistics and the mean over games of each pass."""
    games: dict[str, list[float]] = {}
    passes: dict[int, list[float]] = {}
    for r in rows:
        games.setdefault(r["game"], []).append(r["score"])
        passes.setdefault(r["repeat"], []).append(r["score"])
    n_games = len(games)
    # a pass that stopped early would have a mean over fewer games: leave it out of the pass statistics
    pass_means = [statistics.fmean(v) for _, v in sorted(passes.items()) if len(v) == n_games]
    return {
        "games": {g: {"n": len(v), "mean": statistics.fmean(v), "min": min(v), "max": max(v),
                      "sd": statistics.stdev(v) if len(v) > 1 else None} for g, v in games.items()},
        "pass_means": pass_means,
        "mean": statistics.fmean(pass_means) if pass_means else None,
        "sd": statistics.stdev(pass_means) if len(pass_means) > 1 else None,
    }


def compare(a: dict, b: dict) -> dict:
    """Apply the rule to two summaries. ``verdict`` values: "b higher", "b lower", "no evidence"."""
    out: dict = {"games": {}}
    for game in a["games"]:
        if game not in b["games"]:
            continue
        ga, gb = a["games"][game], b["games"][game]
        if min(ga["n"], gb["n"]) < 2:
            verdict = "too few repeats"
        elif gb["min"] > ga["max"]:
            verdict = "b higher"
        elif gb["max"] < ga["min"]:
            verdict = "b lower"
        else:
            verdict = "no evidence"
        out["games"][game] = {"gap": gb["mean"] - ga["mean"], "verdict": verdict}
    na, nb = len(a["pass_means"]), len(b["pass_means"])
    if min(na, nb) < 2:
        out.update(gap=None if not (na and nb) else b["mean"] - a["mean"], pooled_sd=None, verdict="too few repeats")
        return out
    pooled = (((na - 1) * a["sd"] ** 2 + (nb - 1) * b["sd"] ** 2) / (na + nb - 2)) ** 0.5
    gap = b["mean"] - a["mean"]
    verdict = "no evidence" if abs(gap) <= 2 * pooled else ("b higher" if gap > 0 else "b lower")
    out.update(gap=gap, pooled_sd=pooled, verdict=verdict)
    return out


def _fmt(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def report(named: dict[str, dict], markdown: bool = False) -> str:
    names = list(named)
    games = list(next(iter(named.values()))["games"])
    lines = []
    head = ["game"] + [f"{n} mean (min to max, n)" for n in names]
    rows = [[g] + [(lambda s: f"{s['mean']:.3f} ({s['min']:.3f} to {s['max']:.3f}, {s['n']})")(named[n]["games"][g])
                   if g in named[n]["games"] else "n/a" for n in names] for g in games]
    rows.append(["mean over games, per pass"] +
                [f"{_fmt(named[n]['mean'])} (sd {_fmt(named[n]['sd'])}; "
                 f"{', '.join(f'{m:.3f}' for m in named[n]['pass_means'])})" for n in names])
    if markdown:
        lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        lines += ["| " + " | ".join(r) + " |" for r in rows]
    else:
        width = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
        lines += ["  ".join(c.ljust(w) for c, w in zip(r, width, strict=True)) for r in [head] + rows]
    base = names[0]
    for other in names[1:]:
        c = compare(named[base], named[other])
        lines.append("")
        lines.append(f"{other} against {base} (b = {other}): mean gap {_fmt(c['gap'])}, "
                     f"pooled sd {_fmt(c['pooled_sd'])}: {c['verdict']}")
        for g, v in c["games"].items():
            lines.append(f"  {g}: gap {v['gap']:+.3f}: {v['verdict']}")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", metavar="NAME=PATH", help="the first run is the baseline; PATH#arm picks one arm of an A/B run")
    ap.add_argument("--agent", default=None, help='only rows played by this agent kind, e.g. "model"')
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args()
    named = {}
    for item in args.runs:
        name, sep, path = item.partition("=")
        if not sep:
            sys.exit(f"{item!r}: write NAME=PATH")
        rows = load(path, args.agent)
        if not rows:
            sys.exit(f"{path}: no rows" + (f" for agent {args.agent!r}" if args.agent else ""))
        named[name] = summarise(rows)
    print(report(named, args.markdown))


if __name__ == "__main__":
    main()
