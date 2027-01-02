"""Changes to the base agent taken from other public notebooks ("levers"), as text edits.

Each lever is a list of (old, new) pairs. `old` must occur exactly once in the base notebook's
code cells; the builder stops otherwise, so a changed base cannot be patched silently. Every
lever adds a module-level switch (True in the built notebook, except the levers in BUILT_OFF)
and, with that switch set to False, leaves the base's behaviour as it was: the original
expression stays in the code.

The code inside each lever is its author's, taken from their public notebook (Apache 2.0) and
credited in `tools/credits.json`. What is ours is the switch around it and this packaging.
`keep_best` is the exception: it is our own.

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

_KEEP_BEST_METHODS = r"""    # -- lever keep_best (ours) ---------------------------------------------------------------------------
    @staticmethod
    def _kb_number(text):
        # The first number in the coach's SCORE field, or None. A record such as 'BEST 3260' is skipped.
        text = re.sub(r'(?i)\b(?:best|high(?:est)?|hi|record|top)\b[^0-9;,|/]{0,12}\d[\d,.]*', ' ', text or '')
        m = re.search(r'\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?', text)
        return float(m.group(0).replace(',', '')) if m else None

    def _kb_score(self, text, el, can_act):
        # One coach reply: `text` is its SCORE field, read from the screen at game time `el`.
        # 1. The points gained since the previous reading go to the controller(s) that played in between,
        #    by their share of that time. A falling score (a new run) earns nothing.
        # 2. The best controller is the one with the most points per second over at least KEEP_BEST_MIN_S.
        # 3. When the controllers that replaced it earn less than KEEP_BEST_RATIO of its rate over
        #    KEEP_BEST_PATIENCE_S, it is put back and held for KEEP_BEST_HOLD_S.
        try:
            now = self.last_elapsed
            if self.kb_hold and now >= self.kb_hold:          # a hold has run out: did the best earn anything?
                champ = self.kb_champ
                if champ is not None and champ.kb_gain - self.kb_stint <= 0:
                    self.kb_champ = None
                    champ.kb_gain = champ.kb_secs = 0.0       # its old record no longer counts
                    self.ctl_events.append(f'best dismissed {now:.1f}s: it earned nothing when put back')
                self.kb_hold = 0.0
            v = self._kb_number(text)
            if v is None:
                return
            t0, last = self.kb_t, self.kb_last
            self.kb_t, self.kb_last = el, v
            if last is None or el <= t0:
                return
            dt, inc = el - t0, max(0.0, v - last)
            cur = self.ctl
            parts = [(cur, 1.0)]
            if self.kb_swap is not None and t0 < self.kb_swap[1]:   # the controller changed in this interval
                share = max(0.0, min(1.0, (el - self.kb_swap[1]) / dt))
                parts = [(self.kb_swap[0], 1.0 - share), (cur, share)]
            for c, w in parts:
                if c is None or w <= 0:
                    continue
                c.kb_gain = getattr(c, 'kb_gain', 0.0) + inc * w
                c.kb_secs = getattr(c, 'kb_secs', 0.0) + dt * w
                champ = self.kb_champ
                if c is champ:
                    self.kb_since = [0.0, 0.0]
                elif champ is not None:
                    self.kb_since[0] += inc * w
                    self.kb_since[1] += dt * w
                if (c is not champ and c.kb_gain > 0 and c.kb_secs >= KEEP_BEST_MIN_S
                        and (champ is None or c.kb_gain / c.kb_secs > champ.kb_gain / champ.kb_secs)):
                    self.kb_champ, self.kb_since = c, [0.0, 0.0]
            champ, cur = self.kb_champ, self.ctl
            if (can_act and champ is not None and cur is not None and cur.on and cur is not champ
                    and cur.src != champ.src and now >= self.kb_hold
                    and not str(getattr(champ, 'stopped', '')).startswith('error')   # one the agent dropped stays out
                    and self.kb_since[1] >= KEEP_BEST_PATIENCE_S
                    and self.kb_since[0] / self.kb_since[1] < KEEP_BEST_RATIO * champ.kb_gain / champ.kb_secs):
                back = Controller(champ.fn, champ.src, now)
                back.kb_gain, back.kb_secs = champ.kb_gain, champ.kb_secs
                self.kb_why = (f'the controllers after it earned +{self.kb_since[0]:.0f} in {self.kb_since[1]:.0f} s, '
                               f'it earned +{champ.kb_gain:.0f} in {champ.kb_secs:.0f} s')
                self.kb_swap = (cur, now)
                self.ctl = self.kb_champ = back
                self.ctl_cur = self.ctl_prev = None
                self.kb_hold, self.kb_stint, self.kb_since = now + KEEP_BEST_HOLD_S, back.kb_gain, [0.0, 0.0]
                self.ctl_events.append(f'best back {now:.1f}s: {self.kb_why}\n{back.src}')
        except Exception as e:
            print('keep_best error:', repr(e)[:160])

    def _kb_note(self, el):
        # For the coach: why its newest controller is not the one running.
        if self.ctl is not None and self.ctl is self.kb_champ and el < self.kb_hold:
            return (f'\n(The agent put your best controller so far back: {self.kb_why}. It stays for '
                    f'{self.kb_hold - el:.0f} s more; new CODE is ignored until then, CODE: none still stops it.)')
        return ''

