import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import brainbreak as bb


class CompletionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name, path in (("DATA", root / "data"), ("INTERESTS_FILE", root / "interests.txt")):
            patcher = patch.object(bb, name, path)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.conn = bb.db()
        self.addCleanup(self.conn.close)

    def show(self):
        bb.next_card(self.conn)
        return json.loads(bb.run(self.conn, ["current"]))

    def completed(self):
        return [row[0] for row in self.conn.execute("SELECT id FROM cards WHERE done IS NOT NULL")]

    def test_finish_latest_without_id_and_repeat_does_not_finish_older_item(self):
        older = self.show()
        latest = self.show()
        self.assertNotEqual(older["id"], latest["id"])
        result = bb.run(self.conn, ["done"])
        self.assertIn(latest["title"], result)
        self.assertIn("1 finished", result)
        self.assertEqual(self.completed(), [latest["id"]])
        self.assertIn("Already finished", bb.run(self.conn, ["done"]))
        self.assertEqual(self.completed(), [latest["id"]])

    def test_conversation_url_finishes_correct_item_when_another_chat_showed_a_card(self):
        conversation = self.show()
        other_chat = self.show()
        result = bb.run(self.conn, ["done", "--url", conversation["url"]])
        self.assertIn(conversation["title"], result)
        self.assertEqual(self.completed(), [conversation["id"]])
        self.assertEqual(json.loads(bb.run(self.conn, ["current"]))["id"], other_chat["id"])

    def test_finish_by_id_still_supported(self):
        card = self.show()
        bb.run(self.conn, ["done", card["id"]])
        self.assertEqual(self.completed(), [card["id"]])

    def test_unknown_or_unshown_recommendation_is_not_counted(self):
        bb.run(self.conn, ["done"])
        self.assertEqual(bb.run(self.conn, ["current"]), "null")
        with self.conn:
            bb.seed_cards(self.conn, ["math"])
        url = bb.TOPICS["math"][1][0][1]
        bb.run(self.conn, ["done", "--url", url])
        bb.run(self.conn, ["done", "unknown-id"])
        self.assertEqual(self.completed(), [])

    def test_current_is_read_only(self):
        shown = self.show()
        before = self.conn.total_changes
        self.assertEqual(json.loads(bb.run(self.conn, ["current"])), shown)
        self.assertEqual(self.conn.total_changes, before)

    def test_legacy_latest_card_can_be_completed(self):
        shown = self.show()
        with self.conn:
            self.conn.execute("DELETE FROM settings WHERE key='current_card'")
        bb.run(self.conn, ["done"])
        self.assertEqual(self.completed(), [shown["id"]])

    def test_legacy_timestamp_tie_does_not_guess(self):
        with patch.object(bb, "now", return_value=1000):
            self.show()
            self.show()
        with self.conn:
            self.conn.execute("DELETE FROM settings WHERE key='current_card'")
        bb.run(self.conn, ["done"])
        self.assertEqual(self.completed(), [])

    def test_natural_completion_passes_through_hook_without_changing_recommendation(self):
        shown = self.show()
        for prompt in ("I'm done", "I’m done", "I am finished!", "done", "finished.",
                       "I'm done with the video", "I finished reading it", "I've finished the article",
                       "done coding", "/brainbreak:complete"):
            with self.subTest(prompt=prompt), patch("sys.stdin", io.StringIO(json.dumps({"prompt": prompt}))), \
                 redirect_stdout(io.StringIO()) as output:
                with patch.object(bb, "next_card", side_effect=AssertionError("Must preserve the recommendation")):
                    bb.hook(self.conn, "hook-prompt", "codex")
                self.assertEqual(output.getvalue(), "")
                self.assertEqual(json.loads(bb.run(self.conn, ["current"])), shown)
        self.assertEqual(self.completed(), [])

    def test_explicit_done_hook_counts_latest(self):
        shown = self.show()
        with patch("sys.stdin", io.StringIO('{"prompt":"brainbreak done"}')), \
             redirect_stdout(io.StringIO()) as output:
            bb.hook(self.conn, "hook-prompt", "codex")
        self.assertFalse(json.loads(output.getvalue())["continue"])
        self.assertEqual(self.completed(), [shown["id"]])


if __name__ == "__main__":
    unittest.main()
