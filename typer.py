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
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

os.environ.setdefault("ESCDELAY", "25")  # make Esc respond instantly

HISTORY_FILE = Path.home() / ".typer_history.json"
CONFIG_FILE = Path.home() / ".typer_config.json"
WEAK_FILE = Path.home() / ".typer_weak_words.json"  # {language: {word: weight}}
ERRORS_FILE = Path.home() / ".typer_errors.json"  # {language: {keys, mixups, words}}
SPARK = "▁▂▃▄▅▆▇█"

# theme -> (correct, wrong, untyped, accent, cursor)
THEMES = {
    "classic": ("green", "red", "grey", "yellow", "cyan"),
    "ocean": ("cyan", "magenta", "grey", "blue", "white"),
    "matrix": ("green", "red", "grey", "green", "green"),
    "sunset": ("yellow", "red", "grey", "magenta", "yellow"),
    "mono": ("default", "red", "grey", "default", "default"),
}

# Word lists and quotes live in data files:
#   <data dir>/words/<language>/<list>.txt   one or more words per line
#   <data dir>/quotes/<language>.txt         one quote per line
# Lines starting with # are ignored. Files in the user dir add to / override the built-in ones.
APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
USER_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "typer"
DATA_DIRS = [APP_DIR / "data", USER_DIR]

# used only if no data files can be found at all
FALLBACK_WORDS = "the be to of and a in that have it for not on with he as you do at this".split()
FALLBACK_QUOTE = "The quick brown fox jumps over the lazy dog."


def list_languages():
    langs = {d.name for base in DATA_DIRS if (base / "words").is_dir()
             for d in (base / "words").iterdir() if d.is_dir()}
    return sorted(langs) or ["english"]


def list_wordlists(lang):
    """{list name: path}, sorted small to large ("200", "1k", "5k", "10k", then custom names)."""
    found = {}
    for base in DATA_DIRS:
        folder = base / "words" / lang
        if folder.is_dir():
            for f in folder.glob("*.txt"):
                found[f.stem] = f

    def size(name):
        n = name.lower()
        try:
            return (0, float(n[:-1]) * 1000 if n.endswith("k") else float(n), n)
        except ValueError:
            return (1, 0, n)
    return {k: found[k] for k in sorted(found, key=size)} or {"200": None}


def read_lines(path):
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]


_cache = {}


def load_words(lang, name):
    key = ("words", lang, name)
    if key not in _cache:
        path = list_wordlists(lang).get(name)
        words = [w for ln in read_lines(path) for w in ln.split()] if path else []
        _cache[key] = words or FALLBACK_WORDS
    return _cache[key]


def load_quotes(lang):
    key = ("quotes", lang)
    if key not in _cache:
        quotes = [q for base in DATA_DIRS for q in read_lines(base / "quotes" / f"{lang}.txt")]
        if not quotes and lang != "english":
            quotes = load_quotes("english")
        _cache[key] = quotes or [FALLBACK_QUOTE]
    return _cache[key]


SETTINGS = [  # (label, config key, choices or a function returning them)
    ("language", "language", list_languages),
    ("word list", "wordlist", lambda: list(list_wordlists(CFG["language"]))),
    ("theme", "theme", list(THEMES)),
    ("letter spacing", "letter_spacing", [0, 1, 2]),
    ("line spacing", "line_spacing", [0, 1, 2]),
    ("text width", "width", [40, 48, 56, 64, 72, 80, 96, 120]),
    ("visible lines", "lines", [2, 3, 4, 5, 6]),
    ("cursor", "cursor", ["underline", "block", "none"]),
    ("weak words", "weak_words", ["off", "some", "lots"]),
]
DEFAULTS = {"language": "english", "wordlist": "200", "theme": "classic", "letter_spacing": 0,
            "line_spacing": 0, "width": 72, "lines": 3, "cursor": "underline",
            "weak_words": "some"}
CFG = dict(DEFAULTS)


def choices_for(choices):
    return choices() if callable(choices) else choices


def fix_wordlist():
    """Make sure the selected word list exists for the selected language."""
    lists = list(list_wordlists(CFG["language"]))
    if CFG["wordlist"] not in lists:
        CFG["wordlist"] = "200" if "200" in lists else lists[0]

MODES = [
    ("words 10", "words", 10),
    ("words 25", "words", 25),
    ("words 50", "words", 50),
    ("time 15s", "time", 15),
    ("time 30s", "time", 30),
    ("time 60s", "time", 60),
    ("quote", "quote", None),
]

