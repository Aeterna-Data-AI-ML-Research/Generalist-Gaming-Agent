"""Changes to the base agent taken from other public notebooks ("levers"), as text edits.

Each lever is a list of (old, new) pairs. `old` must occur exactly once in the base notebook's
code cells; the builder stops otherwise, so a changed base cannot be patched silently. Every
lever adds a module-level switch (True in the built notebook) and, with that switch set to
False, leaves the base's behaviour as it was: the original expression stays in the code.

The code inside each lever is its author's, taken from their public notebook (Apache 2.0) and
credited in `tools/credits.json`. What is ours is the switch around it and this packaging.

None of these has evidence behind it that is larger than submission noise. See
docs/PUBLIC_NOTEBOOKS.md for what each author reports and docs/RESEARCH_LOG.md for what we
measured.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# every lever's switches go under this base line, in the agent cell
_SWITCH_ANCHOR = ("UPSCALE_TO = 448         # a game area smaller than this (long side) is enlarged by an "
                  "integer factor (<= 3)\n")


@dataclass(frozen=True)
class Lever:
    name: str
    switch: str                    # the module-level constant that turns it off
    who: str
    source: str
    summary: str
    edits: list = field(default_factory=list)


def _switches(text: str) -> tuple[str, str]:
    return (_SWITCH_ANCHOR, _SWITCH_ANCHOR + text)


QUIET_TAIL = Lever(
    name="quiet_tail",
    switch="QUIET_TAIL",
    who="dennis6886",
    source="https://www.kaggle.com/code/dennis6886/gga-agent-qwen-actor-and-background-coach",
    summary="Turn mode: ask the coach for the next move 0.45 s sooner when the board shows only weak motion.",
    edits=[
        _switches(
            "\n# ---- lever: quiet tail (dennis6886) --------------------------------------------------------------------\n"
            "QUIET_TAIL = True         # turns mode: bring the next coach request forward during sustained weak motion\n"
            "QUIET_TAIL_N = 4          # ... after this many decision points in a row below TURN_LIVE_EPS\n"
            "QUIET_TAIL_AFTER_S = 2.55 # ... and at least this long after the move has played (the limit stays 3.0 s)\n"),
        ("        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n",
         "        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n"
         "        self.quiet_tail = 0\n"),
        ("            need_plan = (self.turn_ops is None and self.turn_until is not None and el >= self.turn_until\n"
         "                         and (self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S))\n",
         "            need_plan = self._turn_due(el, active, refused) if QUIET_TAIL else (\n"
         "                self.turn_ops is None and self.turn_until is not None and el >= self.turn_until\n"
         "                and (self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S))\n"),
        ("                self.turn_moves += 1\n"
         "                act = self._send(ops, W, H, el, skey)\n",
         "                self.turn_moves += 1\n"
         "                self.quiet_tail = 0\n"
         "                act = self._send(ops, W, H, el, skey)\n"),
        ("    def _turn_advice(self, fields):\n",
         "    def _turn_due(self, el, active, refused):\n"
         '        """Bring the next coach request forward only during sustained weak motion."""\n'
         "        if self.turn_ops is not None or self.turn_until is None or el < self.turn_until:\n"
         "            self.quiet_tail = 0\n"
         "            return False\n"
         "        if self.turn_still >= 3 or el >= self.turn_until + TURN_SETTLE_MAX_S:\n"
         "            return True\n"
         "        if refused or active >= TURN_LIVE_EPS:\n"
         "            self.quiet_tail = 0\n"
         "        else:\n"
         "            self.quiet_tail += 1\n"
         "        return self.quiet_tail >= QUIET_TAIL_N and el >= self.turn_until + QUIET_TAIL_AFTER_S\n"
         "\n"
         "    def _turn_advice(self, fields):\n"),
    ],
)

COVER = Lever(
    name="cover",
    switch="COVER",
    who="shaoyuantang",
    source="https://www.kaggle.com/code/shaoyuantang/gga-baseline-v1",
    summary="Real-time play: a short timed hold of one key at the end of the actor's program keeps going "
            "until the next reply lands, instead of leaving the game idle while the model thinks.",
    edits=[
        _switches(
            "\n# ---- lever: cover (shaoyuantang) ----------------------------------------------------------------------\n"
            "COVER = True             # stretch a short timed tail-hold into an open-ended trail (see Compiler.sequence)\n"
            "COVER_MIN_MS = 600       # a program shorter than this leaves dead time while the model thinks\n"),
        ("    def __init__(self, W, H, table, pointer, box=None):\n"
         "        self.W, self.H, self.t = W, H, table\n",
         "    def __init__(self, W, H, table, pointer, box=None, cover=False, cover_min_ms=600):\n"
         "        self.W, self.H, self.t = W, H, table\n"
         "        self.cover, self.cover_min_ms = cover, cover_min_ms\n"),
        ("                ms = o['ms'] if o['ms'] is not None else (TRAIL_HOLD_MS if last else 300)\n"
         "                if last and o['ms'] is None:\n"
         "                    open_ms = ms                  # runs until the next reply: not part of the committed time\n",
         "                if last and o['ms'] is None:\n"
         "                    ms = TRAIL_HOLD_MS\n"
         "                    open_ms = ms                  # runs until the next reply: not part of the committed time\n"
         "                elif last and self.cover and o['ms'] is not None and len(o['keys']) == 1:\n"
         "                    # a short timed tail-hold leaves dead time before the next reply lands. Stretch it into\n"
         "                    # an open-ended trail (single key only) so it keeps driving the game while the model\n"
         "                    # thinks; the next reply cuts it, or BIG_CHANGE replans.\n"
         "                    ms = max(o['ms'], self.cover_min_ms)\n"
         "                    open_ms = ms\n"
         "                else:\n"
         "                    ms = o['ms'] if o['ms'] is not None else 300\n"),
        ("        comp = Compiler(W, H, self.table, self.pointer, self.box)\n"
         "        action = comp.compile(ops, self.use_sequence)\n",
         "        comp = Compiler(W, H, self.table, self.pointer, self.box,\n"
         "                        cover=COVER and not self.turn_hold, cover_min_ms=COVER_MIN_MS)\n"
         "        action = comp.compile(ops, self.use_sequence)\n"),
    ],
)

_MOTION_CLASSES = '''

# ---- lever: motion cues for the actor (ozertuu, after an idea of shaoyuantang's) ------------------------
class HistoryAgent(QwenAgent):
    """Build all reference images using the CURRENT game-area crop. Always anchor on NOW."""
    def _new_game(self):
        if getattr(self, 'motion_counts', None):       # added by us: a record of how often the cue was used
            print('motion cues in the game just ended:', self.motion_counts, flush=True)
        super()._new_game()
        self.motion_counts = {}

    def _mark(self, reason):
        self.motion_counts[reason] = self.motion_counts.get(reason,0)+1

    def _small_view(self, frame, side):
        im = frame.crop(self.fbox) if self.fbox else frame.copy()
        im.thumbnail((side,side), Image.BILINEAR)
        return im

    def _prior_view(self, data, shape, side):
        with Image.open(io.BytesIO(data)) as im:
            if im.size!=shape:
                raise ValueError('viewport changed')
            return self._small_view(im.convert('RGB'),side)

    def _actor_input(self, frame, current, recent, obs, prompt):
        self._mark('actor')
        try:
            prefix, note = self._motion_context(frame, recent, obs)
            if prefix:
                self._mark('extra')
                self._mark('pair' if len(prefix)==1 else 'triple')
                return prefix+[current], prompt.replace('The screenshot is NOW. Your commands:',
                    note+' LAST is NOW with the magenta grid. Aim using only NOW. Your commands:')
        except (OSError, SyntaxError, ValueError, TypeError, IndexError, OverflowError):
            self._mark('bad_frame')
        return [current],prompt

    def _window(self, recent, obs):
        # Timestamped frames end with the current JPEG. Some episodes omit frames.
        t = float(obs.elapsed_s)
        past = {}
        for item in recent:
            if isinstance(item,(list,tuple)) and len(item)>=2 and isinstance(item[0],(float,int)):
                raw=_jpeg_of(item)
                age=round(1000*(t-float(item[0])))
                if 0<age<=205 and raw:
                    past[age]=raw
        return sorted(past.items())

class MotionAgent(HistoryAgent):
    """Measure change on three consecutive time samples; the separate NOW frame is untouched."""
    @staticmethod
    def _trail(a,b,c):
        # Early and late changes refer to disjoint time intervals, not object identities.
        early=np.max(np.abs(a-b),axis=2)>32
        late=np.max(np.abs(b-c),axis=2)>32
        old=early & ~late
        new=late & ~early
        min_pixels=max(5,int(.00012*old.size))
        if min(old.sum(),new.sum()) < min_pixels or (early | late).mean()>.26:
            return None
        canvas=np.full(c.shape,23,dtype=np.uint8)
        canvas[old]=(255,157,42)
        canvas[early & late]=(182,182,182)
        canvas[new]=(36,211,255)
        return Image.fromarray(canvas)

    def _motion_context(self, frame, recent, obs):
        # No previous game, reload, unreliable start or inter-decision frame from an old scene.
        if self.steps<2 or len(self.frames)<2 or self.frames[-2][0]>=obs.elapsed_s:
            self._mark('start')
            return [],''
        pairs=[(age,raw) for age,raw in self._window(recent,obs) if raw!=obs.image]
        if not pairs:
            self._mark('static')
            return [],''
        # Prefer the full last grid interval (typically 150 ms), even if inference took seconds.
        dt, raw=min(pairs,key=lambda p:abs(p[0]-150))
        if dt<65:
            self._mark('short')
            return [],''
        side=384
        first=self._prior_view(raw,frame.size,side)
        a=np.asarray(first,dtype=np.int16)
        c=np.asarray(self._small_view(frame,side),dtype=np.int16)
        d=np.abs(a-c)
        share=float((np.max(d,axis=2)>32).mean())
        if share<.00045:
            self._mark('static')
            return [],''
        if share>.45 or d.mean()>42:
            self._mark('cut')
            return [],''
        inner=[(age,buf) for age,buf in pairs if 0<age<dt and buf!=raw]
        if not inner:
            # A single change is often a menu or a button; don't infer velocity from it.
            self._mark('single')
            return [],''
        mid,buf=min(inner,key=lambda p:abs(2*p[0]-dt))
        b=np.asarray(self._prior_view(buf,frame.size,side),dtype=np.int16)
        if np.abs(a-b).mean()>42 or np.abs(b-c).mean()>42:
            self._mark('cut')
            return [],''
        trail=self._trail(a,b,c)
        if trail is None:
            self._mark('weak')
            return [],''
        self._mark('trail')
        return [first,trail], (f'First: {dt} ms ago. Second: pixel changes, orange {dt} to {mid} ms ago, '
              f'cyan {mid} ms ago to now, grey both. Read movement from orange toward cyan.')

class SelectiveAgent(MotionAgent):
    """Leave precision pointing and platform navigation to the original v21 actor."""
    @staticmethod
    def _direction_game(info):
        text = ' '.join(str(info.get(k) or '') for k in ('description','controls')).lower()
        steer = re.search(r'\\b(?:arrow(?:s| keys?)?|wasd|a and d|left and right|directional keys?|keyboard)\\b',text)
        threats = re.search(r'\\b(?:shoot(?:er|ing|s)?|bullets?|fir(?:e|es|ing)|dodge|avoid|missiles?|projectiles?|asteroids?)\\b',text)
        precise = re.search(r'\\b(?:mouse|aim(?:s|ing)?|pointer|cursor|drag(?:ging)?|jump(?:s|ing)?|platformer|puzzles?|turn[- ]based|cards?|strategy|tower defen[cs]e|build(?:ing)?)\\b',text)
        return bool(steer and threats and not precise)

    def _actor_input(self,frame,current,recent,obs,prompt):
        # MOTION_CUES is read here, at call time (our change), so that a run can compare on and off
        if not MOTION_CUES or not self._direction_game(getattr(obs,'info',None) or {}):
            return [current],prompt
        return super()._actor_input(frame,current,recent,obs,prompt)
'''

MOTION_CUES = Lever(
    name="motion_cues",
    switch="MOTION_CUES",
    who="ozertuu, after shaoyuantang",
    source="https://www.kaggle.com/code/ozertuu/gga-0-414-sglang-cache-builder",
    summary="Actor: on keyboard games about shooting or dodging (chosen from the game's own description), "
            "show an earlier frame and a map of what moved, before the current frame.",
    edits=[
        _switches(
            "\n# ---- lever: motion cues (ozertuu, after shaoyuantang) -------------------------------------------------\n"
            "MOTION_CUES = True       # the actor also sees an earlier frame and a change map on keyboard shooter games\n"),
        ("                text = MANAGER.generate(SYSTEM_ACT, [img], self._act_prompt(info, el, refused, skey), '',\n"
         "                                        T('ACT_MAX_TOKENS'), 'line')\n",
         "                images, prompt = self._actor_input(frame, img, recent, obs, self._act_prompt(info, el, refused, skey))\n"
         "                text = MANAGER.generate(SYSTEM_ACT, images, prompt, '',\n"
         "                                        T('ACT_MAX_TOKENS'), 'line')\n"),
        ("    def _act_prompt(self, info, el, refused, skey):\n",
         "    def _actor_input(self, frame, current, recent, obs, prompt):\n"
         "        return [current],prompt\n"
         "\n"
         "    def _act_prompt(self, info, el, refused, skey):\n"),
        ("        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'))) for t, j in chosen + [now]]\n",
         "        return [(t, self._view(Image.open(io.BytesIO(j)).convert('RGB'))) for t, j in chosen + [now]]\n"
         + _MOTION_CLASSES),
        ("MODEL_AGENT = QwenAgent   # any agent with step(obs, tools), last_action, thought_s\n",
         "MODEL_AGENT = SelectiveAgent   # with MOTION_CUES off it acts as QwenAgent; any agent with "
         "step(obs, tools), last_action, thought_s\n"),
    ],
)

DICT_POINTS = Lever(
    name="dict_points",
    switch="DICT_POINTS",
    who="flexonafft",
    source="https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga",
    summary="Controllers: the geometry helpers also accept a point written as `{'x': .., 'y': ..}`, "
            "which the coach's code sometimes passes and the base rejects with an error.",
    edits=[
        _switches(
            "\n# ---- lever: dict points (flexonafft) ------------------------------------------------------------------\n"
            "DICT_POINTS = True       # controller helpers accept {'x': .., 'y': ..} as a point\n"),
        ("    def _xy(a):\n"
         "        return (a.x, a.y) if isinstance(a, Blob) else (float(a[0]), float(a[1]))\n",
         "    def _xy(a):\n"
         "        if DICT_POINTS and isinstance(a, dict) and 'x' in a and 'y' in a:\n"
         "            return float(a['x']), float(a['y'])\n"
         "        return (a.x, a.y) if isinstance(a, Blob) else (float(a[0]), float(a[1]))\n"),
    ],
)

CTL_RESUME = Lever(
    name="ctl_resume",
    switch="CTL_RESUME",
    who="flexonafft",
    source="https://www.kaggle.com/code/flexonafft/qwen-you-have-10-minutes-gga",
    summary="Controllers: one stopped by a 'scene change' that was only a flash (a hit, an explosion) is "
            "switched back on when the earlier playfield returns within 3 s, instead of waiting for the coach.",
    edits=[
        _switches(
            "\n# ---- lever: controller resume after a flash (flexonafft) ---------------------------------------------\n"
            "CTL_RESUME = True        # a controller stopped by a scene change resumes if the playfield comes back\n"
            "CTL_RESUME_MAX = 2       # ... at most this many times a game (the author's value)\n"),
        ("        self.notes = ''\n"
         "        self.big_before = None\n",
         "        self.notes = ''\n"
         "        self.flash, self.resumes = None, 0\n"
         "        self.big_before = None\n"),
        ("        self.prev_small = small\n",
         "        before = self.prev_small\n"
         "        self.prev_small = small\n"),
        ("        # The coach's controller plays every grid point between model replies (variant C).\n"
         "        if self.ctl is not None and self.ctl.on:\n"
         "            res = self._ctl_step(frame, el, delta, refused, W, H, skey)\n"
         "            if res is not None:\n"
         "                return res\n",
         "        # lever ctl_resume (flexonafft): the playfield came back after a flash -> the stopped controller resumes\n"
         "        blocked = CTL_RESUME and (refused or (getattr(obs, 'last_action', None) or {}).get('dropped') or self.turn_hold\n"
         "                   or coach_reads_menu(self.notes) or re.search(r'(?im)^SCREEN:.*(?:game over|defeat|restart)', self.notes))\n"
         "        if CTL_RESUME and self.flash is not None:\n"
         "            saved, reference, stopped, hits = self.flash\n"
         "            self.flash = None\n"
         "            if (saved is self.ctl and not saved.on and not blocked and el - stopped <= 3\n"
         "                    and el - saved.renewed < CTL_MAX_S):\n"
         "                hits = hits + 1 if float(np.abs(small - reference).mean()) < 0.04 else 0\n"
         "                if hits >= 2 and el - stopped >= 0.4 and delta <= BIG_CHANGE:\n"
         "                    saved.on, saved.still, saved.last_t = True, 0, float('-inf')\n"
         "                    self.resumes += 1\n"
         "                    self.ctl_events.append(f'playfield returned at {el:.1f}s')\n"
         "                else:\n"
         "                    self.flash = (saved, reference, stopped, hits)\n"
         "        # The coach's controller plays every grid point between model replies (variant C).\n"
         "        if self.ctl is not None and self.ctl.on:\n"
         "            res = self._ctl_step(frame, el, delta, refused, W, H, skey)\n"
         "            if CTL_RESUME:\n"
         "                if (not self.ctl or self.ctl.on or self.ctl.stopped != 'scene change'):\n"
         "                    self.flash = None\n"
         "                elif (before is not None and self.ctl.n >= 5 and not self.ctl.errors\n"
         "                      and not blocked and self.resumes < CTL_RESUME_MAX and el - self.ctl.last_t <= 2):\n"
         "                    self.flash = (self.ctl, before, el, 0)\n"
         "            if res is not None:\n"
         "                return res\n"),
    ],
)

CODE_UNLABELLED = Lever(
    name="code_unlabelled",
    switch="CODE_UNLABELLED",
    who="wangtonghe",
    source="https://www.kaggle.com/code/wangtonghe/gga-flashnext-v8",
    summary="Controllers: a controller the coach writes without the 'CODE:' label in front is used. The base "
            "drops it without telling the coach; in one game we traced that cost all 17 controllers of the game. "
            "The repair is wangtonghe's idea (`_team_recover_code`); this is our own, smaller change at the parser.",
    edits=[
        _switches(
            "\n# ---- lever: controllers written without the CODE: label (after wangtonghe) -------------------------\n"
            "CODE_UNLABELLED = True   # use a ```python controller even when the coach left out 'CODE:' before it\n"),
        ("        m = re.search(r'(?im)^[ \\t*#]*CODE[ \\t*]*:', out)\n"
         "        if not m:\n"
         "            return\n"
         "        rest = out[m.end():]\n",
         "        m = re.search(r'(?im)^[ \\t*#]*CODE[ \\t*]*:', out)\n"
         "        if m:\n"
         "            rest = out[m.end():]\n"
         "        else:\n"
         "            # No label. The coach sometimes writes the controller straight after ACT; it then believes the\n"
         "            # controller runs. Take the code block that holds 'def control' (the fence before it, if any).\n"
         "            at = out.find('def control') if CODE_UNLABELLED else -1\n"
         "            if at < 0:\n"
         "                return\n"
         "            fence = out.rfind('```', 0, at)\n"
         "            rest = out[fence if fence >= 0 else at:]\n"
         "            self.ctl_events.append(f'unlabelled code at {self.last_elapsed:.1f}s')\n"),
    ],
)

LEVERS = {lever.name: lever for lever in (QUIET_TAIL, COVER, MOTION_CUES, DICT_POINTS, CTL_RESUME, CODE_UNLABELLED)}
# What the submission notebook is built with. code_unlabelled joined on 2026-12-29 after its check on Kaggle (research
# log F23). ctl_resume is ported but untested where it could act (F21, F22): build it with --levers.
DEFAULT = ["quiet_tail", "cover", "motion_cues", "dict_points", "code_unlabelled"]


def apply(cells: list, names: list) -> list:
    """Apply the named levers to notebook cells in place; returns the Lever objects applied.

    Raises ValueError when an edit's text is not found exactly once across the code cells.
    """
    applied = []
    for name in names:
        if name not in LEVERS:
            raise ValueError(f"unknown lever {name!r}; known: {', '.join(LEVERS)}")
        lever = LEVERS[name]
        for old, new in lever.edits:
            hits = [c for c in cells if c["cell_type"] == "code" and old in "".join(c["source"])]
            count = sum("".join(c["source"]).count(old) for c in hits)
            if count != 1:
                raise ValueError(f"lever {name}: expected one occurrence of {old[:70]!r}, found {count}")
            hits[0]["source"] = "".join(hits[0]["source"]).replace(old, new).splitlines(keepends=True)
        applied.append(lever)
    return applied
