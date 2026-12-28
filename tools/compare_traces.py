"""Compare two traces of the same game: same pictures at the same frames?"""
import json
import statistics
import sys
from pathlib import Path


def load(p):
    return [json.loads(line) for line in (Path(p) / "steps.jsonl").read_text().splitlines()]

a, b = load(sys.argv[1]), load(sys.argv[2])
for name, t in (("A", a), ("B", b)):
    think = [r["think_s"] for r in t]
    lags = [t[i + 1]["frame"] - t[i]["frame"] for i in range(len(t) - 1)]
    hist = {}
    for d in lags:
        hist[d] = hist.get(d, 0) + 1
    wall = [r["last_action"].get("wall_latency_s") for r in t if r["last_action"].get("wall_latency_s") is not None]
    print(f"{name}: {len(t)} steps, think median {statistics.median(think)*1000:.1f} ms max {max(think)*1000:.1f} ms; "
          f"wall latency median {statistics.median(wall)*1000:.1f} ms max {max(wall)*1000:.1f} ms; frame gaps {dict(sorted(hist.items()))}")
fa = {r["frame"]: r for r in a}
fb = {r["frame"]: r for r in b}
common = sorted(set(fa) & set(fb))
same = [f for f in common if fa[f]["image_sha1"] == fb[f]["image_sha1"]]
first_diff = next((f for f in common if fa[f]["image_sha1"] != fb[f]["image_sha1"]), None)
print(f"common frames {len(common)}, identical pictures {len(same)}, first differing frame {first_diff}")
# where do the action streams first differ?
for i, (x, y) in enumerate(zip(a, b)):
    if (x["frame"], x["tool"], x["params"]) != (y["frame"], y["tool"], y["params"]):
        print(f"action streams first differ at step {i+1}: A frame {x['frame']} {x['tool']} vs B frame {y['frame']} {y['tool']}")
        break
else:
    print("action streams identical over the common length")
