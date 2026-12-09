# Changelog

## v2.0.0
- Rewritten as a deterministic shell tool (`!copy-block` / `!cb`); the LLM-driven plugin/skill and Stop hook are removed.
- Reads the agy transcript directly; only the **final response** (no tool calls) is scanned, never commands the agent ran.
- Resolves the active conversation from `cli.log` (last `Streaming conversation <id>`); overrides: `COPY_BLOCK_CONVERSATION`, agent env.
- Options: `N`, `--list`, `--print`, `--all`, `--strip-prompt`, `-m K`.
- Clipboard: wl-copy / xclip / xsel / pbcopy / clip.exe, else OSC 52 (+ `/tmp/copy-block.last`).

## v1.0.0
- Initial plugin (`/copy-block` skill + Stop hook). Unreliable: skill execution depended on the model.
