"""Contact sheet: a few frames from each trace folder, one row per trace."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

out, traces = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
W, PER = 420, 4
rows = []
for t in traces:
    frames = sorted((t / "frames").glob("[0-9]*.jpg"))
    pick = [frames[round(i * (len(frames) - 1) / (PER - 1))] for i in range(PER)]
    ims = []
    for p in pick:
        im = Image.open(p).convert("RGB")
        im = im.resize((W, round(im.height * W / im.width)))
        ImageDraw.Draw(im).text((6, 4), f"{t.parent.name} f{int(p.stem)}", fill=(255, 255, 0))
        ims.append(im)
    row = Image.new("RGB", (W * PER, max(i.height for i in ims)))
    for k, im in enumerate(ims):
        row.paste(im, (k * W, 0))
    rows.append(row)
sheet = Image.new("RGB", (W * PER, sum(r.height for r in rows)))
y = 0
for r in rows:
    sheet.paste(r, (0, y)); y += r.height
sheet.save(out, quality=80)
print(out, sheet.size)
