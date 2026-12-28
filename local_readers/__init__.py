"""Our own score readers for local runs.

The competition dataset ships none (gga/readers/__init__.py is an empty dict),
so local runs are unscored. These readers plug into the harness's own
mechanism (gga.state.Reader): each pins a bundle file by sha256 and appends
JavaScript that exposes globalThis.__ggaGroundTruthRead() -> {state, value}.
The harness then polls it every animation frame, keeps the run's best value
and normalizes it with games.json, exactly as the evaluation does.

These are OUR reconstructions from the game sources, not the organizers'
readers. Each docstring says what the value is and how sure we are.

Use through tools/play.py, which installs them (install()).
"""
from __future__ import annotations

import sys
import types

from gga.state import Hook, Reader, reader_js

# --------------------------------------------------------------------------- Off Line
# script.js is a classic script: `score`, `g` and the state functions play/end/reset are
# script-level bindings the appended code can see. The on-screen score is floor(score / 10);
# games.json reference 781 is in those units (score rises 6 per second on the line).
OFF_LINE = Reader(
    game="off_line",
    hooks=(Hook(
        path="Racing/off-line/web_build/src/js/script.js",
        sha256="9a5bdb2ef5087c8f4d6561299d996147952642ac4634053018e41733282cce30",
        append=reader_js("""
            if (typeof g === 'undefined' || !g || typeof score !== 'number') return {state:'loading', value:0};
            const shown = Math.floor(score / 10);
            if (g.state === play) return {state:'playing', value:shown};
            if (g.state === end) return {state:'terminal', value:shown};
            return {state:'menu', value:0};
        """),
    ),),
    note="value = the on-screen score, floor(score / 10)",
)

# --------------------------------------------------------------------------- Asteroid Capitalist
# The game state object `x` is private to the webpack bundle; one anchor exposes it.
# x.score is the dollars earned (reset to 0 when a new ship is built); x.world exists only
# while a run is in progress.
ASTEROID_CAPITALIST = Reader(
    game="asteroid_capitalist",
    hooks=(Hook(
        path="Action/asteroid-capitalist/web_build/dist/app.js",
        sha256="9e2953a511d63e12c5d0171b58750d8dce6f6f8660d184d558fbcfb80057fefb",
        replace=(("x.game=Et,x.app=Ct,", "x.game=Et,x.app=Ct,globalThis.__acState=x,"),),
        append=reader_js("""
            const x = globalThis.__acState;
            if (!x || !x.app) return {state:'loading', value:0};
            const dollars = Number(x.score) || 0;
            if (x.world) return {state:'playing', value:dollars};
            if (dollars > 0) return {state:'terminal', value:dollars};
            return {state:'menu', value:0};
        """),
    ),),
    note="value = dollars earned in the current run (x.score)",
)

# --------------------------------------------------------------------------- Blarglike
# GameMaker HTML5 export: `global` and `g_pBuiltIn` are page globals. The game itself keeps
# player_score = player_floor * player_nutrients (scr_update_player_score). Room 1 is the
# dungeon (room 0 the title); player_health 0 is the end of a run.
BLARGLIKE = Reader(
    game="blarglike",
    hooks=(Hook(
        path="Adventure/blarglike/web_build/html5game/Blarglike.js",
        sha256="99b7a2a6ed3fca7d63fd2b5b0fc235f1ffc8fa9362e118f80bc230706bd15a17",
        append=reader_js("""
            const G = globalThis.global, B = globalThis.g_pBuiltIn;
            if (!G || !B || G.gmlplayer_floor === undefined) return {state:'loading', value:0};
            let room;
            try { room = Number(B.get_current_room()); } catch (e) { return {state:'loading', value:0}; }
            const floor = Number(G.gmlplayer_floor), nutrients = Number(G.gmlplayer_nutrients);
            const details = {room, floor, nutrients, battery:Number(G.gmlplayer_health),
                             game_score:Number(G.gmlplayer_score), moves:Number(G.gmlplayer_moves)};
            if (room !== 1) return {state:'menu', value:0, details};
            const value = floor * nutrients;
            if (!Number.isFinite(value)) return {state:'unavailable', reason:'score is not a number'};
            return {state: details.battery <= 0 ? 'terminal' : 'playing', value, details};
        """),
    ),),
    note="value = floor number x nutrients, read from the game's own variables",
)

