#!/usr/bin/env python3
"""typer - a minimal typing practice app for the terminal.

Run:  python3 typer.py            (menu)
      python3 typer.py --time 60  (jump straight into a test)
"""
import argparse
import curses
import json
import os
import random
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("ESCDELAY", "25")  # make Esc respond instantly

HISTORY_FILE = Path.home() / ".typer_history.json"
CONFIG_FILE = Path.home() / ".typer_config.json"
SPARK = "▁▂▃▄▅▆▇█"

# theme -> (correct, wrong, untyped, accent, cursor)
THEMES = {
    "classic": ("green", "red", "grey", "yellow", "cyan"),
    "ocean": ("cyan", "magenta", "grey", "blue", "white"),
    "matrix": ("green", "red", "grey", "green", "green"),
    "sunset": ("yellow", "red", "grey", "magenta", "yellow"),
    "mono": ("default", "red", "grey", "default", "default"),
}

# Big-text font: 3x6 pixel glyphs, drawn with half-block chars as 3 terminal rows.
FONT_SRC = """
a ... ##. .## #.# .## ...
b #.. ##. #.# #.# ##. ...
c ... .## #.. #.. .## ...
d ..# .## #.# #.# .## ...
e ... .#. ### #.. .## ...
f .## #.. ### #.. #.. ...
g ... .## #.# .## ..# ##.
h #.. ##. #.# #.# #.# ...
i .#. ... .#. .#. .#. ...
j ..# ... ..# ..# #.# .#.
k #.. #.# ##. ##. #.# ...
l ##. .#. .#. .#. ### ...
m ... ### ### #.# #.# ...
n ... ##. #.# #.# #.# ...
o ... .#. #.# #.# .#. ...
p ... ##. #.# ##. #.. #..
q ... .## #.# .## ..# ..#
r ... #.# ##. #.. #.. ...
s ... .## #.. ..# ##. ...
t .#. ### .#. .#. ..# ...
u ... #.# #.# #.# .## ...
v ... #.# #.# #.# .#. ...
w ... #.# #.# ### ### ...
x ... #.# .#. .#. #.# ...
y ... #.# #.# .## ..# ##.
z ... ### .#. #.. ### ...
A .#. #.# ### #.# #.#
B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##
D ##. #.# #.# #.# ##.
E ### #.. ##. #.. ###
F ### #.. ##. #.. #..
G .## #.. #.# #.# .##
H #.# #.# ### #.# #.#
I ### .#. .#. .#. ###
J ..# ..# ..# #.# .#.
K #.# #.# ##. #.# #.#
L #.. #.. #.. #.. ###
M #.# ### ### #.# #.#
N ##. #.# #.# #.# #.#
O .#. #.# #.# #.# .#.
P ##. #.# ##. #.. #..
Q .#. #.# #.# ##. .##
R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.
T ### .#. .#. .#. .#.
U #.# #.# #.# #.# .##
V #.# #.# #.# #.# .#.
W #.# #.# ### ### #.#
X #.# #.# .#. #.# #.#
Y #.# #.# .#. .#. .#.
Z ### ..# .#. #.. ###
0 ### #.# #.# #.# ###
1 .#. ##. .#. .#. ###
2 ##. ..# .#. #.. ###
3 ##. ..# .#. ..# ##.
4 #.# #.# ### ..# ..#
5 ### #.. ##. ..# ##.
6 .## #.. ### #.# ###
7 ### ..# .#. .#. .#.
8 ### #.# ### #.# ###
9 ### #.# ### ..# ##.
. ... ... ... ... .#. ...
, ... ... ... ... .#. #..
? ##. ..# .#. ... .#. ...
! .#. .#. .#. ... .#. ...
; ... .#. ... ... .#. #..
: ... .#. ... .#. ... ...
' .#. .#. ... ... ... ...
- ... ... ### ... ... ...
_ ... ... ... ... ... ###
"""


def _build_font():
    font = {" ": ["   "] * 3}
    for line in FONT_SRC.strip("\n").splitlines():
        px = line[2:].split()
        px += ["..."] * (6 - len(px))
        rows = []
        for r in range(0, 6, 2):
            top, bot = px[r], px[r + 1]
            rows.append("".join(
                "█" if t == b == "#" else "▀" if t == "#" else "▄" if b == "#" else " "
                for t, b in zip(top, bot)))
        font[line[0]] = rows
    return font


