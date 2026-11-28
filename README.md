# typer

A minimal typing practice app for the terminal.
A single Python file with no dependencies.

![Typing a test](screenshots/typing.svg)

## Features

- **Test modes**: 10 / 25 / 50 words, 15 / 30 / 60 second timed tests, or quotes
- **Punctuation mode**: adds capitals and punctuation to word tests
- **Live feedback**: correct letters turn green, mistakes red, and missed spaces show as `_`
- **Results**: WPM, raw WPM, accuracy, errors, and a WPM-over-time sparkline
- **Personal bests and history**: saved between runs, shown per mode
- **Themes and layout settings**: classic, ocean, matrix, sunset, mono; adjustable letter and line spacing, text width, visible lines, and cursor style

## Install

One command, no Python needed:

**macOS / Linux**
```sh
curl -fsSL https://raw.githubusercontent.com/YOUR_GITHUB_USERNAME/typer/main/install.sh | sh
```

**Windows (PowerShell)**
```powershell
irm https://raw.githubusercontent.com/YOUR_GITHUB_USERNAME/typer/main/install.ps1 | iex
```

Then run `typer`. You can also download a binary yourself from the
[Releases](https://github.com/YOUR_GITHUB_USERNAME/typer/releases/latest) page.

<details>
<summary>Run from source with Python instead</summary>

Requires Python 3.8+. macOS and Linux work out of the box. On Windows, run
`pip install windows-curses` first.

```sh
git clone https://github.com/YOUR_GITHUB_USERNAME/typer.git
cd typer
python3 typer.py
```
</details>

<details>
<summary>Uninstall</summary>

macOS / Linux: `rm ~/.local/bin/typer`. Windows: delete `%LOCALAPPDATA%\Programs\typer`.
Your history and settings are in `~/.typer_history.json` and `~/.typer_config.json`.
</details>

## Usage

Jump straight into a test:

```sh
typer --time 60     # 60-second test
typer --words 25    # 25 random words
typer --quote       # a short quote
typer -w 50 -p      # 50 words with punctuation & capitals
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

The font and text size come from your terminal. Use ⌘+ / ⌘− (macOS) or your
terminal's settings to make the text bigger or smaller.
