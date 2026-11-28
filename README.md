# typer

A minimal typing practice app for the terminal, in several languages.
No dependencies beyond Python's standard library.

![Typing a test](screenshots/typing.svg)

## Features

- **Test modes**: 10 / 25 / 50 words, 15 / 30 / 60 second timed tests, or quotes
- **Languages & word lists**: English, Spanish, French, and German, each with the 200 / 1k / 5k / 10k most common words. You can add your own languages, word lists, and quotes
- **Punctuation mode**: adds capitals and punctuation to word tests
- **Live feedback**: correct letters turn green, mistakes red, and missed spaces show as `_`
- **Results**: WPM, raw WPM, accuracy, errors, a WPM-over-time sparkline, and the words you missed
- **Weak-word practice**: words you mistype show up more often in later tests. Each clean pass makes a word less likely, until it drops off the list. Set it to off / some / lots in settings, and see your list in history
- **Error stats** (`e` in the menu): your overall error rate and accuracy trend, a keyboard heatmap of error rate per key (QWERTY, QWERTZ or AZERTY depending on the language), your worst keys, common mix-ups (for example `e → r`), and your most-missed words. Kept per language
- **Personal bests and history**: saved between runs, shown per mode
- **Themes and layout settings**: classic, ocean, matrix, sunset, mono; adjustable letter and line spacing, text width, visible lines, and cursor style

## Install

One command, no Python needed:

**macOS / Linux**
```sh
curl -fsSL https://raw.githubusercontent.com/felixvo/typer/main/install.sh | sh
```

**Windows (PowerShell)**
```powershell
irm https://raw.githubusercontent.com/felixvo/typer/main/install.ps1 | iex
```

Then run `typer`. You can also download a build yourself from the
[Releases](https://github.com/felixvo/typer/releases/latest) page.

<details>
<summary>Run from source with Python instead</summary>

Requires Python 3.8+. macOS and Linux work out of the box. On Windows, run
`pip install windows-curses` first.

```sh
git clone https://github.com/felixvo/typer.git
cd typer
python3 typer.py
```
</details>

<details>
<summary>Uninstall</summary>

macOS / Linux: `rm -rf ~/.local/share/typer ~/.local/bin/typer`.
Windows: delete `%LOCALAPPDATA%\Programs\typer`.
Your history, settings and weak words are in `~/.typer_history.json`, `~/.typer_config.json` and `~/.typer_weak_words.json`.
</details>

## Usage

Jump straight into a test:

```sh
typer --time 60     # 60-second test
typer --words 25    # 25 random words
typer --quote       # a short quote
typer -w 50 -p      # 50 words with punctuation & capitals
typer -l spanish -L 1k   # Spanish, 1000 most common words
typer --languages   # list available languages & word lists
```

## Keys

| Where    | Key              | Action                      |
|----------|------------------|-----------------------------|
| Menu     | `↑` `↓` / `j` `k` | choose mode                 |
|          | `enter` / `1`–`7` | start                       |
|          | `p`              | toggle punctuation          |
|          | `s`              | settings                    |
|          | `h`              | history                     |
|          | `e`              | error stats                 |
|          | `q`              | quit                        |
| Test     | `backspace`      | delete a character          |
|          | `ctrl+w`         | delete a word               |
|          | `tab`            | restart with new text       |
|          | `esc`            | back to menu                |
| Results  | `enter` / `tab`  | go again                    |
|          | `esc`            | menu                        |
| Errors   | `←` `→`          | switch language             |
|          | `c`              | clear stats for a language  |

## Screenshots

| Menu | Results |
|------|---------|
| ![Menu](screenshots/menu.svg) | ![Results](screenshots/results.svg) |

| Settings | History |
|----------|---------|
| ![Settings](screenshots/settings.svg) | ![History](screenshots/history.svg) |

**Error stats**: a heatmap of error rate per key, your worst keys, common mix-ups, and your most-missed words

![Error stats](screenshots/errors.svg)

## Languages & word lists

Choose a language and word list in **settings** (`s`), or with `--lang` / `--list`.

| Language | Word lists        | Quotes |
|----------|-------------------|--------|
| english  | 200, 1k, 5k, 10k  | yes    |
| spanish  | 200, 1k, 5k, 10k  | yes    |
| french   | 200, 1k, 5k, 10k  | yes    |
| german   | 200, 1k, 5k, 10k  | yes    |

A word list such as `1k` contains the 1,000 most common words in that language.

### Add your own

Word lists and quotes are plain text files. Put your own in `~/.config/typer/`
(or `$XDG_CONFIG_HOME/typer/`), using the same layout as the built-in [`data/`](data) folder:

```
~/.config/typer/
├── words/
│   ├── english/
│   │   └── programming.txt     # new word list for an existing language
│   └── vietnamese/
│       └── basic.txt           # a whole new language
└── quotes/
    ├── english.txt             # added to the built-in English quotes
    └── vietnamese.txt
```

- **Word lists**: words separated by spaces or new lines.
- **Quotes**: one quote per line.
- Lines starting with `#` are ignored.
- A file with the same name as a built-in list replaces it.
- A language with no quotes file uses the English quotes.

New lists show up in settings the next time you start typer.

## Data

- `~/.typer_history.json`: your results (the last 500 are kept)
- `~/.typer_config.json`: your settings
- `~/.typer_errors.json`: keystroke and word error counts, per language, for the error stats screen
- `~/.typer_weak_words.json`: words you've mistyped, per language, with a weight from 1 to 6 (delete it to start over)

Delete either file to reset it.

## Credits

The 200 / 1k / 5k / 10k word lists are derived from
[FrequencyWords](https://github.com/hermitdave/FrequencyWords) by Hermit Dave
(built from OpenSubtitles 2018, licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).
They were filtered with the
[LDNOOBW](https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words) lists.
Regenerate them with `python3 tools/build_wordlists.py`.

## Tips

The font and text size come from your terminal. Use ⌘+ / ⌘− (macOS) or your
terminal's settings to make the text bigger or smaller.
