import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import brainbreak as bb
import install


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.env = dict(os.environ, BRAINBREAK_DATA=str(self.root / "data"),
                        BRAINBREAK_SETUP_DATA=str(self.root / "setup"),
                        XDG_CONFIG_HOME=str(self.root / "config"))

    def cli(self, *args, input=None, env=None):
        return subprocess.run([sys.executable, str(Path(bb.__file__)), *args],
                              input=input, text=True, capture_output=True, env=env or self.env)

    def test_setup_without_hooks_needs_only_interests(self):
        question = self.cli("setup")
        self.assertEqual(question.returncode, 0, question.stderr)
        self.assertIn("What are you interested in?", question.stdout)
        saved = self.cli("interests", "design", "science")
        self.assertEqual(saved.returncode, 0, saved.stderr)
        self.assertIn("Saved: Design + Science", saved.stdout)
        self.assertIn("https://", saved.stdout)
        file = self.root / "config/brainbreak/interests.txt"
        self.assertEqual(file.read_text(), "design\nscience\n")
        # A fresh process sees the same choices with no session-start hook.
        self.assertIn("Current interests: design, science", self.cli("setup").stdout)

    def test_everything_and_invalid_topics(self):
        self.assertEqual(self.cli("interests", "everything").returncode, 0)
        file = self.root / "config/brainbreak/interests.txt"
        before = file.read_text()
        self.assertEqual(before.splitlines(), list(bb.TOPICS))
        result = self.cli("interests", "music")
        self.assertNotIn("Saved:", result.stdout)
        self.assertEqual(file.read_text(), before)

    def test_existing_file_is_updated_and_shared_with_hook_queue(self):
        self.cli("interests", "coding")
        result = self.cli("setup", "--topics", "math")
        self.assertEqual(result.returncode, 0, result.stderr)
        other_host = dict(self.env, BRAINBREAK_DATA=str(self.root / "other-host"))
        self.assertIn("Current interests: math", self.cli("setup", env=other_host).stdout)
        card = self.cli("next", env=other_host).stdout
        self.assertTrue(any(item[1] in card for item in bb.TOPICS["math"][1]))

    def test_optional_preferences_preserved(self):
        with patch.object(bb, "DATA", self.root / "data"), \
             patch.object(bb, "INTERESTS_FILE", self.root / "interests.txt"), \
             patch.object(bb, "start_worker"):
            conn = bb.db()
            self.addCleanup(conn.close)
            bb.run(conn, ["setup", "--nickname", "sam", "--feeds"])
            bb.run(conn, ["interests", "design"])
            self.assertEqual(bb.get(conn, "name"), "sam")
            self.assertEqual(bb.get(conn, "feeds"), "1")

    def test_hook_leaves_setup_to_skill(self):
        for prompt in ("brainbreak interests", "brainbreak setup", "/brainbreak:setup",
                       "brainbreak setup --topics science"):
            with self.subTest(prompt=prompt):
                result = self.cli("hook-prompt", input=json.dumps({"prompt": prompt}))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_write_failure_is_visible(self):
        (self.root / "blocked").write_text("not a directory")
        result = self.cli("interests", "science", env=dict(self.env, XDG_CONFIG_HOME=str(self.root / "blocked")))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("could not save or load", result.stderr)
        self.assertNotIn("Saved:", result.stdout)

    def test_installer_hook_preserves_newer_chat_interests(self):
        setup = self.root / "setup"
        setup.mkdir()
        (setup / "setup-codex.json").write_text(json.dumps({
            "revision": "install-1", "name": "sam", "topics": ["coding"], "feeds": False,
        }))
        self.cli("interests", "math")
        result = self.cli("hook-start", input="{}")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Current interests: math", self.cli("setup").stdout)
        self.assertIn("@sam", self.cli("leaderboard").stdout)

    def test_legacy_guided_setup_finishes_after_interests(self):
        self.cli("setup", "guided")
        result = self.cli("answer", "math")
        self.assertIn("Saved: Math", result.stdout)
        self.assertIn("https://", result.stdout)

    def test_installer_asks_one_question_and_saves_without_hooks(self):
        with patch.object(bb, "DATA", self.root / "data"), \
             patch.object(bb, "INTERESTS_FILE", self.root / "interests.txt"), \
             patch.object(install, "SETUP_DATA", self.root / "setup"), \
             patch.object(install.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
             patch("sys.argv", ["install.py", "codex"]), \
             patch("builtins.input", return_value="design, science") as answer, \
             contextlib.redirect_stdout(io.StringIO()) as output:
            install.main()
            self.assertEqual(answer.call_count, 1)
            self.assertEqual((self.root / "interests.txt").read_text(), "design\nscience\n")
            self.assertIn("https://", output.getvalue())

    def test_existing_marketplace_gets_actionable_retry(self):
        collision = subprocess.CompletedProcess([], 1, "", "marketplace 'brainbreak' is already added from a different source")
        with patch.object(install.subprocess, "run", return_value=collision) as run:
            with self.assertRaisesRegex(ValueError, "--replace-marketplace"):
                install.install_plugin("codex", self.root)
            self.assertEqual(run.call_count, 1)

    def test_explicit_replacement_installs_local_source(self):
        collision = subprocess.CompletedProcess([], 1, "", "marketplace 'brainbreak' is already added from a different source")
        success = subprocess.CompletedProcess([], 0)
        with patch.object(install.subprocess, "run", side_effect=[collision, success, success, success]) as run:
            install.install_plugin("codex", self.root, replace_marketplace=True)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertEqual(commands, [
                ["codex", "plugin", "marketplace", "add", str(self.root)],
                ["codex", "plugin", "marketplace", "remove", "brainbreak"],
                ["codex", "plugin", "marketplace", "add", str(self.root)],
                ["codex", "plugin", "add", "brainbreak@brainbreak"],
            ])

    def test_unrelated_error_does_not_replace_marketplace(self):
        failure = subprocess.CompletedProcess([], 1, "", "Invalid marketplace manifest")
        with patch.object(install.subprocess, "run", return_value=failure) as run:
            with self.assertRaisesRegex(ValueError, "Invalid marketplace manifest"):
                install.install_plugin("codex", self.root, replace_marketplace=True)
            self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
