#!/bin/sh
# Install typer (macOS / Linux):
#   curl -fsSL https://raw.githubusercontent.com/felixvo/typer/main/install.sh | sh
set -eu

REPO="${TYPER_REPO:-felixvo/typer}"
BIN_DIR="${TYPER_BIN_DIR:-$HOME/.local/bin}"
APP_DIR="${TYPER_APP_DIR:-$HOME/.local/share/typer}"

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

url="${TYPER_URL:-https://github.com/$REPO/releases/latest/download/typer-$os-$arch.tar.gz}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

echo "Downloading typer for $os-$arch..."
if ! curl -fSL --progress-bar "$url" -o "$tmp/typer.tar.gz"; then
  echo "typer: download failed: $url" >&2
  exit 1
fi
tar -xzf "$tmp/typer.tar.gz" -C "$tmp"
if [ ! -x "$tmp/typer/typer" ]; then
  echo "typer: unexpected archive contents" >&2
  exit 1
fi

# replace any previous install (only if APP_DIR really is one), then add a launcher to BIN_DIR
if [ -e "$APP_DIR" ] && [ ! -x "$APP_DIR/typer" ]; then
  echo "typer: $APP_DIR exists but isn't a typer install; not touching it" >&2
  exit 1
fi
rm -rf "$APP_DIR"
mkdir -p "$(dirname "$APP_DIR")" "$BIN_DIR"
mv "$tmp/typer" "$APP_DIR"
rm -f "$BIN_DIR/typer"
printf '#!/bin/sh\nexec "%s/typer" "$@"\n' "$APP_DIR" > "$BIN_DIR/typer"
chmod +x "$BIN_DIR/typer"
echo "Installed typer to $APP_DIR (launcher: $BIN_DIR/typer)"

case ":$PATH:" in
  *":$BIN_DIR:"*) echo "Run it with: typer" ;;
  *)
    echo
    echo "$BIN_DIR is not on your PATH. Add this line to ~/.zshrc or ~/.bashrc:"
    echo "  export PATH=\"$BIN_DIR:\$PATH\""
    echo "Then open a new terminal and run: typer"
    ;;
esac
