#!/usr/bin/env python3
"""Regenerate data/words/<language>/{200,1k,5k,10k}.txt from frequency lists.

Source: FrequencyWords by Hermit Dave (OpenSubtitles 2018), content licensed CC BY-SA 4.0
        https://github.com/hermitdave/FrequencyWords
Filtered with the LDNOOBW bad-word lists (CC BY 4.0)
        https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words

Usage: python3 tools/build_wordlists.py
"""
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FREQ = "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/{c}/{c}_50k.txt"
BAD = ("https://raw.githubusercontent.com/LDNOOBW/"
       "List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words/master/{c}")

LANGS = {"english": "en", "spanish": "es", "french": "fr", "german": "de"}
SIZES = {"200": 200, "1k": 1000, "5k": 5000, "10k": 10000}

SINGLE_LETTERS = {"en": {"a", "i"}, "es": {"a", "o", "e", "u", "y"}, "fr": {"a", "y", "à"}, "de": set()}
EXTRA_DROP = {
    "en": {"don", "didn", "doesn", "isn", "wasn", "aren", "weren", "couldn", "wouldn",
           "shouldn", "hasn", "haven", "hadn", "ain", "ll", "ve", "re", "em", "ya", "yo"},
}
VOWELS = set("aeiouyàáâäãåæèéêëìíîïòóôöõøùúûüýÿœ")


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8")


def first_names():
    """Common first names that aren't also ordinary lowercase words (uses macOS/BSD dict files)."""
    names, words = Path("/usr/share/dict/propernames"), Path("/usr/share/dict/words")
    if not names.exists():
        return set()
    lower = {w for w in words.read_text().split() if w.islower()} if words.exists() else set()
    return {n.lower() for n in names.read_text().split()} - lower


def build(lang, code, names):
    bad = {w.strip().lower() for w in fetch(BAD.format(c=code)).splitlines() if " " not in w.strip()}
    drop = bad | names | EXTRA_DROP.get(code, set())
    out, seen = [], set()
    for line in fetch(FREQ.format(c=code)).splitlines():
        w = line.split(" ")[0].lower()
        if (not w.isalpha() or w in seen or w in drop or not set(w) & VOWELS
                or (len(w) == 1 and w not in SINGLE_LETTERS[code])):
            continue
        seen.add(w)
        out.append(w)
        if len(out) == max(SIZES.values()):
            break

    folder = ROOT / "data" / "words" / lang
    folder.mkdir(parents=True, exist_ok=True)
    for name, n in SIZES.items():
        header = (f"# {lang}: top {n} words. Source: FrequencyWords by Hermit Dave (CC BY-SA 4.0),\n"
                  f"# filtered. Regenerate with tools/build_wordlists.py\n")
        (folder / f"{name}.txt").write_text(header + "\n".join(out[:n]) + "\n", encoding="utf-8")
    print(f"{lang}: {len(out)} words")


if __name__ == "__main__":
    names = first_names()
    for lang, code in LANGS.items():
        build(lang, code, names)
