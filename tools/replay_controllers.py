"""Replay the controllers the coach wrote in traced runs on synthetic frames: which crash, are refused, or lose a key?

    PYTHONPATH=data/gga_dataset python tools/replay_controllers.py TRACE.json [TRACE.json ...] --switch CTL_LENIENT

Each controller is compiled and called by the built notebook's own code with the switch off and on. The frames hold
moving blobs in the colours the controller's source names, so its branches run; they are not a game, and the replay says
nothing about scores. The call-time limit is lifted: on a busy laptop it would measure the laptop.
"""
import argparse
import ast
import collections
import json
import os
import random
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NOTEBOOK = REPO / "notebooks" / "gga_submission" / "gga-submission.ipynb"


def load_engine(path=NOTEBOOK) -> dict:
    """The definitions of the agent cell, without running the notebook."""
    import builtins
    import dataclasses
    import math
    import sys
    import threading
    import time
    import types

    import numpy as np
    ns = dict(__name__="engine", _builtins=builtins, _math=math, math=math, _random=random, random=random, re=re, _re=re,
              time=time, _time=time, sys=sys, _sys=sys, collections=collections, _collections=collections, os=os,
              dataclasses=dataclasses, threading=threading, types=types, _ast=ast, np=np, _np=np, json=json)
    kinds = (ast.FunctionDef, ast.ClassDef, ast.Assign, ast.Import, ast.ImportFrom, ast.Try, ast.If)
    for cell in json.loads(Path(path).read_text())["cells"]:
        src = "".join(cell["source"])
        if cell["cell_type"] != "code" or "def parse_program(text)" not in src:
            continue
        for node in ast.parse(src).body:
            if isinstance(node, kinds):
                try:
                    exec(compile(ast.Module([node], []), "cell", "exec"), ns)
                except NameError:                # needs the model server: not used here
                    pass
    ns["CTL_SLOW_S"] = 60.0
    return ns


def frames(src: str, rng: random.Random, n: int = 14) -> list:
    import numpy as np
    found = re.findall(r"\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", src)[:8]
    colours = [tuple(min(255, int(c)) for c in m) for m in found] or [(250, 60, 60), (60, 250, 60)]
    objs = [[c, rng.uniform(10, 180), rng.uniform(10, 140), rng.uniform(-6, 6), rng.uniform(-6, 6), rng.randint(3, 9)]
            for c in colours for _ in range(2)]
    out = []
    for _ in range(n):
        f = np.full((150, 200, 3), 20, np.int16)
        for o in objs:
            o[1], o[2] = (o[1] + o[3]) % 185, (o[2] + o[4]) % 140
            f[int(o[2]):int(o[2]) + o[5], int(o[1]):int(o[1]) + o[5]] = o[0]
        out.append(f)
    return out


def lost_keys(ns: dict, line: str) -> list:
    """Key names in a command line that the parser dropped."""
    ops, lost = ns["parse_program"](line), []
    held = {k for o in ops for k in o.get("keys") or []}
    for part in re.split(r"[;|]", line):
        words = part.split()
        if len(words) < 2 or words[0].lower() not in ("hold", "tap", "keys", "press", "key"):
            continue
        for key in (k for w in words[1:] if not re.fullmatch(r"-?[\d.]+", w) for k in w.split("+")):
            split = re.fullmatch(r"(?i)[wasd]{2,4}", key) and set(key.lower()) <= held
            if key and not split and key.lower() not in ("mouse", "left", "right", "lmb", "rmb") and not ns["norm_key"](key):
                lost.append(key)
    return lost


def replay(ns: dict, i: int, src: str) -> dict:
    rng = random.Random(i)
    random.seed(i)
    fn, err = ns["ctl_compile"](src)
    row = {"refused": err, "errors": [], "commands": [], "lost": []}
    for _ in range(2 if fn else 0):
        ctl, prev = ns["Controller"](fn, src, 0.0), None
        for k, frame in enumerate(frames(src, rng)):
            line, why = ctl.call(frame, prev, 0.2 * k, None)
            prev = frame
            if why:
                row["errors"].append(why)
            elif line and not line.upper().startswith("DONE"):
                row["commands"].append(line)
                row["lost"] += lost_keys(ns, line)
    return row


def _shard(job):
    items, switch, notebook = job
    ns, out = load_engine(notebook), []
    for i, src in items:
        pair = []
        for value in (False, True):
            if switch not in ns:
                raise SystemExit(f"{switch}: no such switch in the notebook")
            ns[switch] = value
            pair.append(replay(ns, i, src))
        out.append((i, pair))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--switch", required=True)
    ap.add_argument("--notebook", default=str(NOTEBOOK))
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    codes = {}
    for path in args.traces:
        for play in json.loads(Path(path).read_text()):
            for event in play.get("ctl_events") or []:
                head, _, src = event.partition("\n")
                if src and head.startswith(("start", "reject")):
                    codes.setdefault((play["game"], src, head.split()[0]), None)
    keys = list(codes)
    items = [(i, k[1]) for i, k in enumerate(keys)]
    with ProcessPoolExecutor(args.jobs) as pool:
        done = dict(x for part in pool.map(_shard, [(items[j::args.jobs], args.switch, args.notebook) for j in range(args.jobs)])
                    for x in part)
    def bad(r):
        return bool(r["refused"] or r["errors"] or r["lost"])
    print(f"{len(keys)} distinct controllers; {args.switch} off / on")
    for kind in ("start", "reject"):
        rows = [done[i] for i, k in enumerate(keys) if k[2] == kind]
        print(f"  {kind:6s} {len(rows):4d}  refused, crashing or losing a key: {sum(bad(a) for a, _ in rows)} / {sum(bad(b) for _, b in rows)}")
    fine = [p for p in done.values() if not bad(p[0])]
    print(f"  had no problem before: {len(fine)}; commands changed by the switch: {sum(a['commands'] != b['commands'] or bad(b) for a, b in fine)}")
    left = collections.Counter((b["refused"] or (b["errors"] or b["lost"])[0])[:80] for _, b in done.values() if bad(b))
    print("  left with the switch on:", dict(left))


if __name__ == "__main__":
    main()
