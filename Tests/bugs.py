"""Offline tests for the bug channel reader."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))
import Bugs


def message(number, text="", kind=0, bot=False, files=()):
    return dict(id=str(number), type=kind, content=text, timestamp="2026-12-29T10:00:00+00:00",
                author=dict(username="tester", bot=bot), attachments=list(files))


class Server:
    def __init__(self, kind=0):
        self.kind, self.sent = kind, []
        self.channel = [message(n, f"bug {n}") for n in range(1, 151)] + [message(151, "Topic", 18)]
        self.thread = [message(200, "more detail", files=[dict(id="7",filename="shot.png",url="https://cdn.discordapp.com/shot.png",size=5)]), message(201, "", 21)]

    def call(self, path, method="GET", body=None, secret=None):
        if method == "POST":
            self.sent.append((path, body))
            reply = message(250, body["content"], 19, True)
            reply["author"]["id"] = "42"
            reply["message_reference"] = body["message_reference"]
            return reply
        elif method in ("PATCH", "PUT", "DELETE"):
            self.changes.append((method, path, body))
        elif path == f"/channels/{Bugs.CHANNEL}":
            return dict(id=Bugs.CHANNEL, type=self.kind, guild_id="9")
        elif path.startswith("/guilds/9/threads/active"):
            return dict(threads=[dict(id="5", name="Car stuck", parent_id=Bugs.CHANNEL),
                                 dict(id="6", name="Elsewhere", parent_id="1")])
        elif "/threads/archived/public" in path:
            return dict(threads=[], has_more=False)
        elif path.startswith("/channels/5/messages"):
            return self.thread[::-1]
        elif path.startswith(f"/channels/{Bugs.CHANNEL}/messages"):
            before = int(path.partition("&before=")[2] or 10**9)
            return [m for m in self.channel[::-1] if int(m["id"]) < before][:100]
        else:
            raise AssertionError(path)


class Reader(unittest.TestCase):
    def setUp(self):
        self.server = Server()
        self.server.changes = []
        self.enterContext(patch.object(Bugs, "call", self.server.call))

    def test_pages_and_threads(self):
        reports = Bugs.collect(Bugs.CHANNEL)
        self.assertEqual(len(reports), 150)
        topic = Bugs.pick(reports, "5")
        self.assertEqual([m["text"] for m in topic["messages"]], ["bug 5", "more detail"])
        self.assertEqual((topic["title"], topic["place"]), ("Car stuck", "5"))

    def test_forum_reads_only_threads(self):
        self.server.kind = 15
        self.assertEqual([r["id"] for r in Bugs.collect(Bugs.CHANNEL)], ["5"])

    def test_forum_sync_and_reopening(self):
        self.server.kind = 15
        topic = Bugs.pick(Bugs.collect(Bugs.CHANNEL), "5")
        topic["tags"] = ["original"]
        Bugs.done(topic, Bugs.PREFIX + " @everyone", "42")
        self.assertEqual(Bugs.status(topic, "42"), "CLOSED")
        self.assertEqual(Bugs.status(topic, "other"), "OPEN")
        self.assertEqual(self.server.sent[0][1]["allowed_mentions"], dict(parse=[], replied_user=False))
        self.assertEqual(self.server.sent[0][1]["message_reference"]["message_id"], "200")
        self.assertEqual(self.server.changes[0][0], "PUT")
        self.assertEqual(self.server.changes[1][2], dict(archived=True, applied_tags=["original", Bugs.RESOLVED]))
        Bugs.done(topic, Bugs.PREFIX, "42")
        self.assertEqual(len(self.server.sent), 1)
        self.assertEqual(len(self.server.changes), 2)
        topic["messages"].append(Bugs.simple(message(301, "Still happens")))
        Bugs.sync(topic, "42")
        self.assertEqual(Bugs.status(topic, "42"), "REOPENED")
        self.assertFalse(topic["archived"])
        self.assertEqual(topic["tags"], ["original"])
        self.assertFalse(topic["messages"][0]["checked"])

    def test_retry_after_archive_failure(self):
        topic = Bugs.pick(Bugs.collect(Bugs.CHANNEL), "5")
        def fail(path, method="GET", body=None):
            if method == "PATCH":
                raise Bugs.Problem("No permission")
            return self.server.call(path, method, body)
        with patch.object(Bugs, "call", fail), self.assertRaises(Bugs.Problem):
            Bugs.done(topic, Bugs.PREFIX, "42")
        Bugs.done(topic, Bugs.PREFIX, "42")
        self.assertEqual(len(self.server.sent), 1)
        self.assertTrue(topic["archived"])

    def test_attachment_link_only(self):
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            Bugs.show(Bugs.pick(Bugs.collect(Bugs.CHANNEL), "5"))
        self.assertIn("https://cdn.discordapp.com/shot.png", printed.getvalue())


class Secret(unittest.TestCase):
    def test_setup_keeps_other_lines_and_hides_the_token(self):
        with tempfile.TemporaryDirectory() as folder:
            env = Path(folder) / ".env"
            env.write_text("OTHER=1\nDISCORD_BOT_TOKEN=old\n", encoding="utf-8")
            with (patch.object(Bugs, "ENV", env), patch.dict(Bugs.os.environ),
                  patch.object(Bugs.getpass, "getpass", return_value="fresh"),
                  patch.object(Bugs, "call", return_value=dict(id="42")),
                  contextlib.redirect_stdout(io.StringIO()) as printed):
                Bugs.os.environ.pop(Bugs.TOKEN, None)
                Bugs.setup()
                self.assertEqual(Bugs.token(), "fresh")
            self.assertEqual(env.read_text(encoding="utf-8"), "OTHER=1\nDISCORD_BOT_TOKEN=fresh\n")
            self.assertNotIn("fresh", printed.getvalue())
            self.assertIn("client_id=42", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