FONT = _build_font()

SETTINGS = [  # (label, config key, choices)
    ("theme", "theme", list(THEMES)),
    ("letter spacing", "letter_spacing", [0, 1, 2]),
    ("line spacing", "line_spacing", [0, 1, 2]),
    ("visible lines", "lines", [2, 3, 4, 5, 6]),
    ("cursor", "cursor", ["underline", "block", "none"]),
]
DEFAULTS = {"theme": "classic", "letter_spacing": 0, "line_spacing": 0,
            "lines": 3, "cursor": "underline"}
CFG = dict(DEFAULTS)

WORDS = """
the be to of and a in that have it for not on with he as you do at this but his by
from they we say her she or an will my one all would there their what so up out if
about who get which go me when make can like time no just him know take people into
year your good some could them see other than then now look only come its over think
also back after use two how our work first well way even new want because any these
give day most us great between need large often hand high place hold turn world point
small number off always move play spell air away animal house page letter mother answer
found study still learn should earth father head stand own world under story saw left
few while along might close something seem next hard open example begin life always
those both paper together got group often run important until children side feet car
mile night walk white sea began grow took river four carry state once book hear stop
without second later miss idea enough eat face watch far real almost let above girl
sometimes mountain cut young talk soon list song being leave family body music color
stand sun question fish area mark dog horse birds problem complete room knew since ever
piece told usually friends easy heard order red door sure become top ship across today
during short better best however low hours black products happened whole measure
remember early waves reached listen wind rock space covered fast several himself toward
five step morning passed vowel true hundred against pattern table north slowly money
map farm pulled draw voice seen cold cried plan notice south sing war ground fall king
town unit figure certain field travel wood fire upon done english road half ten fly
gave box finally wait correct quickly person became shown minutes strong verb stars
front feel fact inches street decided contain course surface produce building ocean
""".split()

QUOTES = [
    "The quick brown fox jumps over the lazy dog while the cat watches from the fence.",
    "A small habit repeated every day will quietly outgrow any burst of motivation.",
    "Good code is written twice: once to make it work, and once to make it clear.",
    "The river does not hurry, yet it carves canyons out of solid stone over time.",
    "Measure twice and cut once, unless the board is cheap and the deadline is near.",
    "Every expert was once a beginner who refused to stop practicing the basics.",
    "Rain tapped against the window as the old lighthouse keeper wound the clock.",
    "Speed comes from accuracy, and accuracy comes from slowing down at first.",
    "She packed a map, a lantern, and a stubborn sense of curiosity for the trip.",
    "Five quacking zephyrs jolt my wax bed, and nobody seems to mind very much.",
    "The best time to plant a tree was years ago; the second best time is today.",
    "Keep your wrists relaxed, your eyes on the screen, and your fingers on home row.",
]

MODES = [
    ("words 10", "words", 10),
    ("words 25", "words", 25),
    ("words 50", "words", 50),
    ("time 15s", "time", 15),
    ("time 30s", "time", 30),
    ("time 60s", "time", 60),
    ("quote", "quote", None),
]

GREEN, RED, DIM, ACCENT, CURSOR = 1, 2, 3, 4, 5


class Quit(Exception):
    pass


# --------------------------------------------------------------------------- data

def load_history():
    try:
        return json.loads(HISTORY_FILE.read_text())
    except (OSError, ValueError):
        return []


def save_history(history):
    try:
        HISTORY_FILE.write_text(json.dumps(history[-500:], indent=1))
    except OSError:
        pass


def load_config():
    try:
        saved = json.loads(CONFIG_FILE.read_text())
    except (OSError, ValueError):
        saved = {}
    for label, key, choices in SETTINGS:
        if saved.get(key) in choices:
            CFG[key] = saved[key]


def save_config():
    try:
        CONFIG_FILE.write_text(json.dumps(CFG, indent=1))
    except OSError:
        pass


def apply_theme():
    names = {"default": -1, "red": curses.COLOR_RED, "green": curses.COLOR_GREEN,
             "yellow": curses.COLOR_YELLOW, "blue": curses.COLOR_BLUE,
             "magenta": curses.COLOR_MAGENTA, "cyan": curses.COLOR_CYAN,
             "white": curses.COLOR_WHITE,
             "grey": 8 if curses.COLORS > 8 else curses.COLOR_WHITE}
    for pair, color in zip((GREEN, RED, DIM, ACCENT, CURSOR), THEMES[CFG["theme"]]):
        curses.init_pair(pair, names[color], -1)


