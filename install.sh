#!/bin/sh
# Install typer (macOS / Linux):
#   curl -fsSL https://raw.githubusercontent.com/YOUR_GITHUB_USERNAME/typer/main/install.sh | sh
set -eu

REPO="${TYPER_REPO:-YOUR_GITHUB_USERNAME/typer}"
BIN_DIR="${TYPER_BIN_DIR:-$HOME/.local/bin}"

case "$(uname -s)" in
  Darwin) os=macos ;;
  Linux) os=linux ;;
  *) echo "typer: unsupported OS '$(uname -s)'. On Windows, use install.ps1." >&2; exit 1 ;;
esac

case "$(uname -m)" in
  x86_64 | amd64) arch=x86_64 ;;
  arm64 | aarch64) arch=arm64 ;;
  *) echo "typer: unsupported CPU '$(uname -m)'." >&2; exit 1 ;;
esac

url="https://github.com/$REPO/releases/latest/download/typer-$os-$arch"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT

echo "Downloading typer for $os-$arch..."
if ! curl -fSL --progress-bar "$url" -o "$tmp"; then
  echo "typer: download failed: $url" >&2
  exit 1
fi

mkdir -p "$BIN_DIR"
chmod +x "$tmp"
mv "$tmp" "$BIN_DIR/typer"
echo "Installed typer to $BIN_DIR/typer"

case ":$PATH:" in
  *":$BIN_DIR:"*) echo "Run it with: typer" ;;
  *)
    echo
    echo "$BIN_DIR is not on your PATH. Add this line to ~/.zshrc or ~/.bashrc:"
    echo "  export PATH=\"$BIN_DIR:\$PATH\""
    echo "Then open a new terminal and run: typer"
    ;;
esac