# --------------------------------------------------------------------------- Cavebots
# A Go/WebAssembly game (Ebitengine): its state is inside the WASM heap and nothing is exposed
# to the page, so this reader cannot read the game's own battle clock as the organizers' does.
# It times the battle from the picture instead: a battle is on while the resource bar (the
# dark strip along the bottom, RGB about 24,25,27) is drawn; menus and the Defeat/Victory
# screen are black there. Time is the page clock, which the harness runs in lockstep.
#   value = whole seconds of the longest single battle (the metric in games.json).
# The bar stays drawn for about 4 s after the Core is destroyed (an idle battle showed the bar
# for 94 s; the game's own Defeat screen said "Game duration 00:01:30"), so LINGER_S = 4 is
# taken off every reading. Expect an error of a second or two, and:
#   - a battle still running when the episode ends reads 4 s short (595 for a full 600 s);
#   - a won battle should count 600 and is not detected (it counts its real length);
#   - if the game can be paused with the bar still drawn, paused time is counted.
CAVEBOTS_JS = r"""
(() => {
  const getContext = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, attrs) {
    if (/^(webgl|webgl2|experimental-webgl)$/.test(type))
      attrs = Object.assign({}, attrs, {preserveDrawingBuffer: true});   // so the picture can be read back
    return getContext.call(this, type, attrs);
  };
  const probe = document.createElement('canvas');
  probe.width = 32; probe.height = 2;
  const ctx = getContext.call(probe, '2d', {willReadFrequently: true});
  const BAR = [24, 25, 27], TOL = 8, END_MS = 500, LINGER_S = 4;
  let start = null, last = null, best = 0, lastLen = 0, everBattle = false, sampledAt = -1, on = false;
  const battleNow = () => {
    const c = [...document.querySelectorAll('canvas')].find(k => k !== probe && k.width > 300);
    if (!c) return null;
    try {
      ctx.clearRect(0, 0, 32, 2);
      // two one-pixel rows of the bar, above and below its text, squeezed to 32 samples each
      ctx.drawImage(c, 0, Math.floor(c.height * 0.915), c.width, 1, 0, 0, 32, 1);
      ctx.drawImage(c, 0, Math.floor(c.height * 0.990), c.width, 1, 0, 1, 32, 1);
      const d = ctx.getImageData(0, 0, 32, 2).data;
      let hit = 0;
      for (let i = 0; i < d.length; i += 4)
        if (Math.abs(d[i] - BAR[0]) <= TOL && Math.abs(d[i + 1] - BAR[1]) <= TOL && Math.abs(d[i + 2] - BAR[2]) <= TOL) hit++;
      return hit >= 56;                       // 64 samples; a tooltip may cover a few
    } catch (e) { return null; }
  };
  globalThis.__ggaGroundTruthRead = () => {
    const now = performance.now();
    if (now !== sampledAt) {                  // one sample per page-clock instant
      sampledAt = now;
      const b = battleNow();
      if (b === null) return {state: 'loading', value: 0};
      if (b) {
        if (start === null) start = now;
        last = now; everBattle = true; on = true;
      } else if (start !== null && now - last >= END_MS) {
        lastLen = Math.max(0, Math.floor((last - start) / 1000 - LINGER_S)); best = Math.max(best, lastLen);
        start = null; on = false;
      }
    }
    const details = {battle: on, best_s: best, last_s: lastLen};
    if (start !== null) {
      const secs = Math.min(600, Math.max(0, Math.floor((last - start) / 1000 - LINGER_S)));
      return {state: 'playing', value: secs, details};
    }
    if (everBattle) return {state: 'terminal', value: Math.min(600, lastLen), details};
    return {state: 'menu', value: 0, details};
  };
})();
"""
CAVEBOTS = Reader(
    game="cavebots",
    hooks=(Hook(
        path="Strategy/cavebots/web_build/index.html",
        sha256="7988bc7e370b12973db3f32189d913614b046da7fd94c93d090fc46045d0f520",
        append="<script>" + CAVEBOTS_JS + "</script>",
    ),),
    pins=(("Strategy/cavebots/web_build/main.wasm",
           "f4b41f48dbe8b2b278db62e3baf2ef9cf39cf01282b35d2fddf9c1037243d21c"),),
    note="value = seconds of the longest battle, timed from the picture (approximate; see above)",
)

READERS = {r.game: r for r in (OFF_LINE, ASTEROID_CAPITALIST, BLARGLIKE, CAVEBOTS)}


def install(extra: dict | None = None) -> None:
    """Register these readers with the harness (call before any Game is built).

    The harness imports gga.readers.pause for a game that has a reader; that
    module is withheld too. Ours changes nothing: the reader is used as it is
    and no pause policy is injected.
    """
    import gga.readers as harness_readers

    if "gga.readers.pause" not in sys.modules:
        pause = types.ModuleType("gga.readers.pause")
        pause.without_pause = lambda reader: reader
        pause.pause_input_script = lambda game_id: None
        sys.modules["gga.readers.pause"] = pause
        harness_readers.pause = pause
    harness_readers.READERS.update(READERS)
    if extra:
        harness_readers.READERS.update(extra)