def cursor_attr():
    style = CFG["cursor"]
    if style == "block":
        return curses.color_pair(CURSOR) | curses.A_REVERSE
    if style == "underline":
        return curses.color_pair(CURSOR) | curses.A_UNDERLINE
    return curses.color_pair(DIM)


def mode_key(mode, punct):
    return mode[0] + (" +punct" if punct and mode[1] != "quote" else "")


def best_wpm(history, key):
    scores = [h["wpm"] for h in history if h["mode"] == key]
    return max(scores) if scores else None


def make_text(mode, punct):
    _, kind, n = mode
    if kind == "quote":
        return random.choice(QUOTES)
    count = n if kind == "words" else 250
    words = [random.choice(WORDS) for _ in range(count)]
    if punct:
        capitalize = True
        for i, w in enumerate(words):
            if capitalize:
                w = w.capitalize()
                capitalize = False
            r = random.random()
            if r < 0.08:
                w += "."
                capitalize = True
            elif r < 0.16:
                w += ","
            elif r < 0.18:
                w += random.choice("?!;")
                capitalize = w[-1] != ";"
            words[i] = w
        if words[-1][-1].isalpha():
            words[-1] += "."
    return " ".join(words)


# --------------------------------------------------------------------------- test

class Test:
    def __init__(self, mode, punct):
        self.mode = mode
        self.punct = punct
        self.text = make_text(mode, punct)
        self.typed = []
        self.start = None
        self.end = None
        self.keys = 0
        self.correct_keys = 0
        self.samples = []  # cumulative wpm sampled once per second

    @property
    def timed(self):
        return self.mode[1] == "time"

    def elapsed(self):
        if self.start is None:
            return 0.0
        return (self.end or time.monotonic()) - self.start

    def correct_chars(self):
        return sum(a == b for a, b in zip(self.typed, self.text))

    def wpm(self):
        e = self.elapsed()
        return self.correct_chars() / 5 / (e / 60) if e > 0.5 else 0.0

    def raw_wpm(self):
        e = self.elapsed()
        return len(self.typed) / 5 / (e / 60) if e > 0.5 else 0.0

    def accuracy(self):
        return 100.0 * self.correct_keys / self.keys if self.keys else 100.0

    def type_char(self, ch):
        if self.end or len(self.typed) >= len(self.text):
            return
        if self.start is None:
            self.start = time.monotonic()
        self.keys += 1
        if ch == self.text[len(self.typed)]:
            self.correct_keys += 1
        self.typed.append(ch)
        if len(self.typed) == len(self.text):
            self.finish()

    def backspace(self):
        if self.typed and not self.end:
            self.typed.pop()

    def delete_word(self):
        while self.typed and self.typed[-1] == " ":
            self.typed.pop()
        while self.typed and self.typed[-1] != " ":
            self.typed.pop()

    def tick(self):
        if self.start is None or self.end:
            return
        e = self.elapsed()
        while len(self.samples) < int(e):
            self.samples.append(self.wpm())
        if self.timed and e >= self.mode[2]:
            self.end = self.start + self.mode[2]
            self.finish()

    def finish(self):
        if self.end is None:
            self.end = time.monotonic()
        e = self.elapsed()
        if not self.samples or len(self.samples) < int(e):
            self.samples.append(self.wpm())


# --------------------------------------------------------------------------- drawing

def put(scr, y, x, s, attr=0):
    h, w = scr.getmaxyx()
    if 0 <= y < h and 0 <= x < w:
        try:
            scr.addstr(y, x, s[: max(0, w - x - 1)], attr)
        except curses.error:
            pass


