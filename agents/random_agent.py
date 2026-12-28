"""Random-input baseline. Not a competition agent: it is the zero point for judging a real one.

It looks at nothing. Every decision it draws one input at random from a generic set (hold a
movement key, tap an action key, click or hold the mouse somewhere, do nothing), so whatever it
scores is what a game gives away for free: the luck of an opening, and restarts it stumbles into.
A model agent has to beat this by more than the run-to-run noise before its score means anything.

RANDOM_SEED (default 0) seeds the draw; the game index is mixed in so every game of a pass
gets its own stream.
"""
from __future__ import annotations

import os
import random

from gga.protocol import Action, Observation, ToolSpec

SEED = int(os.environ.get("RANDOM_SEED", "0"))
MOVE = ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "a", "d", "w", "s")
TAP = ("Space", "Enter", "z", "x", "e")


class Agent:
    def __init__(self) -> None:
        self.games = -1
        self.last_elapsed = float("inf")
        self.rng = random.Random(SEED)

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        if obs.elapsed_s < self.last_elapsed or (obs.elapsed_s == self.last_elapsed and not obs.last_action):
            self.games += 1
            self.rng = random.Random(SEED * 1000 + self.games)
        self.last_elapsed = obs.elapsed_s
        w, h = obs.info["width"], obs.info["height"]
        r = self.rng
        x, y = r.randrange(w), r.randrange(h)
        kind = r.random()
        if kind < 0.40:        # hold one or two movement keys for 0.2 to 1 s
            keys = r.sample(MOVE, r.choice((1, 1, 2)))
            return Action("sequence", {"steps": [{"keys": keys, "duration_ms": r.choice((200, 400, 600, 1000))},
                                                 {"keys": [], "duration_frames": 0}]})
        if kind < 0.60:        # tap an action key
            return Action("press_key", {"key": r.choice(TAP)})
        if kind < 0.80:        # click somewhere
            return Action("click", {"x": x, "y": y})
        if kind < 0.92:        # hold the left button there while moving
            return Action("sequence", {"steps": [{"keys": [r.choice(MOVE)], "buttons": ["left"], "x": x, "y": y,
                                                  "duration_ms": r.choice((200, 600))},
                                                 {"keys": [], "duration_frames": 0}]})
        return Action("skip", {})
