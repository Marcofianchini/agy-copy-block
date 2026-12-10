# Contributing to agy-copy-block

Contributions, bug reports, and improvements are welcome!

## Principles
- **Zero third-party dependencies:** Standard-library Python 3.9+ only.
- **100% deterministic & local:** No LLM calls, no network calls at runtime.
- **Fast on huge transcripts:** Stream backwards from EOF; avoid loading entire multi-MB transcripts into memory.

## Local Development & Testing
```bash
git clone https://github.com/Marcofianchini/agy-copy-block.git
cd agy-copy-block
python3 -m unittest -v tests/test_copy_block.py
./install.sh
```

When reporting a missed or misparsed fenced block, please include a minimal sanitized Markdown snippet that reproduces the issue.
