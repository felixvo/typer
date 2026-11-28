# typer

A minimal typing practice app for the terminal, with big, easy-to-read text.
A single Python file with no dependencies.

![Typing a test](screenshots/typing.svg)

## Features

- **Big text**: letters are drawn about 3× the size of normal terminal text
- **Test modes**: 10 / 25 / 50 words, 15 / 30 / 60 second timed tests, or quotes
- **Punctuation mode**: adds capitals and punctuation to word tests
- **Live feedback**: correct letters turn green, mistakes red, and missed spaces show as `_`
- **Results**: WPM, raw WPM, accuracy, errors, and a WPM-over-time sparkline
- **Personal bests and history**: saved between runs, shown per mode
- **Themes and layout settings**: classic, ocean, matrix, sunset, mono; adjustable letter and line spacing, visible lines, and cursor style

## Install & run

Requires Python 3.8+. macOS and Linux work out of the box. On Windows, run
`pip install windows-curses` first.

```sh
git clone https://github.com/<your-username>/typer.git
cd typer
python3 typer.py
```

Jump straight into a test:

```sh
python3 typer.py --time 60     # 60-second test
python3 typer.py --words 25    # 25 random words
python3 typer.py --quote       # a short quote
python3 typer.py -w 50 -p      # 50 words with punctuation & capitals
```

## Keys

| Where    | Key              | Action                      |
|----------|------------------|-----------------------------|
| Menu     | `↑` `↓` / `j` `k` | choose mode                 |
|          | `enter` / `1`–`7` | start                       |
|          | `p`              | toggle punctuation          |
|          | `s`              | settings                    |
|          | `h`              | history                     |
|          | `q`              | quit                        |
| Test     | `backspace`      | delete a character          |
|          | `ctrl+w`         | delete a word               |
|          | `tab`            | restart with new text       |
|          | `esc`            | back to menu                |
| Results  | `enter` / `tab`  | go again                    |
|          | `esc`            | menu                        |

## Screenshots

| Menu | Results |
|------|---------|
| ![Menu](screenshots/menu.svg) | ![Results](screenshots/results.svg) |

| Settings | History |
|----------|---------|
| ![Settings](screenshots/settings.svg) | ![History](screenshots/history.svg) |

## Data

- `~/.typer_history.json`: your results (the last 500 are kept)
- `~/.typer_config.json`: your settings

Delete either file to reset it.

## Tips

The big letters are drawn by the app itself. The terminal's own font and font size
are set in your terminal (⌘+ / ⌘− on macOS). If the text doesn't fit, make the
window wider or zoom out.
