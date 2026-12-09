import json, os, subprocess, sys, tempfile, pathlib, unittest
SCRIPT = str(pathlib.Path(__file__).resolve().parent.parent / "copy-block")
FINAL = "intro\n```bash\n$ echo hi\nls\n```\n```py\nx=1\n```\n```bash\ndocker ps\n```"
def run(home, *args, env=None):
    e = {**os.environ, "HOME": home, "COPY_BLOCK_CONVERSATION": "c1", **(env or {})}
    for k in ("WAYLAND_DISPLAY", "TMUX"): e.pop(k, None)
    e["PATH"] = "/usr/bin:/bin"
    return subprocess.run([sys.executable, SCRIPT, *args], env=e, capture_output=True, text=True)
class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        p = pathlib.Path(self.d, ".gemini/antigravity-cli/brain/c1/.system_generated/logs"); p.mkdir(parents=True)
        rows = [{"type": "PLANNER_RESPONSE", "content": "```bash\nrm -rf /tmp/agent-ran\n```", "tool_calls": [{}]},
                {"type": "PLANNER_RESPONSE", "content": FINAL}]
        (p / "transcript.jsonl").write_text("\n".join(map(json.dumps, rows)))
    def test_list_final_only_shell(self):
        r = run(self.d, "--list"); self.assertEqual(r.returncode, 0)
        self.assertIn("[2]", r.stdout); self.assertNotIn("agent-ran", r.stdout); self.assertNotIn("py", r.stdout)
    def test_all(self): self.assertIn("[3]", run(self.d, "--list", "--all").stdout)
    def test_print_strip(self): self.assertEqual(run(self.d, "--print", "--strip-prompt", "1").stdout, "echo hi\nls\n")
    def test_bad_index(self): self.assertNotEqual(run(self.d, "9").returncode, 0)
    def test_osc52_fallback(self):
        r = run(self.d, "2"); self.assertEqual(r.returncode, 0)
        self.assertEqual(open("/tmp/copy-block.last").read(), "docker ps\n")
if __name__ == "__main__": unittest.main()
