from __future__ import annotations

import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPT = str(pathlib.Path(__file__).resolve().parent.parent / "copy-block")


def run_cb(home: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    e = {
        **os.environ,
        "HOME": home,
        "ANTIGRAVITY_APP_DATA_DIR": str(pathlib.Path(home, ".gemini/antigravity-cli")),
    }
    for k in ("WAYLAND_DISPLAY", "DISPLAY", "TMUX", "STY", "XDG_CACHE_HOME",
              "COPY_BLOCK_LAST_FILE", "ANTIGRAVITY_AGENT",
              "ANTIGRAVITY_CONVERSATION_ID", "COPY_BLOCK_CONVERSATION"):
        e.pop(k, None)
    e["PATH"] = "/usr/bin:/bin"
    if env:
        e.update(env)
    return subprocess.run([sys.executable, SCRIPT, *args], env=e, capture_output=True, text=True)


def write_conv(home: str, cid: str, rows_full: list[dict], rows_compact: list[dict] | None = None) -> pathlib.Path:
    logs = pathlib.Path(home, ".gemini/antigravity-cli/brain", cid, ".system_generated/logs")
    logs.mkdir(parents=True, exist_ok=True)
    tf = logs / "transcript_full.jsonl"
    tf.write_text("\n".join(json.dumps(r) for r in rows_full) + "\n", encoding="utf-8")
    if rows_compact is not None:
        tc = logs / "transcript.jsonl"
        tc.write_text("\n".join(json.dumps(r) for r in rows_compact) + "\n", encoding="utf-8")
    return tf


class CopyBlockTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="cb-test-")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_prefers_full_transcript_over_truncated_compact(self):
        cid = "11111111-2222-3333-4444-555555555555"
        long_prose = "A" * 4500
        full_md = f"{long_prose}\n\n```bash\necho after-4kb\n```\n"
        compact_md = full_md[:4100]  # truncated before the code block!
        write_conv(
            self.d,
            cid,
            rows_full=[
                {"type": "USER_INPUT", "content": "run"},
                {"type": "PLANNER_RESPONSE", "content": full_md},
            ],
            rows_compact=[
                {"type": "USER_INPUT", "content": "run"},
                {"type": "PLANNER_RESPONSE", "content": compact_md, "truncated_fields": ["content"]},
            ],
        )
        r = run_cb(self.d, "-c", cid, "--print", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "echo after-4kb\n")
        self.assertEqual(r.stderr, "")  # --print must keep stderr clean

    def test_includes_all_block_types_by_default_and_filters_explicitly(self):
        cid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
        final_md = (
            "Here are all blocks:\n"
            "```markdown\n# Handoff note\nSome prose.\n```\n"
            "```python\nprint(42)\n```\n"
            "```bash\n$ echo hi\nls -la\n```\n"
            "```\ngit status\n```\n"
        )
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "go"},
            {"type": "PLANNER_RESPONSE", "content": "```bash\nrm -rf /agent-ran\n```", "tool_calls": [{"name": "run_command"}]},
            {"type": "PLANNER_RESPONSE", "content": final_md},
        ])

        # Default lists ALL 4 blocks (no silent dropping of markdown/python/untagged!)
        r = run_cb(self.d, "-c", "aaaaaaaa", "--list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("[1] (markdown,", r.stdout)
        self.assertIn("[2] (python,", r.stdout)
        self.assertIn("[3] (bash,", r.stdout)
        self.assertIn("[4] (text,", r.stdout)
        self.assertNotIn("agent-ran", r.stdout)

        # --shell keeps bash + untagged shell-looking block (`git status`)
        rs = run_cb(self.d, "-c", cid, "--shell", "--list")
        self.assertEqual(rs.returncode, 0, rs.stderr)
        self.assertIn("[1] (bash,", rs.stdout)
        self.assertIn("[2] (text,", rs.stdout)
        self.assertNotIn("markdown", rs.stdout)
        self.assertNotIn("python", rs.stdout)

        # --lang with alias `py,md`
        rl = run_cb(self.d, "-c", cid, "-l", "py,md", "--list")
        self.assertEqual(rl.returncode, 0, rl.stderr)
        self.assertIn("[1] (markdown,", rl.stdout)
        self.assertIn("[2] (python,", rl.stdout)
        self.assertNotIn("bash", rl.stdout)

        # --strip-prompt and `last` selector
        rp = run_cb(self.d, "-c", cid, "--print", "--strip-prompt", "3")
        self.assertEqual(rp.stdout, "echo hi\nls -la\n")
        rlast = run_cb(self.d, "-c", cid, "--print", "last")
        self.assertEqual(rlast.stdout, "git status\n")

    def test_indented_and_blockquoted_fences_extracted_and_dedented(self):
        cid = "22222222-2222-2222-2222-222222222222"
        md = (
            "1. First step:\n"
            "     ```bash\n"
            "     if true; then\n"
            "       echo ok\n"
            "     fi\n"
            "     ```\n\n"
            "> Quoted block:\n"
            "> ~~~sql\n"
            "> SELECT 1;\n"
            "> ~~~\n"
        )
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "steps"},
            {"type": "PLANNER_RESPONSE", "content": md},
        ])
        r1 = run_cb(self.d, "-c", cid, "-p", "1")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertEqual(r1.stdout, "if true; then\n  echo ok\nfi\n")

        r2 = run_cb(self.d, "-c", cid, "-p", "2")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertEqual(r2.stdout, "SELECT 1;\n")

    def test_nested_fences_in_markdown_block(self):
        cid = "33333333-3333-3333-3333-333333333333"
        md = (
            "Handoff:\n\n"
            "```markdown\n"
            "# Title\n"
            "Run:\n"
            "     ```bash\n"
            "     pytest -q\n"
            "     ```\n"
            "## After\n"
            "All done.\n"
            "```\n"
        )
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "handoff"},
            {"type": "PLANNER_RESPONSE", "content": md},
        ])

        # Default keeps the whole markdown block intact (including "## After")
        r = run_cb(self.d, "-c", cid, "--list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1)
        self.assertIn("(markdown,", r.stdout)

        rp = run_cb(self.d, "-c", cid, "-p", "1")
        self.assertIn("pytest -q", rp.stdout)
        self.assertIn("## After", rp.stdout)
        self.assertIn("All done.", rp.stdout)

        # --nested also exposes the inner bash block cleanly dedented
        rn = run_cb(self.d, "-c", cid, "--nested", "--list")
        self.assertIn("[2] (bash in #1, 1L) pytest -q", rn.stdout)
        rnp = run_cb(self.d, "-c", cid, "--nested", "-p", "2")
        self.assertEqual(rnp.stdout, "pytest -q\n")

    def test_unclosed_inner_example_fence_does_not_eat_outer_close(self):
        cid = "44444444-4444-4444-4444-444444444444"
        md = (
            "```markdown\n"
            "Example syntax:\n"
            "```python\n"
            "```\n\n"
            "```bash\necho second\n```\n"
        )
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "x"},
            {"type": "PLANNER_RESPONSE", "content": md},
        ])
        r = run_cb(self.d, "-c", cid, "--list")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        self.assertEqual(len(lines), 2, r.stdout)
        self.assertIn("[1] (markdown,", lines[0])
        self.assertIn("[2] (bash,", lines[1])
        self.assertEqual(run_cb(self.d, "-c", cid, "-p", "2").stdout, "echo second\n")

        md_single = "```markdown\nShow header:\n```python\n```\n"
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "x"},
            {"type": "PLANNER_RESPONSE", "content": md_single},
        ])
        rs = run_cb(self.d, "-c", cid, "-p", "1")
        self.assertEqual(rs.returncode, 0, rs.stderr)
        self.assertEqual(rs.stdout, "Show header:\n```python\n")

    def test_turn_grouping_skips_background_wait_messages_and_hints_previous_turn(self):
        cid = "55555555-5555-5555-5555-555555555555"
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "turn 1"},
            {"type": "PLANNER_RESPONSE", "content": "Waiting for build..."},
            {"type": "SYSTEM_MESSAGE", "content": "Task done"},
            {"type": "PLANNER_RESPONSE", "content": "Waiting for scan..."},
            {"type": "SYSTEM_MESSAGE", "content": "Scan done"},
            {"type": "PLANNER_RESPONSE", "content": "Done:\n```bash\necho turn1-final\n```"},
            {"type": "USER_INPUT", "content": "turn 2"},
            {"type": "PLANNER_RESPONSE", "content": "No code blocks here, just prose."},
        ])
        # -m 1 has no blocks, should hint -m 2!
        r1 = run_cb(self.d, "-c", cid, "--list")
        self.assertNotEqual(r1.returncode, 0)
        self.assertIn("-m 2 has 1 block(s)", r1.stderr)

        # -m 2 must be turn 1's FINAL response (not "Waiting for scan...")
        r2 = run_cb(self.d, "-c", cid, "-m", "2", "-p", "1")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertEqual(r2.stdout, "echo turn1-final\n")

    def test_cli_log_detection_beyond_3mb_noise(self):
        c1 = "66666666-6666-6666-6666-666666666666"
        c2 = "77777777-7777-7777-7777-777777777777"
        write_conv(self.d, c1, [
            {"type": "USER_INPUT", "content": "a"},
            {"type": "PLANNER_RESPONSE", "content": "```bash\necho from-c1\n```"},
        ])
        write_conv(self.d, c2, [
            {"type": "USER_INPUT", "content": "b"},
            {"type": "PLANNER_RESPONSE", "content": "```bash\necho from-c2\n```"},
        ])
        cli_log = pathlib.Path(self.d, ".gemini/antigravity-cli/cli.log")
        # Write Streaming conversation c1, followed by >3.5MB of unrelated log lines!
        with cli_log.open("w", encoding="utf-8") as fh:
            fh.write(f"I1210 10:00:00.000000 1 conversation_manager.go:1783] Streaming conversation {c1}\n")
            noise = "I1210 10:01:00.000000 1 http_helpers.go:818] URL: https://example.com/stream " + ("x" * 200) + "\n"
            for _ in range(15000):  # ~4.1 MB
                fh.write(noise)

        r = run_cb(self.d, "-p", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "echo from-c1\n")

    def test_xclip_without_display_falls_back_cleanly_to_osc52(self):
        cid = "88888888-8888-8888-8888-888888888888"
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "x"},
            {"type": "PLANNER_RESPONSE", "content": "```bash\necho fallback-ok\n```"},
        ])
        fake_bin = pathlib.Path(self.d, "bin")
        fake_bin.mkdir()
        for tool in ("xclip", "pbcopy"):
            fake = fake_bin / tool
            fake.write_text("#!/bin/sh\necho 'clipboard unavailable' >&2\nexit 1\n")
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)

        r = run_cb(self.d, "-c", cid, "1", env={"PATH": f"{fake_bin}:/usr/bin:/bin"})
        self.assertEqual(r.returncode, 0, r.stderr)
        # Must never dump raw OSC 52 escape bytes into a piped (non-TTY) stdout
        self.assertNotIn("\x1b]52;", r.stdout)
        saved = pathlib.Path(self.d, ".cache/agy-copy-block/last")
        self.assertTrue(saved.is_file(), f"expected private cache at {saved}")
        self.assertEqual(saved.read_text(encoding="utf-8"), "echo fallback-ok\n")
        self.assertEqual(stat.S_IMODE(saved.stat().st_mode), 0o600)

    def test_column0_fence_preserves_intentional_indentation(self):
        cid = "99999999-9999-9999-9999-999999999999"
        md = "```yaml\n  services:\n    web:\n      image: nginx\n```\n"
        write_conv(self.d, cid, [
            {"type": "USER_INPUT", "content": "snippet"},
            {"type": "PLANNER_RESPONSE", "content": md},
        ])
        r = run_cb(self.d, "-c", cid, "-p", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "  services:\n    web:\n      image: nginx\n")

    def test_ambiguous_conversation_prefix_errors_explicitly(self):
        write_conv(self.d, "dead0001-0000-0000-0000-000000000001", [
            {"type": "USER_INPUT", "content": "a"},
            {"type": "PLANNER_RESPONSE", "content": "```bash\necho 1\n```"},
        ])
        write_conv(self.d, "dead0002-0000-0000-0000-000000000002", [
            {"type": "USER_INPUT", "content": "b"},
            {"type": "PLANNER_RESPONSE", "content": "```bash\necho 2\n```"},
        ])
        r = run_cb(self.d, "-c", "dead", "--list")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ambiguous conversation prefix", r.stderr)
        self.assertIn("dead0001", r.stderr)
        self.assertIn("dead0002", r.stderr)

    def test_version_and_conflict_safe_installer(self):
        rv = run_cb(self.d, "--version")
        self.assertEqual(rv.returncode, 0, rv.stderr)
        self.assertRegex(rv.stdout.strip(), r"^copy-block \d+\.\d+\.\d+$")

        installer = str(pathlib.Path(SCRIPT).parent / "install.sh")
        prefix = pathlib.Path(self.d, "custom-bin")
        clean_env = {**os.environ, "PATH": "/usr/bin:/bin"}

        # Fresh install creates copy-block, agy-cb, and cb
        ri = subprocess.run(["bash", installer, "--prefix", str(prefix)], env=clean_env, capture_output=True, text=True)
        self.assertEqual(ri.returncode, 0, ri.stderr)
        self.assertTrue((prefix / "copy-block").is_file())
        self.assertTrue((prefix / "agy-cb").is_symlink())
        self.assertTrue((prefix / "cb").is_symlink())

        # Uninstall removes all three
        ru = subprocess.run(["bash", installer, "--uninstall", "--prefix", str(prefix)], env=clean_env, capture_output=True, text=True)
        self.assertEqual(ru.returncode, 0, ru.stderr)
        self.assertFalse((prefix / "copy-block").exists())
        self.assertFalse((prefix / "agy-cb").exists())
        self.assertFalse((prefix / "cb").exists())

        # Pre-existing third-party `cb` binary must NOT be overwritten or deleted
        prefix.mkdir(parents=True, exist_ok=True)
        existing_cb = prefix / "cb"
        existing_cb.write_text("#!/bin/sh\necho third-party-clipboard\n")
        ri2 = subprocess.run(["bash", installer, "--prefix", str(prefix)], env=clean_env, capture_output=True, text=True)
        self.assertEqual(ri2.returncode, 0, ri2.stderr)
        self.assertIn("skipped 'cb' alias", ri2.stdout)
        self.assertIn("third-party-clipboard", existing_cb.read_text())

        ru2 = subprocess.run(["bash", installer, "--uninstall", "--prefix", str(prefix)], env=clean_env, capture_output=True, text=True)
        self.assertEqual(ru2.returncode, 0, ru2.stderr)
        self.assertTrue(existing_cb.exists(), "uninstall must not delete a third-party cb binary")


if __name__ == "__main__":
    unittest.main()