"""

KEEP_BEST = Lever(
    name="keep_best",
    switch="KEEP_BEST",
    who="ours",
    source="https://github.com/Aeterna-Data-AI-ML-Research/Generalist-Gaming-Agent/blob/main/docs/RESEARCH_LOG.md",
    summary="Controllers: the agent credits each controller with the points the coach saw it earn, and puts the "
            "best one back for 30 s when the controllers that replaced it earn less than a quarter of its rate "
            "over a minute. Ours, after research log F25 and F26. Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: keep the best controller (ours; research log F25, F26) ----------------------------------\n"
            "KEEP_BEST = False             # put the best-earning controller back when its successors earn far less\n"
            "KEEP_BEST_MIN_S = 12.0        # a controller needs this much play before it can be the best\n"
            "KEEP_BEST_PATIENCE_S = 60.0   # its successors get this much play before they are compared with it\n"
            "KEEP_BEST_RATIO = 0.25        # ... and lose when they earn less than this share of its points per second\n"
            "KEEP_BEST_HOLD_S = 30.0       # the best, once back, is held this long against new CODE from the coach\n"),
        ("        self.ctl = None                     # the coach's running controller (Controller) or None\n",
         "        self.ctl = None                     # the coach's running controller (Controller) or None\n"
         "        self.kb_t = self.kb_last = self.kb_swap = self.kb_champ = None   # lever keep_best: see _kb_score\n"
         "        self.kb_since, self.kb_hold, self.kb_stint, self.kb_why = [0.0, 0.0], 0.0, 0.0, ''\n"),
        ("        if allow_actions:\n"
         "            self._ctl_advice(out)\n",
         "        if KEEP_BEST:\n"
         "            self._kb_score(fields.get('SCORE', ''), el, allow_actions)\n"
         "        if allow_actions:\n"
         "            self._ctl_advice(out)\n"),
        ("        self.ctl = Controller(fn, code, el)\n",
         "        if KEEP_BEST:\n"
         "            if self.ctl is not None and self.ctl.on and self.ctl is self.kb_champ and el < self.kb_hold:\n"
         "                self.ctl_events.append(f'held {el:.1f}s: new code ignored while the best controller is back')\n"
         "                return\n"
         "            self.kb_swap = (self.ctl, el)\n"
         "        self.ctl = Controller(fn, code, el)\n"),
        ("            parts.append('CONTROLLER: ' + self.ctl.status(el) + '\\n' + self.ctl.src)\n",
         "            parts.append('CONTROLLER: ' + self.ctl.status(el) + (self._kb_note(el) if KEEP_BEST else '')\n"
         "                         + '\\n' + self.ctl.src)\n"),
        ("    def _ctl_brief(self, el):\n",
         _KEEP_BEST_METHODS + "    def _ctl_brief(self, el):\n"),
    ],
)

_OURS = "https://github.com/Aeterna-Data-AI-ML-Research/Generalist-Gaming-Agent/blob/main/docs/RESEARCH_LOG.md"

_ECHO_BREAK_METHODS = r"""    # -- lever echo_break (ours) --------------------------------------------------------------------------
    def _echo_key(self, f):
        return ' | '.join(re.sub(r'\s+', ' ', str(f.get(k, ''))[:300]).strip().lower()
                         for k in ('SCREEN', 'SCORE', 'PLAN', 'ACT'))

    def _echo_seen(self, fields):
        # One coach reply. The coach's conversation holds its earlier replies, and it sometimes copies the last
        # one word for word for minutes (research log F38). After ECHO_BREAK_N equal replies in a row: say so in
        # the next request, and start its conversation afresh so the copies are no longer in front of it. Its
        # memory of the game stays: the journal goes into the next request, with one copy of the repeated reply.
        try:
            key = self._echo_key(fields)
            if not key.strip(' |'):
                return
            self.echo_n = self.echo_n + 1 if key == self.echo_key else 1
            self.echo_key = key
            if self.echo_n < ECHO_BREAK_N:
                return
            self.echo_warn = self.echo_n
            self.convo = CoachConvo()
            same = [i for i, (_, f) in enumerate(self.journal) if self._echo_key(f) == key]
            for i in reversed(same[:-1]):
                del self.journal[i]
            self.ctl_events.append(f'echo break {self.last_elapsed:.1f}s: {self.echo_n} replies in a row were the same')
        except Exception as e:
            print('echo_break error:', repr(e)[:160])

    def _echo_note(self):
        n, self.echo_warn = self.echo_warn, 0
        return (f'WARNING: your last {n} replies were word for word the same, so nothing new was tried and nothing '
                'changed. Do not send that reply again. Look at the NOW screenshot as if for the first time, say '
                'what is really there, and try something clearly different: another direction or key, a visible '
                'button, or a different controller.')

