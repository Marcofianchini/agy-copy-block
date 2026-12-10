#!/usr/bin/env bash
# Install or uninstall agy-copy-block (`copy-block`, `agy-cb`, and conflict-safe `cb`).
#
# Local install:
#   ./install.sh [--prefix DIR] [--no-cb-alias]
#
# Remote one-liner:
#   curl -fsSL https://raw.githubusercontent.com/Marcofianchini/agy-copy-block/main/install.sh | bash
#
# Uninstall:
#   ./install.sh --uninstall [--prefix DIR]
set -euo pipefail

REPO="${AGY_COPY_BLOCK_REPO:-Marcofianchini/agy-copy-block}"
REF="${AGY_COPY_BLOCK_REF:-main}"
BIN_DIR="${PREFIX_BIN:-$HOME/.local/bin}"
ACTION="install"
WANT_CB_ALIAS=1

while [ $# -gt 0 ]; do
  case "$1" in
    --uninstall)    ACTION="uninstall"; shift ;;
    --prefix)       BIN_DIR="$2"; shift 2 ;;
    --ref)          REF="$2"; shift 2 ;;
    --no-cb-alias)  WANT_CB_ALIAS=0; shift ;;
    -h|--help)
      sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

is_our_cb_link() {
  [ -L "$1" ] && [ "$(readlink "$1")" = "copy-block" ]
}

if [ "$ACTION" = "uninstall" ]; then
  rm -f "$BIN_DIR/copy-block" "$BIN_DIR/agy-cb"
  if is_our_cb_link "$BIN_DIR/cb"; then
    rm -f "$BIN_DIR/cb"
    echo "uninstalled: $BIN_DIR/copy-block, $BIN_DIR/agy-cb, $BIN_DIR/cb"
  else
    echo "uninstalled: $BIN_DIR/copy-block, $BIN_DIR/agy-cb"
  fi
  exit 0
fi

# Verify Python 3.9+
if ! command -v python3 >/dev/null 2>&1; then
  echo "error: python3 is required (3.9+)" >&2
  exit 1
fi
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || {
  echo "error: python3 >= 3.9 is required" >&2
  exit 1
}

mkdir -p "$BIN_DIR"

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/copy-block" ]; then
  install -m 0755 "$SCRIPT_DIR/copy-block" "$BIN_DIR/copy-block"
else
  URL="https://raw.githubusercontent.com/${REPO}/${REF}/copy-block"
  TMP="$(mktemp)"
  trap 'rm -f "$TMP"' EXIT
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$URL" -o "$TMP"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$TMP" "$URL"
  else
    echo "error: curl or wget is required for remote install" >&2
    exit 1
  fi
  head -n 1 "$TMP" | grep -q "python3" || {
    echo "error: downloaded file from $URL does not look like copy-block" >&2
    exit 1
  }
  install -m 0755 "$TMP" "$BIN_DIR/copy-block"
fi

ln -sf copy-block "$BIN_DIR/agy-cb"
ALIASES="agy-cb"

if [ "$WANT_CB_ALIAS" -eq 1 ]; then
  EXISTING_CB=""
  if [ -e "$BIN_DIR/cb" ] && ! is_our_cb_link "$BIN_DIR/cb"; then
    EXISTING_CB="$BIN_DIR/cb"
  elif FOUND="$(command -v cb 2>/dev/null || true)"; then
    if [ -n "$FOUND" ] && [ "$FOUND" != "$BIN_DIR/cb" ] && ! is_our_cb_link "$FOUND"; then
      EXISTING_CB="$FOUND"
    fi
  fi

  if [ -n "$EXISTING_CB" ]; then
    echo "note: skipped 'cb' alias (existing command at $EXISTING_CB); use 'copy-block' or 'agy-cb'"
  else
    ln -sf copy-block "$BIN_DIR/cb"
    ALIASES="agy-cb, cb"
  fi
fi

echo "installed: $BIN_DIR/copy-block (aliases: $ALIASES)"
python3 "$BIN_DIR/copy-block" --version
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "note: add $BIN_DIR to your PATH (e.g., export PATH=\"$BIN_DIR:\$PATH\")" ;;
esac