def center(scr, y, s, attr=0):
    _, w = scr.getmaxyx()
    put(scr, y, max(0, (w - len(s)) // 2), s, attr)


def wrap(text, width):
    lines, start = [], 0
    while start < len(text):
        if len(text) - start <= width:
            lines.append((start, len(text)))
            break
        cut = text.rfind(" ", start, start + width)
        if cut <= start:
            cut = start + width - 1
        lines.append((start, cut + 1))
        start = cut + 1
    return lines


def sparkline(values, width):
    if not values:
        return ""
    if len(values) > width:  # downsample
        step = len(values) / width
        values = [values[int(i * step)] for i in range(width)]
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    return "".join(SPARK[int((v - lo) / span * (len(SPARK) - 1))] for v in values)


def metrics(h, w):
    """(cell width, line step, visible lines, chars per line) for the current settings."""
    cell = 4 + CFG["letter_spacing"]
    lstep = 4 + CFG["line_spacing"]  # 3 glyph rows + 1 row for the cursor bar
    cols = max(5, (w - 4) // cell)
    nlines = max(1, min(CFG["lines"], (h - 6) // lstep))
    return cell, lstep, nlines, cols


def draw_char(scr, y, x, ch, state):
    """state: 'ok' | 'bad' | 'todo' | 'cursor'."""
    if state == "bad" and ch == " ":
        ch = "_"
    attr = {"ok": curses.color_pair(GREEN),
            "bad": curses.color_pair(RED) | curses.A_BOLD,
            "todo": curses.color_pair(DIM),
            "cursor": cursor_attr()}[state]
    if state == "cursor" and CFG["cursor"] == "underline":
        attr = curses.color_pair(DIM)
        put(scr, y + 3, x, "▀▀▀", curses.color_pair(CURSOR) | curses.A_BOLD)
    for r, row in enumerate(FONT.get(ch, FONT["?"])):
        put(scr, y + r, x, row, attr)


def draw_test(scr, t):
    scr.erase()
    h, w = scr.getmaxyx()
    cell, lstep, nlines, cols = metrics(h, w)
    width = cols * cell
    x0 = max(0, (w - width) // 2)
    y0 = max(2, (h - nlines * lstep) // 2)

    lines = wrap(t.text, cols)
    pos = len(t.typed)
    cur = len(lines) - 1
    for i, (a, b) in enumerate(lines):
        if a <= pos < b:
            cur = i
            break
    first = max(0, min(cur - 1, len(lines) - nlines))

    # status line
    if t.timed:
        left = max(0, t.mode[2] - t.elapsed())
        status = f"{left:4.0f}s"
    else:
        total = t.text.count(" ") + 1
        done = t.text[:pos].count(" ")
        status = f"{done}/{total}"
    live = f"{t.wpm():.0f} wpm" if t.start else ""
    put(scr, y0 - 2, x0, status, curses.color_pair(ACCENT) | curses.A_BOLD)
    put(scr, y0 - 2, x0 + width - len(live), live, curses.color_pair(DIM))

    for row, (a, b) in enumerate(lines[first:first + nlines]):
        y = y0 + row * lstep
        for i in range(a, b):
            if i < pos:
                state = "ok" if t.typed[i] == t.text[i] else "bad"
            else:
                state = "cursor" if i == pos else "todo"
            draw_char(scr, y, x0 + (i - a) * cell, t.text[i], state)

    if t.start is None:
        center(scr, y0 + nlines * lstep + 1, "start typing", curses.color_pair(DIM))
    center(scr, h - 2, "tab restart · ctrl+w delete word · esc menu", curses.color_pair(DIM))
    scr.refresh()


# --------------------------------------------------------------------------- screens

BACKSPACE = {curses.KEY_BACKSPACE, "\x7f", "\b", 127, 8}


def read_key(scr):
    try:
        return scr.get_wch()
    except curses.error:
        return None


def run_test(scr, mode, punct):
    """Returns a finished Test, or 'menu' / 'restart'."""
    t = Test(mode, punct)
    scr.timeout(100)
    while True:
        t.tick()
        if t.end:
            return t
        draw_test(scr, t)
        k = read_key(scr)
        if k is None or k == curses.KEY_RESIZE:
            continue
        if k == "\x1b":
            return "menu"
        if k == "\t":
            return "restart"
        if k in BACKSPACE:
            t.backspace()
        elif k == "\x17":  # ctrl+w
            t.delete_word()
        elif isinstance(k, str) and k.isprintable():
            t.type_char(k)


def show_results(scr, t, history):
    key = mode_key(t.mode, t.punct)
    prev_best = best_wpm(history, key)
    wpm = t.wpm()
    record = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "mode": key,
        "wpm": round(wpm, 1),
        "raw": round(t.raw_wpm(), 1),
        "acc": round(t.accuracy(), 1),
        "time": round(t.elapsed(), 1),
    }
    history.append(record)
    save_history(history)
    new_best = prev_best is None or wpm > prev_best

    scr.timeout(-1)
    while True:
        scr.erase()
        h, w = scr.getmaxyx()
        y = max(1, h // 2 - 6)
        center(scr, y, f"{wpm:.0f}", curses.color_pair(ACCENT) | curses.A_BOLD)
        center(scr, y + 1, "wpm", curses.color_pair(DIM))
        if new_best and prev_best is not None:
            center(scr, y + 2, f"new personal best! (was {prev_best:.0f})", curses.color_pair(GREEN) | curses.A_BOLD)
        elif prev_best is not None:
            center(scr, y + 2, f"best: {prev_best:.0f}", curses.color_pair(DIM))

        errors = t.keys - t.correct_keys
        stats = [
            ("accuracy", f"{t.accuracy():.1f}%"),
            ("raw", f"{t.raw_wpm():.0f}"),
            ("chars", f"{t.correct_chars()}/{len(t.typed)}"),
            ("errors", str(errors)),
            ("time", f"{t.elapsed():.1f}s"),
        ]
        line = "   ".join(f"{k} {v}" for k, v in stats)
        center(scr, y + 4, line)
        center(scr, y + 5, key, curses.color_pair(DIM))

        spark = sparkline(t.samples, min(60, w - 4))
        if len(spark) > 1:
            center(scr, y + 7, spark, curses.color_pair(ACCENT))
            center(scr, y + 8, "wpm over time", curses.color_pair(DIM))

        center(scr, h - 2, "enter/tab again · esc menu · q quit", curses.color_pair(DIM))
        scr.refresh()

        k = read_key(scr)
        if k in ("\n", "\t", "\r", curses.KEY_ENTER, " "):
            return "again"
        if k == "\x1b" or k == "m":
            return "menu"
        if k == "q":
            raise Quit


def show_history(scr, history):
    scr.timeout(-1)
    while True:
        scr.erase()
        h, w = scr.getmaxyx()
        center(scr, 1, "history", curses.color_pair(ACCENT) | curses.A_BOLD)
        if not history:
            center(scr, h // 2, "no tests yet - go type something!", curses.color_pair(DIM))
        else:
            recent = history[-10:]
            avg = sum(r["wpm"] for r in recent) / len(recent)
            center(scr, 3, f"{len(history)} tests · last-10 average {avg:.0f} wpm · "
                           f"all-time best {max(r['wpm'] for r in history):.0f} wpm")
            rows = max(1, h - 8)
            x = max(0, (w - 62) // 2)
            put(scr, 5, x, f"{'date':<19}  {'mode':<18} {'wpm':>5} {'acc':>6} {'raw':>5}",
                curses.color_pair(DIM) | curses.A_BOLD)
            for i, r in enumerate(reversed(history[-rows:])):
                put(scr, 6 + i, x,
                    f"{r['date'].replace('T', ' '):<19}  {r['mode']:<18} "
                    f"{r['wpm']:>5.0f} {r['acc']:>5.1f}% {r['raw']:>5.0f}")
        center(scr, h - 2, "any key to go back", curses.color_pair(DIM))
        scr.refresh()
        k = read_key(scr)
        if k != curses.KEY_RESIZE:
            return


def show_settings(scr):
    idx = 0
    typed = "the qx"
    scr.timeout(-1)
    while True:
        scr.erase()
        h, w = scr.getmaxyx()
        y = max(1, h // 2 - len(SETTINGS) // 2 - 5)
        center(scr, y, "settings", curses.color_pair(ACCENT) | curses.A_BOLD)
        x = max(0, (w - 36) // 2)
        for i, (label, key, choices) in enumerate(SETTINGS):
            text = f"{label:<16}‹ {str(CFG[key]):^10} ›"
            attr = curses.color_pair(CURSOR) | curses.A_REVERSE if i == idx else 0
            put(scr, y + 2 + i, x, f" {text} ", attr)

        # live preview with current theme / spacing / cursor
        cell = metrics(h, w)[0]
        sample = "the quick"
        py = y + 3 + len(SETTINGS)
        px = max(0, (w - len(sample) * cell) // 2)
        for i, ch in enumerate(sample):
            if i < len(typed):
                state = "ok" if typed[i] == ch else "bad"
            else:
                state = "cursor" if i == len(typed) else "todo"
            draw_char(scr, py + 1, px + i * cell, ch, state)

        note = py + 6
        center(scr, note, "the terminal's own font & size: ⌘+ / ⌘− to resize,",
               curses.color_pair(DIM))
        center(scr, note + 1, "change the font in your terminal's settings/profile",
               curses.color_pair(DIM))
        center(scr, h - 2, "↑↓ select · ←→ change · r reset · esc back", curses.color_pair(DIM))
        scr.refresh()

        k = read_key(scr)
        label, key, choices = SETTINGS[idx]
        step = 0
        if k in (curses.KEY_UP, "k"):
            idx = (idx - 1) % len(SETTINGS)
        elif k in (curses.KEY_DOWN, "j"):
            idx = (idx + 1) % len(SETTINGS)
        elif k in (curses.KEY_LEFT, "h"):
            step = -1
        elif k in (curses.KEY_RIGHT, "l", " ", "\n", "\r", curses.KEY_ENTER):
            step = 1
        elif k == "r":
            CFG.update(DEFAULTS)
            apply_theme()
        elif k in ("\x1b", "q", "s"):
            save_config()
            return
        if step:
            CFG[key] = choices[(choices.index(CFG[key]) + step) % len(choices)]
            if key == "theme":
                apply_theme()


def menu(scr, state, history):
    scr.timeout(-1)
    while True:
        scr.erase()
        h, w = scr.getmaxyx()
        y = max(1, h // 2 - len(MODES) // 2 - 4)
        center(scr, y, "t y p e r", curses.color_pair(ACCENT) | curses.A_BOLD)
        center(scr, y + 1, "terminal typing practice", curses.color_pair(DIM))
        x = max(0, (w - 30) // 2)
        for i, mode in enumerate(MODES):
            best = best_wpm(history, mode_key(mode, state["punct"]))
            label = f"{mode[0]:<12}{(f'best {best:.0f}' if best else ''):>14}"
            if i == state["idx"]:
                put(scr, y + 3 + i, x, f"> {label} ", curses.color_pair(CURSOR) | curses.A_REVERSE)
            else:
                put(scr, y + 3 + i, x, f"  {label} ")
        p = "on" if state["punct"] else "off"
        put(scr, y + 4 + len(MODES), x, f"  punctuation: {p}", curses.color_pair(DIM))
        center(scr, h - 2, "↑↓ select · enter start · p punctuation · s settings · h history · q quit",
               curses.color_pair(DIM))
        scr.refresh()

        k = read_key(scr)
        if k in (curses.KEY_UP, "k"):
            state["idx"] = (state["idx"] - 1) % len(MODES)
        elif k in (curses.KEY_DOWN, "j"):
            state["idx"] = (state["idx"] + 1) % len(MODES)
        elif isinstance(k, str) and k.isdigit() and 1 <= int(k) <= len(MODES):
            state["idx"] = int(k) - 1
            return MODES[state["idx"]]
        elif k in ("\n", "\r", " ", curses.KEY_ENTER):
            return MODES[state["idx"]]
        elif k == "p":
            state["punct"] = not state["punct"]
        elif k == "h":
            show_history(scr, history)
        elif k == "s":
            show_settings(scr)
        elif k in ("q", "\x1b"):
            raise Quit


def practice(scr, mode, state, history):
    while True:
        result = run_test(scr, mode, state["punct"])
        if result == "menu":
            return
        if result == "restart":
            continue
        if show_results(scr, result, history) == "menu":
            return


def main(scr, start_mode, state):
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    load_config()
    apply_theme()

    history = load_history()
    try:
        if start_mode:
            practice(scr, start_mode, state, history)
        while True:
            practice(scr, menu(scr, state, history), state, history)
    except Quit:
        pass


def cli():
    ap = argparse.ArgumentParser(description="Terminal typing practice.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("-w", "--words", type=int, metavar="N", help="type N random words")
    g.add_argument("-t", "--time", type=int, metavar="SEC", help="timed test")
    g.add_argument("-q", "--quote", action="store_true", help="type a quote")
    ap.add_argument("-p", "--punct", action="store_true", help="add punctuation & capitals")
    args = ap.parse_args()

    start = None
    if args.words:
        start = (f"words {args.words}", "words", args.words)
    elif args.time:
        start = (f"time {args.time}s", "time", args.time)
    elif args.quote:
        start = MODES[-1]
    state = {"idx": 1, "punct": args.punct}
    try:
        curses.wrapper(main, start, state)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    cli()
