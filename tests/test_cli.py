import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.proj = os.path.join(self.tmp, "projects")
        os.makedirs(os.path.join(self.proj, "demo"))
        with open(os.path.join(self.proj, "demo", "s.jsonl"), "w", encoding="utf-8") as f:
            f.write('{"type":"user","uuid":"u1","sessionId":"s1","timestamp":"2026-04-19T00:00:00Z","isSidechain":false,"message":{"role":"user","content":"hi"}}\n')
            f.write('{"type":"assistant","uuid":"a1","parentUuid":"u1","sessionId":"s1","timestamp":"2026-04-19T00:00:01Z","isSidechain":false,"message":{"model":"claude-haiku-4-5","usage":{"input_tokens":1,"output_tokens":1}}}\n')
        self.db = os.path.join(self.tmp, "t.db")

    def _run(self, *args):
        # encoding="utf-8" is required, not cosmetic. cli.py reconfigures its
        # own streams to UTF-8 so Hebrew survives a Windows console, but
        # text=True alone makes the parent decode with the locale codepage.
        # On a Hebrew Windows machine that is cp1255, which cannot decode the
        # UTF-8 bytes: the reader thread raises, and stdout silently comes back
        # as None instead of the output.
        env = {**os.environ, "TOKEN_DASHBOARD_DB": self.db, "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, "cli.py", *args],
            cwd=ROOT, env=env, capture_output=True,
            encoding="utf-8", errors="replace",
        )

    def test_hebrew_output(self):
        for cmd, text in (("scan", "נסרקו"), ("today", "היום"), ("stats", "מאז ומתמיד"), ("tips", "אין הצעות")):
            r = self._run(cmd, "--projects-dir", self.proj, "--lang", "he")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(text, r.stdout)

    def test_english_output(self):
        for cmd, text in (("scan", "scanned 1 files"), ("today", "today"), ("stats", "all time"), ("tips", "no active tips")):
            r = self._run(cmd, "--projects-dir", self.proj, "--lang", "en")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(text, r.stdout)
            self.assertNotRegex(r.stdout, "[\u0590-\u05ff]")

    def test_language_option_works_before_the_command(self):
        for lang, text in (("he", "מאז ומתמיד"), ("en", "all time")):
            r = self._run("--lang", lang, "stats")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(text, r.stdout)

    def test_empty_database_prints_zeros(self):
        for cmd in ("stats", "today"):
            self.assertNotIn("None", self._run(cmd, "--lang", "en").stdout)

    def test_help_follows_the_language(self):
        self.assertIn("Start the dashboard", self._run("--lang", "en", "--help").stdout)
        self.assertIn("הפעלת לוח הבקרה", self._run("--lang", "he", "--help").stdout)


if __name__ == "__main__":
    unittest.main()
