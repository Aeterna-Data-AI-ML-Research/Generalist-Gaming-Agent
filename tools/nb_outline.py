"""Outline of a notebook: per cell its number, kind, size and first lines.

    python -I tools/nb_outline.py <notebook.ipynb> [lines per cell] [first cell] [last cell]
"""
import json
import sys

nb = json.load(open(sys.argv[1]))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
lo = int(sys.argv[3]) if len(sys.argv) > 3 else 0
hi = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
for i, c in enumerate(nb["cells"]):
    if not lo <= i <= hi:
        continue
    src = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
    lines = src.splitlines()
    print(f"--- [{i}] {c['cell_type']} {len(src)} chars, {len(lines)} lines")
    for line in lines[:n]:
        print("   ", line[:200])
