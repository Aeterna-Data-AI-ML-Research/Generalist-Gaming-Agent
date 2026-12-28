"""Show matches of a regex in a (minified) file with N characters of context."""
import re
import sys

pat, path = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 120
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 40
text = open(path, encoding="utf-8", errors="replace").read()
hits = list(re.finditer(pat, text))
print(f"{len(hits)} matches of {pat!r} in {len(text)} chars")
last = -10**9
shown = 0
for m in hits:
    if m.start() - last < width:      # skip matches inside the previous window
        continue
    last = m.start()
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    print(f"@{m.start()}: ...{text[a:b]!r}...")
    shown += 1
    if shown >= limit:
        break
