# agy-copy-block

Deterministic helper for the Antigravity CLI (`agy`): extract fenced code blocks (bash, etc.) from the agent's **final response** and copy them — no LLM involved.

agy plugins can only add skills (model-executed), not native slash commands, so this runs via agy's `!` shell mode.

## Install
```bash
./install.sh            # -> ~/.local/bin/copy-block and alias `cb`
```

## Usage (inside agy)
```bash
!copy-block             # 1 shell block: copies it; several: lists them
!copy-block 2           # copy block #2
!copy-block --print 2   # print instead of copying (pipe/paste manually)
!cb --list              # list only
!cb --all               # include non-shell blocks (python, json, ...)
!cb --strip-prompt 1    # drop leading "$ "
!cb -m 2                # second most recent final response
```

## How it works
- Active conversation: last `Streaming conversation <id>` in `~/.gemini/antigravity-cli/cli.log`. Override with `COPY_BLOCK_CONVERSATION=<id>`. Falls back to the newest transcript.
- Source: `brain/<id>/.system_generated/logs/transcript.jsonl`, `PLANNER_RESPONSE` entries with text and no tool calls.
- Shell blocks (` ```bash `, `sh`, `zsh`, `console`, `powershell`, ...) are preferred; non-shell blocks are used only if no shell block exists (or with `--all`).
- Clipboard: `wl-copy`, `xclip`, `xsel`, `pbcopy`, `clip.exe`; otherwise OSC 52 (needs terminal support; tmux: `set -g set-clipboard on`) and the text is also saved to `/tmp/copy-block.last`.

## Caveats
Relies on agy's transcript/log layout (agy 1.5.x); may need updating after CLI changes. Test: `python3 tests/test_copy_block.py`.

## License
MIT
