# agy-copy-block

Deterministic helper for the Antigravity CLI (`agy`): extract fenced code blocks (bash, markdown, python, json, untagged, etc.) from the agent's **final response** and copy them cleanly — no LLM involved.

`agy` plugins can only add model-executed skills, not deterministic slash commands, so this runs directly via `agy`'s `!` shell mode (`!copy-block` / `!cb`).

## Install
```bash
./install.sh            # -> ~/.local/bin/copy-block and alias `cb`
```

## Usage (inside agy)
```bash
!copy-block             # 1 block: copies it; multiple: lists all blocks
!copy-block 2           # copy block #2
!copy-block last        # copy the last block
!copy-block -p 2        # print raw block to stdout (zero stderr noise)
!cb --list              # list detected blocks without copying
!cb -s                  # filter to shell/script blocks only
!cb -l markdown,py      # filter by language(s) (aliases: md, py, yml, txt, ...)
!cb --nested            # also expose inner blocks nested inside markdown/text blocks
!cb --strip-prompt 1    # drop leading "$ " prompts
!cb -m 2                # 2nd most recent turn's final response
!cb -c 4f7194cb         # target a specific conversation (full UUID or prefix)
!cb -i                  # interactive picker (fzf or numbered prompt)
```

## How it works
- **Full transcript, fast:** Reads `transcript_full.jsonl` (avoiding the ~4KB `content` truncation in compact `transcript.jsonl`) backwards from EOF in chunks — milliseconds even on 15MB+ conversations.
- **Turn-accurate:** Groups by `USER_INPUT` turns and selects the final non-tool `PLANNER_RESPONSE` per turn, ignoring intermediate background-task wait messages and agent-executed tool commands. If the latest final response has no blocks, hints which recent `-m K` turn has blocks.
- **Active conversation:** Walks parent PIDs on Linux to find the enclosing `agy` process's `cli-*.log` (falls back to `~/.gemini/antigravity-cli/cli.log`), scanning backwards with no byte cap for the latest active conversation marker. Override with `-c <id>` or `COPY_BLOCK_CONVERSATION=<id>`.
- **Complete block parsing:** Includes **all** fenced blocks (` ``` ` and ` ~~~ `) by default (coding and non-coding alike). Supports indented blocks inside lists and blockquotes (`> `), dedents cleanly, and uses lookahead-balanced nested-fence tracking so `markdown`/`text` blocks containing inner ` ```bash ... ``` ` blocks stay intact.
- **Clipboard:** Uses `pbcopy`, `wl-copy`, `xclip`/`xsel` (only when `DISPLAY` is set, with safe fallback), `clip.exe`, `tmux load-buffer -w`, or OSC 52 (plus `/tmp/copy-block.last`). Warns if a block exceeds the ~75KB OSC 52 terminal limit.

## Caveats
Relies on `agy`'s transcript/log layout (`agy` 1.5.x); may need updating if CLI internals change.
Run tests: `python3 -m unittest -v tests/test_copy_block.py`.

## License
MIT