"""

ECHO_BREAK = Lever(
    name="echo_break",
    switch="ECHO_BREAK",
    who="ours",
    source=_OURS,
    summary="Coach: when three replies in a row are word for word the same, the next request says so and the "
            "coach's conversation starts afresh (its journal of the game stays). Ours, after research log F38. "
            "Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: break a repeated reply (ours; research log F38) --------------------------------------------\n"
            "ECHO_BREAK = False        # when the coach sends the same reply again and again, say so and clear its conversation\n"
            "ECHO_BREAK_N = 3          # ... once this many replies in a row are the same (SCREEN, SCORE, PLAN and ACT)\n"),
        ("        self.unstick_i = 0\n",
         "        self.unstick_i = 0\n"
         "        self.echo_key, self.echo_n, self.echo_warn = '', 0, 0   # lever echo_break: see _echo_seen\n"),
        ("        if notes:\n"
         "            self.notes = '\\n'.join(notes)\n",
         "        if notes:\n"
         "            self.notes = '\\n'.join(notes)\n"
         "        if ECHO_BREAK:\n"
         "            self._echo_seen(fields)\n"),
        ("        w = self._warnings(refused, _screen_key(self.prev_small))\n",
         "        if ECHO_BREAK and self.echo_warn:\n"
         "            text.append(self._echo_note())\n"
         "        w = self._warnings(refused, _screen_key(self.prev_small))\n"),
        ("    def _journal_text(self, el):\n",
         _ECHO_BREAK_METHODS + "    def _journal_text(self, el):\n"),
    ],
)

_PROBE_GUARD_METHODS = r"""    # -- lever probe_guard (ours) -------------------------------------------------------------------------
    def _pg_seen(self, fields):
        # One coach reply: is the coach pointing at things itself (clicks, drags), or playing in turns mode?
        # Then a still screen is how the game looks, and the blind "unstick" clicks and key taps only disturb
        # it: in a text game they opened a restart dialog (research log F40).
        try:
            ops = parse_program('ACT: ' + fields['ACT']) if fields.get('ACT') else []
            mode = re.sub(r'[^a-z]', ' ', fields.get('MODE', '').lower()).split()
            self.pg_on = (any(o.get('op') in ('click', 'clicks', 'drag') for o in ops)
                          or bool(mode and mode[0].startswith('turn')))
            self.pg_t = self.last_elapsed
        except Exception as e:
            print('probe_guard error:', repr(e)[:160])

    def _pg_holds(self, el):
        # Called when a blind probe is due: True withholds it, and the actor plays this step instead.
        if not (self.pg_on and 0.0 <= el - self.pg_t <= PROBE_GUARD_FRESH_S):
            return False
        self.pg_n += 1
        if self.frozen == UNSTICK_AFTER:      # once per still spell
            self.ctl_events.append(f'probe guard {el:.1f}s: blind probes withheld, the coach is using the mouse or turns')
        return True

"""

PROBE_GUARD = Lever(
    name="probe_guard",
    switch="PROBE_GUARD",
    who="ours",
    source=_OURS,
    summary="Unstick: no blind clicks and key taps on a still screen while the coach's latest reply, at most "
            "75 s old, clicks or drags itself or chose turns mode. Ours, after research log F40. Switched off "
            "until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: no blind probes in still games (ours; research log F40) -------------------------------------\n"
            "PROBE_GUARD = False          # withhold the scripted unstick probes while the coach steers with the mouse or in turns mode\n"
            "PROBE_GUARD_FRESH_S = 75.0   # ... and its last reply is at most this old (game seconds)\n"),
        ("        self.scores = deque(maxlen=6)\n",
         "        self.scores = deque(maxlen=6)\n"
         "        self.pg_on, self.pg_t, self.pg_n = False, 0.0, 0   # lever probe_guard: see _pg_seen\n"),
        ("        sc = fields.get('SCORE', '').strip()\n",
         "        if PROBE_GUARD:\n"
         "            self._pg_seen(fields)\n"
         "        sc = fields.get('SCORE', '').strip()\n"),
        ("        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0\n"
         "                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))):\n",
         "        if (self.frozen >= UNSTICK_AFTER and self.frozen % 2 == 0\n"
         "                and (coach_reads_menu(self.notes) or (self.frozen >= 60 and self.frozen % 8 == 0))\n"
         "                and not (PROBE_GUARD and self._pg_holds(el))):\n"),
        ("    def _read_advice(self, out, el, *, allow_actions=True):\n",
         _PROBE_GUARD_METHODS + "    def _read_advice(self, out, el, *, allow_actions=True):\n"),
    ],
)

_TURN_PACE_METHODS = r"""    # -- lever turn_pace (ours) ---------------------------------------------------------------------------
    def _tp_played(self, ops, el):
        self.tp_ops += sum(1 for o in ops if o.get('op') not in ('wait', 'clear', 'move'))
        if self.tp_t0 is None:
            self.tp_t0 = el

    def _tp_note(self, el):
        # Turns mode: a reply takes several seconds however many moves its ACT carries, and in three of five
        # traced turn games the coach played about one move a reply (research log F39, F43).
        try:
            n = self.turn_moves
            if n < TURN_PACE_AFTER or self.tp_t0 is None or self.tp_ops >= TURN_PACE_BELOW * n:
                return ''
            mins = max(el - self.tp_t0, 1.0) / 60.0
            return (f' Pace: {self.tp_ops} moves in {n} replies, {self.tp_ops / mins:.0f} moves a minute. A reply '
                    'takes several seconds however long its ACT is: put every move you are already sure of into '
                    'one ACT, separated by ; and keep for the next reply only moves whose result you must see first.')
        except Exception as e:
            print('turn_pace error:', repr(e)[:160])
            return ''

