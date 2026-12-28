"""Reply delay -> grid points until the reply took effect (from a latency-mode trace)."""
import collections
import json
import sys
from pathlib import Path

rows = [json.loads(line) for line in (Path(sys.argv[1]) / "steps.jsonl").read_text().splitlines()]
table = collections.defaultdict(list)
for cur, nxt in zip(rows, rows[1:]):
    la = nxt["last_action"]
    if la.get("wall_latency_s") is None:
        continue
    table[cur["delay_ms"]].append((nxt["frame"] - cur["frame"], la["wall_latency_s"], la["received_frame"] - cur["frame"], la["run_frame"] - cur["frame"]))
print("delay_ms  n  frames_to_effect(hist)   wall_latency_ms(med)  received-obs frames(hist)  run-obs frames(hist)")


def hist(values, i):
    return dict(sorted(collections.Counter(x[i] for x in values).items()))


for d in sorted(table):
    v = table[d]
    lat = sorted(x[1] for x in v)[len(v) // 2] * 1000
    print(f"{d:7d} {len(v):3d}  {hist(v, 0)}   {lat:6.0f}   {hist(v, 2)}   {hist(v, 3)}")
