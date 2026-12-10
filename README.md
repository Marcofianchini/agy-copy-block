# agy-copy-block

[![CI](https://github.com/Marcofianchini/agy-copy-block/actions/workflows/ci.yml/badge.svg)](https://github.com/Marcofianchini/agy-copy-block/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#install)

**Deterministic, zero-token code-block extraction for the [Google Antigravity CLI (`agy`)](https://antigravity.google/product/antigravity-cli/).**

Extract and copy clean, unpadded fenced blocks (`bash`, `markdown`, `python`, `json`, `sql`, untagged, etc.) from the agent's **final response** directly inside `agy` via `!cb` / `!copy-block` — no broken line wraps, no trailing TUI spaces, and no LLM round-trip.

## Why?

Copying commands or handoff blocks out of a terminal TUI has three recurring pain points:
1. Mouse-selecting wrapped lines inserts hard newlines or leading TUI padding.
2. Built-in `/copy` copies the **entire** assistant response, with no code-block selection or filtering.
3. Antigravity plugins can only add model-executed `/skills`, not deterministic slash commands — so plugin-based copiers burn tokens, add latency, and can misfire.

`agy-copy-block` runs directly in `agy`'s `!` shell mode, reads the active conversation's full transcript from disk in milliseconds, and copies the exact block cleanly.

| Approach | Zero LLM tokens / instant | Select individual blocks | Clean unwrap (no TUI padding) | Works on >4 KB replies & nested markdown | Works over SSH / Docker / tmux |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Mouse copy in TUI | Yes | Manual | No | Yes | Yes |
| Built-in `/copy` | Yes | No (whole reply) | Yes | Yes | Partial |
| LLM `/skill` plugins | No | Unreliable | Usually | Depends on model | Depends |
| **`!cb` (`agy-copy-block`)** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** |

## Install

Requires **Python 3.9+** (standard library only, zero external dependencies).

### One-line install
```bash
curl -fsSL https://raw.githubusercontent.com/Marcofianchini/agy-copy-block/main/install.sh | bash
```

### From a local clone or release archive
```bash
git clone https://github.com/Marcofianchini/agy-copy-block.git
cd agy-copy-block
./install.sh            # installs copy-block, agy-cb, and conflict-safe cb
```

> **Alias safety (`cb`):** `install.sh` always installs `copy-block` and `agy-cb`. It only creates the short `cb` symlink if no other `cb` command (such as Homebrew's `clipboard`) is already on your `PATH`, and `--uninstall` never removes a third-party `cb`. Pass `--no-cb-alias` to skip `cb` explicitly.

To install elsewhere or uninstall:
```bash
./install.sh --prefix /usr/local/bin
./install.sh --uninstall
```

Make sure `~/.local/bin` is on your `PATH`.

## Usage (inside `agy`)

```bash
!cb                     # 1 block: copies immediately; multiple: lists them
!cb 2                   # copy block #2
!cb last                # copy the last block
!cb -p 1                # print raw block to stdout (zero stderr noise; great for piping)
!cb --list              # list detected blocks without copying
!cb -s                  # filter to shell/script blocks only
!cb -l markdown,py      # filter by language(s) (aliases: md, py, yml, js, ts, txt)
!cb --nested            # also expose inner blocks nested inside markdown/text blocks
!cb --strip-prompt 1    # strip leading "$ " shell prompts before copying
!cb -m 2                # 2nd most recent turn's final response
!cb -c a1b2c3d4         # target a specific conversation (full UUID or prefix)
!cb -i                  # interactive picker (fzf if installed, else numbered prompt)
```

(`!copy-block`, `!agy-cb`, and `!cb` are identical.)

### Example
```text
> !cb
conversation a1b2c3d4
[1] (bash, 18L) sudo bash -euo pipefail -c '
[2] (bash, 1L) sudo bash ./cleanup.sh
-> copy-block N  (or: copy-block last)

> !cb 1
conversation a1b2c3d4
copied [1] (bash, 18L) via osc52 (also saved to ~/.cache/agy-copy-block/last): sudo bash -euo pipefail -c '
```

## How It Works

- **Reads the full transcript, fast:** Prefers `transcript_full.jsonl` over compact `transcript.jsonl` (which truncates long responses at ~4 KB). Streams backwards from EOF in chunks (~65 ms even on 15 MB+ / 10k-line conversations).
- **Turn-accurate final response:** Groups by `USER_INPUT` turns and selects the final non-tool `PLANNER_RESPONSE` per turn — ignoring commands run by the agent and intermediate background-task wait messages. If the latest reply has no blocks, it automatically hints which recent `-m K` turn does.
- **Active conversation detection:** Walks parent PIDs (via `/proc/<pid>/fd` on Linux and `ps`/`lsof` on macOS) to read the enclosing `agy` process's own `cli-*.log` (multi-instance safe), falling back to `~/.gemini/antigravity-cli/cli.log` (reverse-scanned with no byte cap), then to the most recently modified transcript. Override anytime with `-c <id>` or `COPY_BLOCK_CONVERSATION=<id>`.
- **Complete Markdown fence parser:** Includes **all** fenced blocks (` ``` ` and ` ~~~ `) by default (coding and non-coding alike). Preserves intentional indentation on column-0 fences, cleanly dedents indented list/blockquote fences (`> `), and uses lookahead-balanced nested-fence tracking so `markdown`/`text` handoff blocks containing inner ` ```bash ... ``` ` snippets stay intact.
- **Clipboard strategy:** Tries native tools first (`pbcopy` on macOS, `wl-copy` on Wayland, `xclip`/`xsel` when `DISPLAY` is set, `termux-clipboard-set`, `clip.exe` / UTF-8 PowerShell `Set-Clipboard` on Windows/WSL — with `DEVNULL` stdio and timeouts so X11/Wayland daemons never hang), then `tmux load-buffer -w`, then OSC 52 (only to `/dev/tty` or a real TTY, never polluting piped stdout).

## Terminal & Clipboard Notes

- **Headless Linux / SSH / Docker containers:** When no native clipboard tool is available, `copy-block` emits an **OSC 52** escape sequence directly to `/dev/tty` and also saves the block to a private owner-only file (`~/.cache/agy-copy-block/last`, mode `0600`; override with `COPY_BLOCK_LAST_FILE`).
- **tmux:** Enable `set -g set-clipboard on` (or `external`) in `~/.tmux.conf`.
- **Very large blocks (>75 KB):** Some terminals truncate OSC 52 payloads above ~75 KB; `copy-block` prints a warning when this threshold is exceeded — use `!cb -p N` or read `~/.cache/agy-copy-block/last`.

## Privacy & Security

- 100% local execution, zero network calls, zero third-party packages.
- Fallback cache file is written atomically inside a `0700` directory with `0600` (owner-only) permissions so copied commands/tokens are never world-readable.

## Compatibility & Testing

Tested against `agy` 1.5.x transcript/log layouts on Linux and macOS (Python 3.9–3.13). Because `agy` does not yet expose a public CLI API for active-conversation metadata, future `agy` releases that change log or transcript formats may require an update.

```bash
python3 -m unittest -v tests/test_copy_block.py
```

## License

[MIT](LICENSE)
