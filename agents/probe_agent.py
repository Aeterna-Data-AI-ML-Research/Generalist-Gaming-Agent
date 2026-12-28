"""Probe agent for harness experiments (M0). Not a competition agent.

PROBE_MODE selects the experiment:

  script   (default) a fixed policy that depends only on obs.frame, answered at
           once. Two runs should then see identical pictures if the harness is
           deterministic.
  latency  as script, but each reply is delayed by a value cycling through
           PROBE_DELAYS_MS (comma separated), to map reply delay to the grid
           point the reply takes effect at.
  idle     opens the game, then replies skip forever.
  taps     one arrow-key tap every other turn (grid and turn-based games).
  fire     holds the left mouse button while sweeping the aim and strafing.
  sequence one open-loop program, then skip, then a replacing wait.

PROBE_OPEN picks the opening inputs, comma separated: key names, "click" (centre),
"click@x:y" or "wait@ms". Default "Space,Enter,click".
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gga.protocol import Action, Observation, ToolSpec  # noqa: E402
from gga_trace import Tracer  # noqa: E402

MODE = os.environ.get("PROBE_MODE", "script")
DELAYS = [int(x) for x in os.environ.get("PROBE_DELAYS_MS", "0,60,120,140,160,220,340,460").split(",")]
OPENING = [x for x in os.environ.get("PROBE_OPEN", "Space,Enter,click").split(",") if x]
ARROWS = ("ArrowLeft", "ArrowUp", "ArrowRight", "ArrowDown")


class Agent:
    def __init__(self) -> None:
        self.tracer = Tracer()
        self.last_elapsed = float("inf")
        self.turn = 0

    def _policy(self, obs: Observation) -> Action:
        w, h = obs.info["width"], obs.info["height"]
        if self.turn <= len(OPENING):
            opener = OPENING[self.turn - 1]
            if opener == "click":
                return Action("click", {"x": w // 2, "y": h // 2})
            if opener.startswith("click@"):          # click@x:y
                x, y = (int(v) for v in opener[6:].split(":"))
                return Action("click", {"x": x, "y": y})
            if opener.startswith("wait@"):           # wait@ms
                return Action("wait", {"duration_ms": int(opener[5:])})
            return Action("press_key", {"key": opener})
        if MODE == "idle":
            return Action("skip", {})
        if MODE == "taps":
            # one key tap every other turn (grid and turn-based games), the key by frame
            if self.turn % 2:
                return Action("skip", {})
            return Action("press_key", {"key": ARROWS[(obs.frame // 24) % 4], "hold_ms": 100})
        if MODE == "fire":
            # hold the left button, sweep the aim around the centre, strafe with the arrows
            import math
            a = obs.frame / 20 * 1.3
            x = int(w / 2 + 0.35 * w * math.cos(a))
            y = int(h / 2 + 0.35 * h * math.sin(a))
            return Action("sequence", {"steps": [{"keys": [ARROWS[(obs.frame // 30) % 4]], "buttons": ["left"],
                                                  "x": x, "y": y, "duration_ms": 0}]})
        if MODE == "sequence":
            # one open-loop program of 3-frame steps alternating two keys, then skip;
            # at turn +12 a `wait` replaces what is left of it
            k = self.turn - len(OPENING)
            if k == 1:
                steps = [{"keys": ["ArrowLeft" if i % 2 == 0 else "ArrowRight"], "duration_frames": 3}
                         for i in range(40)]
                return Action("sequence", {"steps": steps + [{"keys": [], "duration_frames": 0}]})
            if k == 12:
                return Action("wait", {"duration_ms": 200})
            return Action("skip", {})
        # depends on the episode frame only: hold one arrow for 2 s, then the next
        key = ARROWS[(obs.frame // 40) % 4]
        if key in obs.held.get("keys", []):
            return Action("skip", {})
        return Action("sequence", {"steps": [{"keys": [key], "duration_ms": 0}]})

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        t_in = time.monotonic()
        if obs.elapsed_s < self.last_elapsed or (
                obs.elapsed_s == self.last_elapsed and not obs.last_action):
            self.turn = 0
            self.tracer.new_game(obs.info)
        self.last_elapsed = obs.elapsed_s
        self.turn += 1
        action = self._policy(obs)
        delay_ms = 0
        if MODE == "latency" and self.turn > len(OPENING):
            delay_ms = DELAYS[(self.turn // 5) % len(DELAYS)]   # five replies per delay value
            time.sleep(delay_ms / 1000)
        self.tracer.record(obs, action, t_in, {"delay_ms": delay_ms})
        return action
