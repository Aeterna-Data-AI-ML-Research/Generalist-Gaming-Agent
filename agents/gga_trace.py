"""Per-step trace writer shared by our agents.

Set GGA_TRACE_DIR to enable. Each game of a run gets its own subfolder
(game_00, game_01, ...) holding steps.jsonl and frames/NNNNNN.jpg, where
NNNNNN is the episode frame the observation shows. GGA_TRACE_STRIDE=N keeps
the picture of every Nth step only (default 1); the JSON line is always kept.

All disk writes happen on a background thread: a write in step() once cost
up to 1 s on a slow volume, which moved the reply to a later grid point and
changed the game (measured in M0).
"""
from __future__ import annotations

import atexit
import hashlib
import json
import os
import queue
import threading
import time
from pathlib import Path


class Tracer:
    def __init__(self) -> None:
        root = os.environ.get("GGA_TRACE_DIR")
        self.root = Path(root) if root else None
        self.stride = max(1, int(os.environ.get("GGA_TRACE_STRIDE", "1")))
        self.game = -1
        self.step = 0
        self.dir: Path | None = None
        self._q: queue.Queue = queue.Queue()
        if self.on:
            threading.Thread(target=self._writer, name="tracer", daemon=True).start()
            atexit.register(self.flush)

    @property
    def on(self) -> bool:
        return self.root is not None

    def _writer(self) -> None:
        logs: dict[Path, object] = {}
        while True:
            kind, path, data = self._q.get()
            try:
                if kind == "mkdir":
                    path.mkdir(parents=True, exist_ok=True)
                elif kind == "bytes":
                    path.write_bytes(data)
                elif kind == "text":
                    path.write_text(data)
                elif kind == "line":
                    fh = logs.get(path)
                    if fh is None:
                        fh = logs[path] = path.open("a")
                    fh.write(data + "\n")
                    fh.flush()
            except OSError as exc:                 # tracing must never break a run
                print(f"tracer: {exc}", flush=True)
            finally:
                self._q.task_done()

    def flush(self, timeout_s: float = 30.0) -> None:
        end = time.monotonic() + timeout_s
        while self._q.unfinished_tasks and time.monotonic() < end:
            time.sleep(0.05)

    def new_game(self, info: dict) -> None:
        if not self.on:
            return
        self.game += 1
        self.step = 0
        self.dir = self.root / f"game_{self.game:02d}"
        self._q.put(("mkdir", self.dir / "frames", None))
        brief = {k: info.get(k) for k in ("game_id", "title", "genre", "description", "controls",
                                          "width", "height", "fps", "grid_frames")}
        self._q.put(("text", self.dir / "brief.json", json.dumps(brief, indent=1)))

    def record(self, obs, action, t_in: float, extra: dict | None = None) -> None:
        """One decision: what was seen, what was answered, how long it took."""
        if not self.on or self.dir is None:
            return
        self.step += 1
        picture = None
        if (self.step - 1) % self.stride == 0 and obs.frame is not None:
            picture = f"frames/{obs.frame:06d}.jpg"
            self._q.put(("bytes", self.dir / picture, obs.image))
        row = {
            "step": self.step,
            "frame": obs.frame,
            "elapsed_s": obs.elapsed_s,
            "remaining_s": obs.info.get("remaining_s"),
            "image": picture,
            "image_sha1": hashlib.sha1(obs.image).hexdigest()[:16],
            "image_bytes": len(obs.image),
            "n_frames": len(obs.frames),
            "n_history": len(obs.history),
            "held": obs.held,
            "program_left_s": obs.program_left_s,
            "last_action": obs.last_action,
            "tool": action.tool,
            "params": action.params,
            "think_s": round(time.monotonic() - t_in, 4),
            **(extra or {}),
        }
        self._q.put(("line", self.dir / "steps.jsonl", json.dumps(row)))
