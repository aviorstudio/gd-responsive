#!/usr/bin/env python3
"""Run the owned engine failure corpus against the shared assertion runner."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ResponsiveRunnerControls(unittest.TestCase):
    def execute(self, path, control=None, timeout=30):
        env = os.environ.copy()
        if control:
            env["GD_RESPONSIVE_GATE_CONTROL"] = control
        subprocess.run([
            "akros", "godot", "test", "--project", str(ROOT), "--script", str(path),
            "--timeout", str(timeout), "--sentinel-regex", r"^GDTEST_SENTINEL assertions=([1-9][0-9]*) failures=0$",
        ], cwd=ROOT, env=env, check=True, timeout=timeout + 10)

    def test_failure_corpus_then_restored_pass(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            parse = Path(directory) / "parse_failure.gd"
            parse.write_text("extends SceneTree\nfunc this_will_not_parse( -> void:\n\tpass\n")
            for path, control, timeout in [
                (ROOT / "tests/does_not_exist.gd", None, 30), (parse, None, 30),
                *[(ROOT / "tests/gate_fixture.gd", name, 30) for name in
                  ["assertion_failure", "runtime_error", "unexpected_log_error", "no_sentinel"]],
                (ROOT / "tests/gate_fixture.gd", "hang", 1),
            ]:
                with self.subTest(control=control or path.name), self.assertRaises(subprocess.CalledProcessError):
                    self.execute(path, control, timeout)
        self.execute(ROOT / "tests/gate_fixture.gd")

if __name__ == "__main__":
    unittest.main(verbosity=2)
