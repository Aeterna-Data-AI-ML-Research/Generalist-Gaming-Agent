"""Build viewer.html inside a trace folder (one game: steps.jsonl + frames/).

    python tools/make_viewer.py runs/<run>/game_00

Open the result in a browser: scrub or play through the decisions and see, for
each one, the frame the agent saw, what it answered, how long it thought and
which grid point the reply reached.
"""
import json
import sys
from pathlib import Path

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>__TITLE__</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root { color-scheme: light dark; --bg:#fafafa; --fg:#1a1a1a; --mute:#666; --line:#d0d0d0; --panel:#fff;
          --ok:#2e7d32; --late:#e08a00; --bad:#c62828; --skip:#9aa0a6; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#151515; --fg:#eaeaea; --mute:#9a9a9a; --line:#3a3a3a; --panel:#1f1f1f; } }
  * { box-sizing: border-box; }
  body { margin:0; font:14px/1.45 system-ui, sans-serif; background:var(--bg); color:var(--fg); }
  header { padding:12px 16px; border-bottom:1px solid var(--line); }
  header h1 { font-size:16px; margin:0 0 4px; }
  header p { margin:0; color:var(--mute); max-width:110ch; }
  main { display:grid; grid-template-columns:minmax(0,1fr) 380px; gap:16px; padding:16px; }
  @media (max-width: 900px) { main { grid-template-columns:1fr; } }
  #shot { width:100%; height:auto; background:#000; border:1px solid var(--line); display:block; }
  .bar { display:flex; gap:8px; align-items:center; margin:10px 0; flex-wrap:wrap; }
  button { font:inherit; padding:4px 12px; border:1px solid var(--line); background:var(--panel);
           color:var(--fg); border-radius:6px; cursor:pointer; }
  input[type=range] { flex:1; min-width:200px; }
  canvas { width:100%; height:44px; border:1px solid var(--line); background:var(--panel); cursor:pointer; display:block; }
  .legend { color:var(--mute); font-size:12px; margin-top:4px; }
  .legend i { display:inline-block; width:10px; height:10px; margin:0 4px 0 10px; vertical-align:-1px; }
  aside { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px; align-self:start; }
  aside h2 { font-size:13px; margin:12px 0 4px; color:var(--mute); text-transform:uppercase; letter-spacing:.04em; }
  aside h2:first-child { margin-top:0; }
  dl { display:grid; grid-template-columns:auto 1fr; gap:2px 12px; margin:0; }
  dt { color:var(--mute); } dd { margin:0; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
  pre { margin:0; white-space:pre-wrap; overflow-wrap:anywhere; font:12px/1.4 ui-monospace, monospace; max-height:220px; overflow:auto; }
  .ok { color:var(--ok); } .late { color:var(--late); } .bad { color:var(--bad); }
</style></head><body>
<header><h1>__TITLE__</h1><p id="brief"></p></header>
<main>
  <section>
    <img id="shot" alt="Frame the agent saw at this decision">
    <div class="bar">
      <button id="prev" aria-label="Previous decision">&#9664;</button>
      <button id="play">Play</button>
      <button id="next" aria-label="Next decision">&#9654;</button>
      <input id="scrub" type="range" min="0" value="0" aria-label="Decision">
      <span id="pos"></span>
    </div>
    <canvas id="timeline" height="44"></canvas>
    <div class="legend">Timeline, one bar per decision:
      <i style="background:var(--ok)"></i>reply reached the next grid point
      <i style="background:var(--late)"></i>reached a later one
      <i style="background:var(--bad)"></i>refused or lost
      <i style="background:var(--skip)"></i>skip</div>
  </section>
  <aside>
    <h2>Seen</h2><dl id="seen"></dl>
    <h2>Answered</h2><dl id="act"></dl><pre id="params"></pre>
    <h2>How the previous reply went</h2><pre id="last"></pre>
    <h2>Agent notes</h2><pre id="notes"></pre>
  </aside>
</main>
<script>
const STEPS = __STEPS__, BRIEF = __BRIEF__;
const $ = id => document.getElementById(id);
$('brief').textContent = [BRIEF.description, BRIEF.controls].filter(Boolean).join(' — ');
const grid = BRIEF.grid_frames || 4, fps = BRIEF.fps || 20;
// frames until each reply took effect, read from the next step's observation
STEPS.forEach((s, i) => { const n = STEPS[i + 1]; s.gap = n ? n.frame - s.frame : null;
                          s.verdict = n ? n.last_action : null; });
let cur = 0, timer = null, lastImage = null;
const scrub = $('scrub'); scrub.max = STEPS.length - 1;
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
function colour(s) {
  if (s.verdict && s.verdict.ok === false) return css('--bad');
  if (s.verdict && s.verdict.dropped) return css('--bad');
  if (s.gap !== null && s.gap > grid) return css('--late');
  if (s.tool === 'skip') return css('--skip');
  return css('--ok');
}
function drawTimeline() {
  const c = $('timeline'), w = c.width = c.clientWidth * devicePixelRatio, h = c.height = 44 * devicePixelRatio;
  const g = c.getContext('2d'); g.clearRect(0, 0, w, h);
  const last = STEPS[STEPS.length - 1].frame || 1;
  STEPS.forEach((s, i) => { g.fillStyle = colour(s);
    const x = s.frame / last * w, bw = Math.max(1, (s.gap || grid) / last * w);
    const tall = s.gap !== null && s.gap > grid ? Math.min(1, s.gap / (grid * 6)) : 0.35;
    g.fillRect(x, h - h * Math.max(0.35, tall), bw, h * Math.max(0.35, tall)); });
  g.fillStyle = css('--fg'); g.fillRect(STEPS[cur].frame / last * w - 1, 0, 2, h);
}
function row(dl, pairs) { dl.innerHTML = ''; for (const [k, v, cls] of pairs) {
  const dt = document.createElement('dt'), dd = document.createElement('dd');
  dt.textContent = k; dd.textContent = v; if (cls) dd.className = cls; dl.append(dt, dd); } }
function show(i) {
  cur = Math.max(0, Math.min(STEPS.length - 1, i)); const s = STEPS[cur];
  for (let j = cur; j >= 0; j--) if (STEPS[j].image) { if (STEPS[j].image !== lastImage) { $('shot').src = lastImage = STEPS[j].image; } break; }
  scrub.value = cur; $('pos').textContent = `${cur + 1} / ${STEPS.length}`;
  row($('seen'), [['frame', s.frame], ['game time', s.elapsed_s.toFixed(2) + ' s'],
    ['remaining', s.remaining_s == null ? '-' : s.remaining_s.toFixed(1) + ' s'],
    ['held', JSON.stringify(s.held.keys.concat(s.held.buttons))], ['pointer', JSON.stringify(s.held.pointer)],
    ['program left', s.program_left_s + ' s']]);
  const late = s.gap !== null && s.gap > grid;
  row($('act'), [['tool', s.tool], ['think time', (s.think_s * 1000).toFixed(1) + ' ms'],
    ['took effect', s.gap === null ? '-' : `${s.gap} frames later (${s.gap / fps * 1000} ms)`, late ? 'late' : 'ok'],
    ['verdict', s.verdict ? (s.verdict.ok ? 'accepted' : 'refused: ' + s.verdict.error) : '-', s.verdict && !s.verdict.ok ? 'bad' : '']]);
  $('params').textContent = JSON.stringify(s.params);
  $('last').textContent = JSON.stringify(s.last_action, null, 1);
  const known = new Set(['step','frame','elapsed_s','remaining_s','image','image_sha1','image_bytes','n_frames','n_history',
    'held','program_left_s','last_action','tool','params','think_s','gap','verdict']);
  const notes = Object.fromEntries(Object.entries(s).filter(([k]) => !known.has(k)));
  $('notes').textContent = Object.keys(notes).length ? JSON.stringify(notes, null, 1) : '-';
  drawTimeline();
}
function play(on) { clearInterval(timer); timer = null; $('play').textContent = on ? 'Pause' : 'Play';
  if (on) timer = setInterval(() => { if (cur >= STEPS.length - 1) play(false); else show(cur + 1); }, 1000 * grid / fps); }
$('prev').onclick = () => show(cur - 1); $('next').onclick = () => show(cur + 1);
$('play').onclick = () => play(!timer); scrub.oninput = () => show(+scrub.value);
$('timeline').onclick = e => { const f = e.offsetX / e.target.clientWidth * STEPS[STEPS.length - 1].frame;
  let best = 0; STEPS.forEach((s, i) => { if (Math.abs(s.frame - f) < Math.abs(STEPS[best].frame - f)) best = i; }); show(best); };
document.onkeydown = e => { if (e.key === 'ArrowLeft') show(cur - 1); if (e.key === 'ArrowRight') show(cur + 1);
  if (e.key === ' ') { e.preventDefault(); play(!timer); } };
addEventListener('resize', drawTimeline); show(0);
</script></body></html>
"""


def main() -> None:
    trace = Path(sys.argv[1])
    steps = [json.loads(line) for line in (trace / "steps.jsonl").read_text().splitlines() if line.strip()]
    brief_file = trace / "brief.json"
    brief = json.loads(brief_file.read_text()) if brief_file.exists() else {}
    title = f"Trace: {brief.get('title') or brief.get('game_id') or 'hidden game'} ({trace.parent.name}/{trace.name})"
    page = (PAGE.replace("__TITLE__", title)
            .replace("__STEPS__", json.dumps(steps).replace("</", "<\\/"))
            .replace("__BRIEF__", json.dumps(brief).replace("</", "<\\/")))
    out = trace / "viewer.html"
    out.write_text(page)
    print(out)


if __name__ == "__main__":
    main()
