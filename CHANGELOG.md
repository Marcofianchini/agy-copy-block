# Changelog

## v2.1.0
- **Fixed truncation on long responses / long conversations:** Reads `transcript_full.jsonl` instead of compact `transcript.jsonl` (which truncates responses at ~4KB, dropping blocks in the second half of long replies).
- **Fast reverse streaming:** Streams transcripts and `cli.log` backwards from EOF in chunks (no 3MB `cli.log` cutoff; handles 15MB+ / 10k+ line conversations in ~65ms).
- **Fixed missing non-coding blocks:** Includes **all** fenced blocks by default (`markdown`, `text`, `json`, `python`, `sql`, `mermaid`, untagged, etc.) instead of silently hiding non-shell blocks when a shell block exists. Use `-s/--shell` or `-l/--lang` to filter explicitly (`--all` kept for compatibility).
- **Fixed nested & indented fences:** Extracts indented blocks (4+ spaces inside lists) and blockquoted fences (`> `) with clean dedenting, and uses lookahead-balanced nested-fence tracking so `markdown`/`text` handoff blocks containing inner ` ```bash ... ``` ` blocks stay intact (`--nested` optionally exposes inner blocks too).
- **Turn-grouped `-m K`:** Groups by `USER_INPUT` turns so intermediate background-task wait messages don't shadow previous turns; prints a `-m K` hint when the latest response has no blocks.
- **Better active-conversation & clipboard reliability:** Inspects enclosing `agy` process's open `cli-*.log` via `/proc` (multi-instance safe); guards `xclip`/`xsel` behind `DISPLAY` + error fallback; adds `tmux load-buffer -w` support, `last` selector, `-c/--conv` prefix match, `-i/--interactive`, `-q/--quiet`, and OSC 52 >75KB warning.

## v2.0.0
- Rewritten as a deterministic shell tool (`!copy-block` / `!cb`); the LLM-driven plugin/skill and Stop hook are removed.
- Reads the agy transcript directly; only the **final response** (no tool calls) is scanned, never commands the agent ran.
- Resolves the active conversation from `cli.log` (last `Streaming conversation <id>`); overrides: `COPY_BLOCK_CONVERSATION`, agent env.
- Options: `N`, `--list`, `--print`, `--all`, `--strip-prompt`, `-m K`.
- Clipboard: wl-copy / xclip / xsel / pbcopy / clip.exe, else OSC 52 (+ `/tmp/copy-block.last`).

## v1.0.0
- Initial plugin (`/copy-block` skill + Stop hook). Unreliable: skill execution depended on the model.