"""

TURN_PACE = Lever(
    name="turn_pace",
    switch="TURN_PACE",
    who="ours",
    source=_OURS,
    summary="Turns mode: from the third turn reply on, while the coach averages under two moves a reply, its "
            "status line gives its measured pace and asks for every sure move in one ACT. Ours, after research "
            "log F39 and F43. Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: pace in turns mode (ours; research log F39, F43) --------------------------------------------\n"
            "TURN_PACE = False         # turns mode: tell the coach its pace and ask for longer ACT lines\n"
            "TURN_PACE_AFTER = 3       # ... from this many turn replies on\n"
            "TURN_PACE_BELOW = 2.0     # ... while it averages fewer moves than this per reply\n"),
        ("        self.last_prog_s = 0.0\n",
         "        self.last_prog_s = 0.0\n"
         "        self.tp_ops, self.tp_t0 = 0, None   # lever turn_pace: moves played in turns mode, and since when\n"),
        ("                ops, self.turn_ops = self.turn_ops, None\n",
         "                ops, self.turn_ops = self.turn_ops, None\n"
         "                if TURN_PACE:\n"
         "                    self._tp_played(ops, el)\n"),
        ("                 'the game since your last reply.')\n",
         "                 'the game since your last reply.')\n"
         "            if TURN_PACE:\n"
         "                t += self._tp_note(el)\n"),
        ("    def _convo_trim(self, info, el):\n",
         _TURN_PACE_METHODS + "    def _convo_trim(self, info, el):\n"),
    ],
)

DIGIT_KEYS = Lever(
    name="digit_keys",
    switch="DIGIT_KEYS",
    who="goodpjw2008",
    source="https://www.kaggle.com/code/goodpjw2008/gga-many-versions-no-clear-gain",
    summary="Commands: 'tap 1' presses the 1 key. The base tells the model that digits are keys, then reads a "
            "lone digit as a repeat count and drops the command; in our traced tower-defence plays that lost all "
            "61 number-key presses (research log F44). The fix is goodpjw2008's (`OURS_DIGIT_KEYS`), written here "
            "in our own words; 'tap =' (the base strips '=' as punctuation; 4 lost presses) is our addition.",
    edits=[
        _switches(
            "\n# ---- lever: number keys (after goodpjw2008; research log F44) ----------------------------------------\n"
            "DIGIT_KEYS = True        # 'tap 1' and 'hold 2 300' press that number key; 'tap =' presses '='\n"),
        ("        verb = toks[0].lower().rstrip(':')\n"
         "        args = toks[1:]\n"
         "        nums = [float(a) for a in args if _NUM.match(a)]\n",
         "        verb = toks[0].lower().rstrip(':')\n"
         "        args = toks[1:]\n"
         "        if DIGIT_KEYS and verb in ('tap', 'press', 'key', 'hold', 'keys'):\n"
         "            # 'tap =', 'tap = 2': the line above turned '=' into a space\n"
         "            _eq = (re.fullmatch(r'\\s*\\S+\\s+=(?:\\s+(\\d+))?\\s*', part)\n"
         "                   if verb not in ('hold', 'keys') else None)\n"
         "            if _eq:\n"
         "                args = ['='] + ([_eq.group(1)] if _eq.group(1) else [])\n"
         "            elif args and re.fullmatch(r'\\d', args[0]):\n"
         "                # 'tap 1', 'tap 1 3', 'hold 2 300': one digit straight after the verb is the key. Without\n"
         "                # this it is read as a count with no key, and the command is dropped.\n"
         "                args = ['Digit' + args[0]] + args[1:]\n"
         "        nums = [float(a) for a in args if _NUM.match(a)]\n"),
    ],
)

FINE_DRAG = Lever(
    name="fine_drag",
    switch="FINE_DRAG",
    who="dosjannazirbayev",
    source="https://www.kaggle.com/code/dosjannazirbayev/notebook47bfca4f36",
    summary="Drags: the pointer moves once a frame in steps of about 20 pixels after a 100 ms press, as the "
            "harness's own drag tool does (which the base never calls: it looks for parameters named x1, y1). "
            "The base plays every drag as six jumps of 30 ms each, whatever its length. The idea of more steps "
            "for a longer drag is dosjannazirbayev's (`V34_DRAG_FIX`); the timing here is ours, bounded so that "
            "the drag ends inside the 1.5 s the agent leaves a program alone. Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: drags in small steps (after dosjannazirbayev; research log F45) ----------------------------\n"
            "FINE_DRAG = False        # a drag moves once a frame in short steps, as the harness's own drag tool does\n"
            "FINE_DRAG_PX = 20        # ... of about this many pixels (the harness's DRAG_STEP_PX)\n"
            "FINE_DRAG_MAX = 24       # ... but at most this many moves, so the longest drag takes 1.45 s\n"),
        ("                add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))\n"
         "                for j in range(1, 7):\n"
         "                    add([], ['left'], 30, (x1 + (x2 - x1) * j // 6, y1 + (y2 - y1) * j // 6))\n"
         "                add([], ['left'], 60, (x2, y2)); add([], [], 30)\n",
         "                if FINE_DRAG:\n"
         "                    _n = int(_clamp(_math.ceil(_math.hypot(x2 - x1, y2 - y1) / FINE_DRAG_PX), 6, FINE_DRAG_MAX))\n"
         "                    add([], [], 50, (x1, y1)); add([], ['left'], 100, (x1, y1))\n"
         "                    for j in range(1, _n + 1):\n"
         "                        add([], ['left'], 50, (x1 + (x2 - x1) * j // _n, y1 + (y2 - y1) * j // _n))\n"
         "                    add([], ['left'], 50, (x2, y2)); add([], [], 50)\n"
         "                else:\n"
         "                    add([], [], 30, (x1, y1)); add([], ['left'], 60, (x1, y1))\n"
         "                    for j in range(1, 7):\n"
         "                        add([], ['left'], 30, (x1 + (x2 - x1) * j // 6, y1 + (y2 - y1) * j // 6))\n"
         "                    add([], ['left'], 60, (x2, y2)); add([], [], 30)\n"),
    ],
)

# ---- three changes from jiaweiliu159's build (research log F46) -----------------------------------------------
_JIAWEI = "https://www.kaggle.com/code/jiaweiliu159/gga-0429-p0-s3f"

THINK_TIERS = Lever(
    name="think_tiers",
    switch="THINK_TIERS",
    who="jiaweiliu159",
    source=_JIAWEI,
    summary="The coach's reasoning allowance depends on the call: 600 tokens for a game's first reply, so that a plan "
            "and a first controller arrive early; 1,300 while a controller runs or in turns mode and nothing is wrong; "
            "the base's 2,000 otherwise (frozen screen, repeated inputs, a refused input, or neither controller nor "
            "turns mode). The base passes one allowance to every call. One of three changes that set jiaweiliu159's "
            "build (five leaderboard reads, mean 0.387) apart from the build goodpjw2008 read 25 times (mean 0.366). "
            "Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: the coach's reasoning allowance by kind of call (after jiaweiliu159; research log F46) ------\n"
            "THINK_TIERS = False      # a short first reply, a medium one while a controller or turns mode is going well\n"
            "THINK_FIRST = 600        # ... reasoning tokens for a game's first coach reply (the base: COACH_THINK)\n"
            "THINK_ROUTINE = 1300     # ... for a call while a controller runs or in turns mode, with nothing wrong\n"),
        ("            return self._converse(convo, system, images, text, prefill, max_new)\n",
         "            return self._converse(convo, system, images, text, prefill, max_new, think=budget)\n"),
        ("    def _converse(self, convo, system, images, text, prefill, max_new):\n",
         "    def _converse(self, convo, system, images, text, prefill, max_new, think=None):\n"),
        ("'max_tokens': COACH_THINK + int(max_new),\n",
         "'max_tokens': (int(think) if THINK_TIERS and think is not None else COACH_THINK) + int(max_new),\n"),
        ("        self._convo_trim(info, el)\n",
         "        self._convo_trim(info, el)\n"
         "        _think = None                       # None: the base's one allowance, COACH_THINK\n"
         "        if THINK_TIERS:\n"
         "            _going = (self.ctl is not None and self.ctl.on) or bool(self.turn_hold)\n"
         "            if self.convo.turns == 0:\n"
         "                _think = THINK_FIRST\n"
         "                text.append('FIRST REPLY: answer quickly with your best SCREEN, PLAN and ACT (and a CODE '\n"
         "                            'controller if this is a fast game). You can plan more deeply in your next reply.')\n"
         "            elif _going and not (self.frozen >= 3 or self._looping() or refused):\n"
         "                _think = THINK_ROUTINE\n"
         "                text.append('The game is running: keep your reasoning short, so that your answer comes quickly.')\n"),
        ("                None, self.convo)\n",
         "                _think, self.convo)\n"),
    ],
)

CONTROLLER_FIRST = Lever(
    name="controller_first",
    switch="CONTROLLER_FIRST",
    who="jiaweiliu159",
    source=_JIAWEI,
    summary="One more paragraph in the coach's instructions: in a fast real-time game, write a controller in the first "
            "reply instead of playing tap by tap, and renew or simplify it when it fails; no controller for menus, "
            "puzzles, turn-based, idle and management games. The idea is jiaweiliu159's (`CONTROLLER_FIRST`); the "
            "wording is ours. Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: a controller in the first reply of a fast game (after jiaweiliu159; research log F46) -------\n"
            "CONTROLLER_FIRST = False  # the coach's instructions gain the paragraph below\n"
            "_CTL_FIRST = ('\\nCONTROLLER FIRST: in a fast real-time game (action, shooter, dodging, runner, racing, paddle '\n"
            "              'or catcher, flying) do not play tap by tap. Write a CODE controller in your first reply. It '\n"
            "              'runs every 0.2 s: find the player and the targets by colour, move toward or away, aim and '\n"
            "              'fire, and return DONE on a menu, on a new level, or when those objects are gone. When it '\n"
            "              'fails, renew it or make it simpler. Menus, puzzles, turn-based, idle and management games: '\n"
            "              'CODE: none.')\n"),
        ("        return (SYSTEM_PLAN, [im for _, im in imgs],",
         "        return (SYSTEM_PLAN + (_CTL_FIRST if CONTROLLER_FIRST else ''), [im for _, im in imgs],"),
    ],
)

CTL_REPAIR = Lever(
    name="ctl_repair",
    switch="CTL_REPAIR",
    who="jiaweiliu159",
    source=_JIAWEI,
    summary="When a controller is dropped for errors, or the coach's new one is rejected, and no controller is "
            "running, the coach is asked again within 3 s instead of at its next regular turn, up to twice in a row. "
            "The request already says why the controller failed (the base does that). The base waits for the next "
            "plan interval, so a fast game is played tap by tap meanwhile. jiaweiliu159's `OURS_CTL_REPAIR`, on "
            "lightningv08's idea of repairing a controller mid-game; written here against our build. Switched off "
            "until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: ask again at once after a failed controller (after jiaweiliu159; research log F46) ----------\n"
            "CTL_REPAIR = False       # a dropped or rejected controller brings the next coach request forward\n"
            "CTL_REPAIR_S = 3.0       # ... if it failed at most this many seconds ago\n"
            "CTL_REPAIR_TRIES = 2     # ... and at most this many times in a row without a working controller\n"),
        ("        self.ctl_note = ''                  # why the last controller was rejected or dropped (told to the coach)\n",
         "        self.ctl_note = ''                  # why the last controller was rejected or dropped (told to the coach)\n"
         "        self.ctl_note_t = -1e9              # when that happened (the window of ctl_repair)\n"
         "        self.ctl_repairs = 0                # failures since the last controller that was taken\n"),
        ("                     or (self._looping() and since >= T('PLAN_MIN_GAP_S')))\n",
         "                     or (self._looping() and since >= T('PLAN_MIN_GAP_S'))\n"
         "                     or (CTL_REPAIR and self.ctl_note and self.ctl_repairs <= CTL_REPAIR_TRIES\n"
         "                         and el - self.ctl_note_t < CTL_REPAIR_S and not (self.ctl is not None and self.ctl.on)))\n"),
        ("            self.ctl_note = f'your last controller was dropped: {why}'\n",
         "            self.ctl_note = f'your last controller was dropped: {why}'\n"
         "            self.ctl_note_t, self.ctl_repairs = el, self.ctl_repairs + 1\n"),
        ("            self.ctl_note = f'your last controller was rejected: {err}'\n",
         "            self.ctl_note = f'your last controller was rejected: {err}'\n"
         "            self.ctl_note_t, self.ctl_repairs = el, self.ctl_repairs + 1\n"),
        ("        self.ctl_note = ''\n        self.ctl_cur = self.ctl_prev = None\n",
         "        self.ctl_note = ''\n        self.ctl_repairs = 0\n        self.ctl_cur = self.ctl_prev = None\n"),
    ],
)

# ---- ours: accept four harmless habits of coach-written code (research log F50) --------------------------------
_CTL_LENIENT_CODE = """
class _Record(Blob):
    # what type('P', (), {'x': 5, 'y': 6})() makes: a Blob, so the helpers take it, that also keeps other fields
    def __init__(self, fields):
        num = lambda k, d: float(fields[k]) if isinstance(fields.get(k), (int, float)) else d
        p = _make_point(num('x', 0), num('y', 0), num('w', 1), num('h', 1))
        for k in Blob.__slots__:
            setattr(self, k, getattr(p, k))
        for k, v in fields.items():
            if not k.startswith('_') and k != 'rgb':
                setattr(self, k, v)