GREEN, RED, DIM, ACCENT, CURSOR, WARN = 1, 2, 3, 4, 5, 6

# keyboard drawn on the errors screen, by language (anything else uses qwerty)
KEYBOARDS = {
    "qwerty": ["qwertyuiop", "asdfghjkl;", "zxcvbnm,./"],
    "spanish": ["qwertyuiop", "asdfghjklñ", "zxcvbnm,.-"],
    "german": ["qwertzuiopü", "asdfghjklöä", "yxcvbnm,.-"],
    "french": ["azertyuiop", "qsdfghjklm", "wxcvbn,;:!"],
}

# Weak words: every word you mistype gains weight, every clean pass loses some.
# Words with weight are mixed into word/time tests, picked in proportion to their weight.
WEAK_SHARE = {"off": 0.0, "some": 0.2, "lots": 0.4}  # share of words drawn from weak words
WEAK_HIT, WEAK_MAX, WEAK_KEEP = 2, 6, 300
STRIP = ".,;:!?\"'()[]{}“”‘’«»„‚—–-…¡¿"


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
    for label, key, choices in SETTINGS:  # in order, so "word list" sees the loaded language
        if saved.get(key) in choices_for(choices):
            CFG[key] = saved[key]
    if CFG["language"] not in list_languages():
        CFG["language"] = list_languages()[0]
    fix_wordlist()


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
    curses.init_pair(WARN, curses.COLOR_YELLOW, -1)


def cursor_attr():
    style = CFG["cursor"]
    if style == "block":
        return curses.color_pair(CURSOR) | curses.A_REVERSE
    if style == "underline":
        return curses.color_pair(CURSOR) | curses.A_UNDERLINE
    return curses.color_pair(DIM)


def mode_key(mode, punct):
    """History key, e.g. "words 25", "time 30s +punct french 5k", "quote german"."""
    key, lang, wl = mode[0], CFG["language"], CFG["wordlist"]
    if mode[1] == "quote":
        return key if lang == "english" else f"{key} {lang}"
    if punct:
        key += " +punct"
    if (lang, wl) != ("english", "200"):
        key += f" {lang} {wl}"
    return key


