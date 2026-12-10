# Changelog

## v2.3.0
- **Prevented Linux X11/Wayland hangs & locale crashes:** Clipboard subprocesses now pass raw UTF-8 bytes with `stdout=DEVNULL`, `stderr=DEVNULL`, and a 5s timeout so `xclip`/`wl-copy` daemons cannot hang `!copy-block` pipes and `LANG=C` containers cannot hit `UnicodeEncodeError`.
- **Clean piped fallback (no stdout garbage):** OSC 52 is only emitted to `/dev/tty` or a real TTY stdout; when piped with no clipboard tool or TTY, saves cleanly to `~/.cache/agy-copy-block/last` (mode `0600`) without dumping raw escape bytes.
- **WSL2/Windows UTF-8 fidelity:** Prefers PowerShell UTF-8 `Set-Clipboard` for non-ASCII blocks (avoiding `clip.exe` OEM codepage mojibake) while keeping fast `clip.exe` for pure ASCII.
- **Conflict-safe `cb` alias:** `install.sh` always installs `copy-block` and `agy-cb`; only creates `cb` when no other `cb` binary (e.g. Homebrew's `clipboard`) exists on `PATH` (with `--no-cb-alias` option), and `--uninstall` never removes a third-party `cb`.
- **Parser, multi-terminal & UX polish:** Preserves intentional indentation on column-0 fences (only dedents indented/blockquoted fences), adds bounded macOS `ps`/`lsof` multi-terminal log detection, errors explicitly on ambiguous `-c` prefixes, handles Ctrl+C/EOF/quit cleanly in `-i`, and streamlines codebase (~33% leaner).

## v2.2.0
- **Security & privacy hardening:** Replaced world-readable `/tmp/copy-block.last` fallback with an atomic owner-only cache file (`$XDG_CACHE_HOME/agy-copy-block/last` or `~/.cache/agy-copy-block/last`, dir `0700` / file `0600`; override with `COPY_BLOCK_LAST_FILE`).
- **Cross-platform polish:** Added `--version` / `-V`, Windows/WSL PowerShell `Set-Clipboard` fallback, Android/Termux `termux-clipboard-set`, and GNU Screen (`$STY`) OSC 52 DCS passthrough.
- **Installer & CI:** `install.sh` now supports both local checkout installs and remote `curl | bash` one-liner installs, plus `--prefix`, `--ref`, and `--uninstall` with a Python 3.9+ check. Added GitHub Actions CI matrix (Ubuntu + macOS, Python 3.9 / 3.11 / 3.13), issue templates, `.gitignore`, and `CONTRIBUTING.md`.

## v2.1.0
- **Fixed truncation on long responses / long conversations:** Reads `transcript_full.jsonl` instead of compact `transcript.jsonl` (which truncates responses at ~4 KB, dropping blocks in the second half of long replies).
- **Fast reverse streaming:** Streams transcripts and `cli.log` backwards from EOF in chunks (no 3 MB `cli.log` cutoff; handles 15 MB+ / 10k+ line conversations in ~65 ms).
- **Fixed missing non-coding blocks:** Includes **all** fenced blocks by default (`markdown`, `text`, `json`, `python`, `sql`, `mermaid`, untagged, etc.) instead of silently hiding non-shell blocks when a shell block exists. Use `-s/--shell` or `-l/--lang` to filter explicitly (`--all` kept for compatibility).
- **Fixed nested & indented fences:** Extracts indented blocks (4+ spaces inside lists) and blockquoted fences (`> `) with clean dedenting, and uses lookahead-balanced nested-fence tracking so `markdown`/`text` handoff blocks containing inner ` ```bash ... ``` ` blocks stay intact (`--nested` optionally exposes inner blocks too).
- **Turn-grouped `-m K`:** Groups by `USER_INPUT` turns so intermediate background-task wait messages don't shadow previous turns; prints a `-m K` hint when the latest response has no blocks.
- **Better active-conversation & clipboard reliability:** Inspects enclosing `agy` process's open `cli-*.log` via `/proc` (multi-instance safe); guards `xclip`/`xsel` behind `DISPLAY` + error fallback; adds `tmux load-buffer -w` support, `last` selector, `-c/--conv` prefix match, `-i/--interactive`, `-q/--quiet`, and OSC 52 >75 KB warning.

## v2.0.0
- Rewritten as a deterministic shell tool (`!copy-block` / `!cb`); the LLM-driven plugin/skill and Stop hook are removed.
- Reads the `agy` transcript directly; only the **final response** (no tool calls) is scanned, never commands the agent ran.
- Resolves the active conversation from `cli.log`; overrides: `COPY_BLOCK_CONVERSATION`, agent env.
- Options: `N`, `--list`, `--print`, `--all`, `--strip-prompt`, `-m K`.
- Clipboard: `wl-copy` / `xclip` / `xsel` / `pbcopy` / `clip.exe`, else OSC 52.

## v1.0.0
- Initial plugin (`/copy-block` skill + Stop hook). Unreliable: skill execution depended on the model.