def _record_type(name, bases, fields):
    return lambda *a, **k: _Record({**fields, **k})


def _axis(v, k):
    # v.x where v is a point written as a tuple or a dict; anything else as usual
    if isinstance(v, (tuple, list)) and len(v) >= 2:
        i = 'xywh'.index(k)
        return v[i] if i < len(v) else 1
    if isinstance(v, dict) and k in v:
        return v[k]
    return getattr(v, k)


class _CtlLenient(_ast.NodeTransformer):
    def visit_Attribute(self, node):
        self.generic_visit(node)
        if isinstance(node.ctx, _ast.Load) and node.attr in ('x', 'y', 'w', 'h'):
            return _ast.copy_location(_ast.Call(_ast.Name('_axis', _ast.Load()), [node.value, _ast.Constant(node.attr)], []), node)
        return node

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, _ast.Name) and node.func.id == 'type' and len(node.args) == 3 and not node.keywords:
            node.func = _ast.copy_location(_ast.Name('_record_type', _ast.Load()), node.func)
        return node


"""

CTL_LENIENT = Lever(
    name="ctl_lenient",
    switch="CTL_LENIENT",
    who="ours",
    source=_OURS,
    summary="Controllers: four harmless habits of the coach's code are accepted instead of refused or silently lost: "
            "a small record made with `type('P', (), {'x': .., 'y': ..})()`, `p.x` where `p` is an (x, y) tuple or a "
            "dict, `s.dist(a, x, y)` with separate coordinates, and movement letters written together (`hold wd` is "
            "`hold w+d`; the base dropped both keys). Found by replaying the controllers in our own traces.",
    edits=[
        _switches(
            "\n# ---- lever: accept harmless habits of coach-written controllers (ours; research log F50) ----------------\n"
            "CTL_LENIENT = True       # type() records, tuple.x, dist(a, x, y) and 'hold wd' work instead of failing\n"),
        ("def ctl_compile(src):\n", _CTL_LENIENT_CODE.lstrip("\n") + "def ctl_compile(src):\n"),
        ("        return None, f'syntax error line {e.lineno}: {e.msg}'\n",
         "        return None, f'syntax error line {e.lineno}: {e.msg}'\n"
         "    if CTL_LENIENT:\n"
         "        tree = _ast.fix_missing_locations(_CtlLenient().visit(tree))\n"),
        ("'Point': _make_point, 'Blob': Blob})\n",
         "'Point': _make_point, 'Blob': Blob})\n"
         "    if CTL_LENIENT:\n"
         "        g.update({'_axis': _axis, '_record_type': _record_type})\n"),
        ("    def dist(self, a, b):\n",
         "    def dist(self, a, b, *more):\n"
         "        if more:\n"
         "            if not CTL_LENIENT or len(more) > 2:\n"
         "                raise TypeError('s.dist(a, b) takes two points')\n"
         "            if len(more) == 2:\n"
         "                a, b = (a, b), more                    # dist(x1, y1, x2, y2)\n"
         "            elif isinstance(a, (int, float)):\n"
         "                a, b = (a, b), more[0]                 # dist(x, y, blob)\n"
         "            else:\n"
         "                b = (b, more[0])                       # dist(blob, x, y)\n"),
        ("                for w in words:\n                    for k in w.split('+'):\n",
         "                for w in words:\n"
         "                    if CTL_LENIENT:                    # 'wd' is w+d: two to four different movement letters\n"
         "                        w = '+'.join('+'.join(q) if re.fullmatch(r'(?i)[wasd]{2,4}', q)\n"
         "                                     and len(set(q.lower())) == len(q) else q for q in w.split('+'))\n"
         "                    for k in w.split('+'):\n"),
        ("    dirs = {_DIRS[t] for t in _re.split(r'[\\s;+,]+', str(cmd).lower()) if t in _DIRS}\n",
         "    toks = _re.split(r'[\\s;+,]+', str(cmd).lower())\n"
         "    if CTL_LENIENT:                                # the player tracker must read 'wd' as the parser does\n"
         "        toks = [c for t in toks for c in (t if _re.fullmatch(r'[wasd]{2,4}', t) and len(set(t)) == len(t) else (t,))]\n"
         "    dirs = {_DIRS[t] for t in toks if t in _DIRS}\n"),
    ],
)

LONG_TRACK = Lever(
    name="long_track",
    switch="LONG_TRACK",
    who="ours",
    source=_OURS,
    summary="The player tracker behind `s.me()` remembers 48 observations of each object (9.6 s) instead of 24. It calls "
            "an object the player only after the movement keys have changed three times while it was followed; when a "
            "direction is held for 3 s that never fits into 4.8 s, so `s.me()` stays None and controllers steer blind. "
            "In simulated arenas the player is found 53% of the time instead of 0% at 3 s a direction, 67% instead of "
            "45% at 2 s, and the wrong object under 1% of the time. Simulation only: switched off until a game shows it.",
    edits=[
        _switches(
            "\n# ---- lever: a longer memory for the player tracker (ours; research log F51) -----------------------------\n"
            "LONG_TRACK = False       # s.me() judges an object over 48 observations (9.6 s) instead of 24 (4.8 s)\n"),
        ("'hist': _collections.deque(maxlen=24)", "'hist': _collections.deque(maxlen=48 if LONG_TRACK else 24)"),
    ],
)

_SMALL_MOTION_METHODS = '''    def _small_look(self, small, el):
        """Is something small still moving? Compares the small picture with the one SMALL_STEPS observations ago,
        cell by cell. Cells that keep changing (a clock, a blinking light) are left out."""
        hist = self.sm_hist
        ref = hist[0] if len(hist) == SMALL_STEPS else None
        hist.append(small)
        if ref is None or ref.shape != small.shape:
            self.sm_masks.clear()
            return
        on = np.abs(small - ref) > SMALL_CELL
        masks = self.sm_masks
        while masks and el - masks[0][0] > SMALL_BUSY_S:
            masks.popleft()
        if on.any():
            seen = [m for _, m in masks]
            if len(seen) >= 2:
                a = np.stack(seen)
                starts = (a[1:] & ~a[:-1]).sum(0)          # how often the cell began to change
                on_share = a.mean(0) if len(seen) >= 20 else 0.0
                if (on & (starts < SMALL_BUSY_N) & (on_share < SMALL_BUSY_SHARE)).any():
                    self.sm_t = el
            else:
                self.sm_t = el
        masks.append((el, on))

    def _small_wait(self, el):
        """True while the next turn request should wait for a small object to come to rest."""
        moving = self.sm_t is not None and el - self.sm_t < 0.1
        late = el >= self.turn_until + SMALL_MAX_S
        if SMALL_MOTION and moving and not late and self.sm_caps < SMALL_CAPS:
            return True
        if self.sm_turn != self.turn_t:                    # once per turn
            self.sm_turn = self.turn_t
            if SMALL_MOTION:
                self.sm_caps = self.sm_caps + 1 if moving and late else (0 if not moving else self.sm_caps)
            self.ctl_events.append(f'turn asked {el:.1f}s, {el - self.turn_until:.1f} s after the move, '
                                   f'{"still moving" if moving else "at rest"}')
        return False

'''

SMALL_MOTION = Lever(
    name="small_motion",
    switch="SMALL_MOTION",
    who="ours",
    source=_OURS,
    summary="Turn mode: wait until a small moving object (a golf ball) is at rest before asking the coach for the next "
            "move, for up to 7 s. The base calls the screen still when the average change is under 0.4%, which an "
            "object under about 40 pixels never reaches, and stops waiting after 3 s in any case; in our one "
            "traced mini-golf play the coach was asked with the ball rolling again and again and lost shots to it. "
            "Switched off until it is measured.",
    edits=[
        _switches(
            "\n# ---- lever: wait for small moving objects in turns mode (ours; research log F52) ------------------------\n"
            "SMALL_MOTION = False      # turns mode: the next request waits until small objects are at rest too\n"
            "SMALL_MAX_S = 7.0         # ... for at most this long after the move (the base's limit is 3.0 s)\n"
            "SMALL_STEPS = 3           # compare with the picture this many observations ago\n"
            "SMALL_CELL = 0.06         # a cell of the 96 x 54 picture changed when its grey value moved this much (0..1)\n"
            "SMALL_BUSY_S = 15.0       # cells that keep changing within this time are clocks or lights, not objects:\n"
            "SMALL_BUSY_N = 3          # ... they began to change this often\n"
            "SMALL_BUSY_SHARE = 0.3    # ... or were changing for this share of the time\n"
            "SMALL_CAPS = 2            # after this many turns in a row at the limit the scene never rests: stop waiting\n"),
        ("        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n",
         "        self.turn_hold, self.turn_ops, self.turn_until, self.turn_t = False, None, None, 0.0\n"
         "        self.sm_hist = deque(maxlen=SMALL_STEPS)\n"
         "        self.sm_masks, self.sm_t, self.sm_caps, self.sm_turn = deque(), None, 0, None\n"),
        ("        self.prev_small = small\n",
         "        self.prev_small = small\n"
         "        self._small_look(small, el)\n"),
        ("        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():\n",
         "        if (need_plan and self.pending_plan is None and self.turn_hold and self.turn_until is not None\n"
         "                and not (self.ctl is not None and self.ctl.on) and self._small_wait(el)):\n"
         "            need_plan = False\n"
         "        if need_plan and self.pending_plan is None and BACKGROUND_COACH.available():\n"),
        ("    def _turn_advice(self, fields):\n",
         _SMALL_MOTION_METHODS + "    def _turn_advice(self, fields):\n"),
    ],
)

LEVERS = {lever.name: lever for lever in (QUIET_TAIL, COVER, MOTION_CUES, DICT_POINTS, CTL_RESUME, CODE_UNLABELLED,
                                          KEEP_BEST, ECHO_BREAK, PROBE_GUARD, TURN_PACE, DIGIT_KEYS, FINE_DRAG,
                                          THINK_TIERS, CONTROLLER_FIRST, CTL_REPAIR, CTL_LENIENT,
                                          LONG_TRACK, SMALL_MOTION)}
# What the submission notebook is built with. code_unlabelled joined on 2026-12-29 after its check on Kaggle (research
# log F23). ctl_resume is ported but untested where it could act (F21, F22): build it with --levers.
# keep_best (ours, 2026-12-29) is built in but switched off: nothing has measured it yet. With its switch off
# the agent behaves as without it; a research copy turns it on with SCORE_ARMS or --patch.
# echo_break, probe_guard and turn_pace (ours, 2026-12-30, after the stall sort of research log F34 to F43) are
# built in switched off as well: unit-tested on stand-ins, not yet run on a game.
# digit_keys and fine_drag (2026-12-30, from the survey of all public notebooks, research log F44 and F45):
# digit_keys is a parser fix and is switched on (with it off, the model's number-key presses are thrown away);
# fine_drag changes how every drag is played and stays switched off until it is measured.
# think_tiers, controller_first and ctl_repair (2026-12-30, research log F46) are the three changes that set
# jiaweiliu159's build apart from the one goodpjw2008 read 25 times. Built in switched off: the evidence is five
# leaderboard reads on another account, with no control on the same days, and we have run none of them on a game.
# ctl_lenient (ours, 2027-01-02, research log F50) is a repair like digit_keys and is switched on: a replay of the 749
# controllers in our traces shows what it accepts and that it changes no command of a controller that worked.
DEFAULT = ["quiet_tail", "cover", "motion_cues", "dict_points", "code_unlabelled", "keep_best",
           "echo_break", "probe_guard", "turn_pace", "digit_keys", "fine_drag",
           "think_tiers", "controller_first", "ctl_repair", "ctl_lenient", "long_track", "small_motion"]
# levers of DEFAULT whose switch is False in the built notebook
BUILT_OFF = ["keep_best", "echo_break", "probe_guard", "turn_pace", "fine_drag",
             "think_tiers", "controller_first", "ctl_repair", "long_track",
             "small_motion"]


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
