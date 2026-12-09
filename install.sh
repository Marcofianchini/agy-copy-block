#!/usr/bin/env bash
# Installs copy-block (+ `cb` alias) into ~/.local/bin (override with PREFIX_BIN).
set -euo pipefail
bin="${PREFIX_BIN:-$HOME/.local/bin}"; here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$bin"; install -m 0755 "$here/copy-block" "$bin/copy-block"; ln -sf copy-block "$bin/cb"
echo "installed: $bin/copy-block (alias: cb)"
case ":$PATH:" in *":$bin:"*) ;; *) echo "note: add $bin to PATH";; esac
