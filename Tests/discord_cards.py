"""Offline regression tests for Discord descriptions."""
import importlib.util
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / ".github/scripts/discord.py"
spec = importlib.util.spec_from_file_location("notifier", script)
bot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bot)


class Cards(unittest.TestCase):
    def setUp(self):
        self.details = dict(files=[dict(filename="Source/Timer.cpp", patch="-delay = 2\n+delay = 3")],
                            stats=dict(additions=1, deletions=1))
        self.commit = dict(id="a" * 40, message="Fix the timer\n\nCo-authored-by: Codex <codex@openai.com>",
                           author=dict(name="Dev"), timestamp="", url="", details=self.details)
        self.model = bot.Translator()
        self.model.ready = True
        self.api = self.enterContext(patch.object(bot, "request_json"))

    def reply(self, body):
        self.api.return_value = {"message": {"content": json.dumps(dict(title="Corrige o tempo", body=body))}}

    def description(self):
        return bot.card(self.commit, "main", self.model, self.details)["description"]

    def test_trailer_only(self):
        self.reply("A espera passa de 2 para 3.")
        self.assertEqual(self.description(), "A espera passa de 2 para 3.")
        messages = self.api.call_args.args[1]["messages"]
        self.assertIn("+delay = 3", messages[-1]["content"])
        self.assertNotIn("Co-authored-by", messages[-1]["content"])

    def test_existing_body(self):
        self.commit["message"] += "\n\nThe timer starts on entry."
        self.reply("O tempo começa a contar à entrada.")
        self.assertEqual(self.description(), "O tempo começa a contar à entrada.")
        self.assertEqual(self.api.call_args.args[1]["messages"][0]["content"], bot.PROMPT)
        self.api.side_effect = TimeoutError()
        self.assertEqual(self.description(), "The timer starts on entry.")

    def test_fallbacks(self):
        for body in ("", None, "Fix the timer", "@everyone"):
            self.reply(body)
            self.assertIn("Timer.cpp", self.description())
        self.model.ready = False
        self.details.clear()
        self.assertTrue(self.description())

    def test_receipt(self):
        message = {"embeds": [{"description": "Descrição completa."}]}
        with patch.object(bot.urllib.request, "urlopen") as post:
            post.return_value = io.BytesIO(json.dumps(message).encode())
            bot.send("https://example.org/hook?thread_id=1", message)
            self.assertEqual(post.call_args.args[0].full_url, "https://example.org/hook?thread_id=1&wait=true")
            post.return_value = io.BytesIO(b'{"embeds":[{}]}')
            with self.assertRaises(SystemExit):
                bot.send("https://example.org/hook", message)
            self.assertEqual(post.call_count, 2)

    def test_manual_replay(self):
        self.details.update(sha=self.commit["id"], html_url="", commit=dict(
            message="Corrige o tempo de espera", author=self.commit["author"], committer=dict(date="")))
        self.reply("A espera aumenta.")
        with patch.object(bot, "commit_details", return_value=self.details), patch.object(
                bot, "Translator", return_value=self.model):
            message, = bot.build(dict(ref="refs/heads/main", inputs=dict(commits=self.commit["id"])))
        self.assertEqual(message["embeds"][0]["description"], "A espera aumenta.")
        self.assertEqual(message["allowed_mentions"]["parse"], [])


if __name__ == "__main__":
    unittest.main()