def load_weak():
    try:
        data = json.loads(WEAK_FILE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_weak(data):
    try:
        WEAK_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    except OSError:
        pass


def norm_word(w):
    return w.strip(STRIP).lower()


def update_weak(lang, missed, clean):
    """Bump words typed with mistakes, decay words typed cleanly. Returns the new table."""
    data = load_weak()
    table = data.setdefault(lang, {})
    for w in clean - missed:
        if w in table:
            table[w] -= 1
            if table[w] <= 0:
                del table[w]
    for w in missed:
        table[w] = min(WEAK_MAX, table.get(w, 0) + WEAK_HIT)
    if len(table) > WEAK_KEEP:
        keep = sorted(table, key=table.get, reverse=True)[:WEAK_KEEP]
        data[lang] = table = {w: table[w] for w in keep}
    save_weak(data)
    return table


def weak_words(lang):
    """[(word, weight)], heaviest first."""
    table = load_weak().get(lang, {})
    return sorted(((w, n) for w, n in table.items() if isinstance(n, int) and n > 0),
                  key=lambda x: -x[1])


def load_errors():
    try:
        data = json.loads(ERRORS_FILE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def update_errors(lang, t, missed, clean):
    """Add one test's keystrokes and words to the running error stats."""
    data = load_errors()
    d = data.setdefault(lang, {})
    keys, mixups, words = d.setdefault("keys", {}), d.setdefault("mixups", {}), d.setdefault("words", {})
    for ch, n in t.key_hits.items():
        k = keys.setdefault(ch, [0, 0])  # [typed, wrong]
        k[0] += n
        k[1] += t.key_miss.get(ch, 0)
    for (want, got), n in t.mixups.items():
        key = want + got
        mixups[key] = mixups.get(key, 0) + n
    for w in set(missed) | clean:
        rec = words.setdefault(w, [0, 0])  # [attempts, missed]
        rec[0] += 1
        rec[1] += w in missed
    if len(words) > 3000:  # keep missed words, then the most practised ones
        keep = sorted(words, key=lambda w: (words[w][1], words[w][0]), reverse=True)[:3000]
        d["words"] = {w: words[w] for w in keep}
    if len(mixups) > 500:
        d["mixups"] = dict(Counter(mixups).most_common(500))
    try:
        ERRORS_FILE.write_text(json.dumps(data, ensure_ascii=False))
    except OSError:
        pass


def clear_errors(lang):
    for path, loader in ((ERRORS_FILE, load_errors), (WEAK_FILE, load_weak)):
        data = loader()
        if data.pop(lang, None) is not None:
            try:
                path.write_text(json.dumps(data, ensure_ascii=False))
            except OSError:
                pass


def best_wpm(history, key):
    scores = [h["wpm"] for h in history if h["mode"] == key]
    return max(scores) if scores else None


def make_text(mode, punct):
    _, kind, n = mode
    if kind == "quote":
        return random.choice(load_quotes(CFG["language"]))
    count = n if kind == "words" else 250
    pool = load_words(CFG["language"], CFG["wordlist"])
    weak = weak_words(CFG["language"]) if WEAK_SHARE[CFG["weak_words"]] else []
    words = []
    for _ in range(count):
        w = None
        if weak and random.random() < WEAK_SHARE[CFG["weak_words"]]:
            w = random.choices([x for x, _ in weak], [n for _, n in weak])[0]
        if w is None or (words and w == words[-1]):
            w = random.choice(pool)
        words.append(w)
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
        # word index for every character (a space belongs to the word before it)
        self.word_at, i = [], 0
        for ch in self.text:
            self.word_at.append(i)
            i += ch == " "
        self.missed_idx = set()  # words with at least one wrong keystroke, even if fixed
        self.key_hits, self.key_miss, self.mixups = Counter(), Counter(), Counter()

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
        pos = len(self.typed)
        want = self.text[pos]
        # key stats skip presses made while already off track (after an uncorrected
        # mistake), so one slip doesn't count against every key that follows it
        on_track = pos == 0 or self.typed[-1] == self.text[pos - 1]
        if ch == want:
            self.correct_keys += 1
            self.key_hits[want] += 1
        else:
            self.missed_idx.add(self.word_at[pos])
            if on_track:
                self.key_hits[want] += 1
                self.key_miss[want] += 1
                self.mixups[(want, ch)] += 1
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

    def word_report(self):
        """(missed words in order, set of finished words typed without a mistake), normalised."""
        words = self.text.split(" ")
        n = len(self.typed)  # finished words: those followed by a typed space, plus the last at the end
        done = self.text[:n].count(" ") + (n == len(self.text))
        missed, seen = [], set()
        for i in sorted(self.missed_idx):
            w = norm_word(words[i])
            if w and w not in seen:
                seen.add(w)
                missed.append(w)
        clean = {norm_word(words[i]) for i in range(max(done, 0)) if i not in self.missed_idx}
        clean.discard("")
        return missed, clean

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
    cell = 1 + CFG["letter_spacing"]
    lstep = 1 + CFG["line_spacing"]
    cols = max(5, min(CFG["width"], w - 4) // cell)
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
    put(scr, y, x, ch, attr)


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
    missed, clean = t.word_report()
    update_weak(CFG["language"], set(missed), clean)
    update_errors(CFG["language"], t, missed, clean)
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
        if missed:
            shown = " ".join(missed)
            if len(shown) > w - 14:
                shown = shown[:w - 17].rsplit(" ", 1)[0] + " …"
            center(scr, y + 10, f"missed: {shown}", curses.color_pair(RED))
            if CFG["weak_words"] != "off":
                center(scr, y + 11, "these will come up more often until you type them cleanly",
                       curses.color_pair(DIM))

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
            rows = max(1, h - 10)
            x = max(0, (w - 74) // 2)
            put(scr, 5, x, f"{'date':<19}  {'mode':<30} {'wpm':>5} {'acc':>6} {'raw':>5}",
                curses.color_pair(DIM) | curses.A_BOLD)
            for i, r in enumerate(reversed(history[-rows:])):
                put(scr, 6 + i, x,
                    f"{r['date'].replace('T', ' '):<19}  {r['mode']:<30} "
                    f"{r['wpm']:>5.0f} {r['acc']:>5.1f}% {r['raw']:>5.0f}")
        weak = weak_words(CFG["language"])
        if weak:
            line = "weak words: " + " ".join(f"{wd}×{n}" for wd, n in weak[:12])
            if len(line) > w - 4:
                line = line[:w - 6].rsplit(" ", 1)[0] + " …"
            center(scr, h - 4, line, curses.color_pair(RED))
        center(scr, h - 2, "e error stats · any other key to go back", curses.color_pair(DIM))
        scr.refresh()
        k = read_key(scr)
        if k == "e":
            show_errors(scr, history)
        elif k != curses.KEY_RESIZE:
            return


def key_name(ch):
    return "space" if ch == " " else ch


def rate_attr(wrong, total):
    if not total:
        return curses.color_pair(DIM)
    r = wrong / total
    if r < 0.02:
        return curses.color_pair(GREEN)
    if r < 0.06:
        return curses.color_pair(WARN)
    return curses.color_pair(RED) | curses.A_BOLD


def show_errors(scr, history):
    langs = [l for l in list_languages() if l in load_errors()] or [CFG["language"]]
    li = langs.index(CFG["language"]) if CFG["language"] in langs else 0
    confirm = False
    scr.timeout(-1)
    while True:
        lang = langs[li]
        d = load_errors().get(lang, {})
        keys, mixups, words = d.get("keys", {}), d.get("mixups", {}), d.get("words", {})
        weak = dict(weak_words(lang))
        scr.erase()
        h, w = scr.getmaxyx()
        title = f"errors · {lang}" if len(langs) == 1 else f"‹ errors · {lang} ›"
        center(scr, 1, title, curses.color_pair(ACCENT) | curses.A_BOLD)

        total = sum(v[0] for v in keys.values())
        wrong = sum(v[1] for v in keys.values())
        if not total:
            center(scr, h // 2, "no errors recorded yet - finish a test first", curses.color_pair(DIM))
        else:
            accs = [r["acc"] for r in history[-40:]]
            spark = sparkline(accs, 40) if len(accs) > 1 else ""
            center(scr, 3, f"{total:,} keys typed · {wrong:,} wrong · error rate {100 * wrong / total:.1f}%")
            if spark:
                center(scr, 4, f"accuracy, last {len(accs)} tests  {spark}  "
                               f"{min(accs):.0f}–{max(accs):.0f}%", curses.color_pair(DIM))

            # keyboard heatmap: letters merged with their capitals
            merged = {}
            for ch, (n, bad) in keys.items():
                m = merged.setdefault(ch.lower(), [0, 0])
                m[0] += n
                m[1] += bad
            rows = KEYBOARDS.get(lang, KEYBOARDS["qwerty"])
            kw = 5
            kx = max(0, (w - (max(map(len, rows)) * kw + 4)) // 2)
            y = 6
            for r, row in enumerate(rows):
                for i, ch in enumerate(row):
                    n, bad = merged.get(ch, (0, 0))
                    x = kx + r * 2 + i * kw
                    attr = rate_attr(bad, n)
                    put(scr, y, x, f"[{ch:^3}]", attr)
                    put(scr, y + 1, x, f"{100 * bad / n:>3.0f}%" if n else "  · ", attr)
                y += 2
            n, bad = merged.get(" ", (0, 0))
            bar = f"[{'space':^19}]"
            put(scr, y, kx + 10, bar, rate_attr(bad, n))
            if n:
                put(scr, y, kx + 10 + len(bar) + 1, f"{100 * bad / n:.0f}%", rate_attr(bad, n))
            put(scr, y + 1, kx, "under 2%", curses.color_pair(GREEN))
            put(scr, y + 1, kx + 10, "2–6%", curses.color_pair(WARN))
            put(scr, y + 1, kx + 16, "over 6% of presses wrong", curses.color_pair(RED))

            # three columns: worst keys, mix-ups, missed words
            y += 3
            room = max(0, h - y - 5)
            colw = 26
            cx = max(0, (w - 3 * colw) // 2)
            worst = sorted(((ch, v) for ch, v in keys.items() if v[0] >= 10 and v[1]),
                           key=lambda x: x[1][1] / x[1][0], reverse=True)[:room]
            put(scr, y, cx, "worst keys", curses.color_pair(DIM) | curses.A_BOLD)
            for i, (ch, (n, bad)) in enumerate(worst):
                put(scr, y + 1 + i, cx, f"{key_name(ch):<6}{100 * bad / n:>5.1f}%  {bad}/{n}", rate_attr(bad, n))
            mix = Counter(mixups).most_common(room)
            put(scr, y, cx + colw, "mix-ups (wanted → typed)", curses.color_pair(DIM) | curses.A_BOLD)
            for i, (pair, n) in enumerate(mix):
                put(scr, y + 1 + i, cx + colw, f"{key_name(pair[0]):>5} → {key_name(pair[1:]):<6}{n:>4}×")
            missed = sorted(((wd, v) for wd, v in words.items() if v[1]),
                            key=lambda x: (x[1][1], x[1][1] / x[1][0]), reverse=True)[:room]
            put(scr, y, cx + 2 * colw, "most missed  (* weak)" if weak else "most missed words", curses.color_pair(DIM) | curses.A_BOLD)
            for i, (wd, (n, bad)) in enumerate(missed):
                mark = "*" if wd in weak else " "
                put(scr, y + 1 + i, cx + 2 * colw, f"{wd[:12]:<12}{bad:>3}/{n:<4}{mark}",
                    curses.color_pair(RED) if wd in weak else 0)

        if confirm:
            center(scr, h - 2, f"clear all error stats and weak words for {lang}? y/n",
                   curses.color_pair(RED) | curses.A_BOLD)
        else:
            hint = "←→ language · " if len(langs) > 1 else ""
            center(scr, h - 2, f"{hint}c clear · any other key to go back", curses.color_pair(DIM))
        scr.refresh()

        k = read_key(scr)
        if k == curses.KEY_RESIZE:
            continue
        if confirm:
            confirm = False
            if k in ("y", "Y"):
                clear_errors(lang)
            continue
        if k in (curses.KEY_LEFT, "h"):
            li = (li - 1) % len(langs)
        elif k in (curses.KEY_RIGHT, "l"):
            li = (li + 1) % len(langs)
        elif k == "c" and total:
            confirm = True
        else:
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
        sample = "the quick brown fox"
        py = y + 3 + len(SETTINGS)
        px = max(0, (w - len(sample) * cell) // 2)
        for i, ch in enumerate(sample):
            if i < len(typed):
                state = "ok" if typed[i] == ch else "bad"
            else:
                state = "cursor" if i == len(typed) else "todo"
            draw_char(scr, py + 1, px + i * cell, ch, state)

        center(scr, py + 3, "font & text size come from your terminal (⌘+ / ⌘− to resize)",
               curses.color_pair(DIM))
        home = str(USER_DIR).replace(str(Path.home()), "~", 1)
        center(scr, py + 4, f"add your own word lists & quotes in {home}/words and {home}/quotes",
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
            if CFG["language"] not in list_languages():
                CFG["language"] = list_languages()[0]
            fix_wordlist()
            apply_theme()
        elif k in ("\x1b", "q", "s"):
            save_config()
            return
        if step:
            options = choices_for(choices)
            pos = options.index(CFG[key]) if CFG[key] in options else 0
            CFG[key] = options[(pos + step) % len(options)]
            if key == "language":
                fix_wordlist()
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
        put(scr, y + 5 + len(MODES), x, f"  language:    {CFG['language']} · {CFG['wordlist']}",
            curses.color_pair(DIM))
        center(scr, h - 2, "↑↓ select · enter start · p punctuation · s settings · h history · e errors · q quit",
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
        elif k == "e":
            show_errors(scr, history)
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
    for key in ("language", "wordlist"):  # command-line overrides
        if state.get(key):
            CFG[key] = state[key]
    fix_wordlist()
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
    ap.add_argument("-l", "--lang", metavar="LANG", help="language, e.g. english, spanish")
    ap.add_argument("-L", "--list", metavar="LIST", help="word list, e.g. 200, 1k, 5k, 10k")
    ap.add_argument("--languages", action="store_true", help="show languages & word lists, then exit")
    args = ap.parse_args()

    if args.languages:
        for lang in list_languages():
            print(f"{lang:<12} {', '.join(list_wordlists(lang))}")
        print(f"\nAdd your own in {USER_DIR}/words/<language>/<list>.txt and {USER_DIR}/quotes/<language>.txt")
        return
    if args.lang and args.lang not in list_languages():
        ap.error(f"unknown language '{args.lang}'. Available: {', '.join(list_languages())}")
    if args.list:
        lang = args.lang or "english"
        if args.list not in list_wordlists(lang):
            ap.error(f"no word list '{args.list}' for {lang}. Available: {', '.join(list_wordlists(lang))}")

    start = None
    if args.words:
        start = (f"words {args.words}", "words", args.words)
    elif args.time:
        start = (f"time {args.time}s", "time", args.time)
    elif args.quote:
        start = MODES[-1]
    state = {"idx": 1, "punct": args.punct, "language": args.lang,
             "wordlist": args.list or ("200" if args.lang else None)}
    try:
        curses.wrapper(main, start, state)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    cli()
