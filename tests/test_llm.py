"""Tests for quiz/llm.py: how real-world model failures are reported. Run with:  python -m unittest -v"""

import io
import json
import unittest
import urllib.error
from unittest import mock

from quiz import llm

SCHEMA = {"type": "object", "properties": {"leaks": {"type": "boolean"}}}


def reply(content, **extra):
    body = {"message": {"content": content}, **extra}
    return io.BytesIO(json.dumps(body).encode())


def call():
    return llm.chat_json("system", "user", SCHEMA)


class Replies(unittest.TestCase):
    def test_a_good_reply_is_parsed(self):
        with mock.patch("urllib.request.urlopen", return_value=reply('{"leaks": false}')):
            self.assertEqual(call(), {"leaks": False})

    def test_a_cut_off_reply_says_so_and_shows_how_it_began(self):
        cut = '{\n  "leaks": true,\n  "reason": "The question gives away the'
        with mock.patch("urllib.request.urlopen", return_value=reply(cut, done_reason="length")):
            with self.assertRaises(llm.LLMBadReply) as caught:
                call()
        message = str(caught.exception)
        self.assertIn("cut off at the length limit", message)
        self.assertIn('"leaks": true', message)

    def test_garbage_is_a_bad_reply_not_a_crash(self):
        with mock.patch("urllib.request.urlopen", return_value=reply("Sure! Here you go.")):
            with self.assertRaises(llm.LLMBadReply):
                call()

    def test_a_missing_message_is_a_bad_reply(self):
        with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(b"{}")):
            with self.assertRaises(llm.LLMBadReply):
                call()


class Unavailable(unittest.TestCase):
    def test_nothing_listening_is_unavailable(self):
        refused = urllib.error.URLError(ConnectionRefusedError("refused"))
        with mock.patch("urllib.request.urlopen", side_effect=refused):
            with self.assertRaises(llm.LLMUnavailable):
                call()

    def test_a_timeout_is_unavailable_and_mentions_model_loading(self):
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            with self.assertRaises(llm.LLMUnavailable) as caught:
                call()
        self.assertIn("loads the model", str(caught.exception))

    def test_a_model_that_is_not_pulled_shows_ollamas_own_message(self):
        error = urllib.error.HTTPError(
            "http://localhost", 404, "Not Found", {},
            io.BytesIO(b'{"error": "model \'qwen3.5:4b\' not found"}'))
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(llm.LLMUnavailable) as caught:
                call()
        self.assertIn("not found", str(caught.exception))
        self.assertIn("404", str(caught.exception))

    def test_both_kinds_are_llm_errors(self):
        self.assertTrue(issubclass(llm.LLMUnavailable, llm.LLMError))
        self.assertTrue(issubclass(llm.LLMBadReply, llm.LLMError))


if __name__ == "__main__":
    unittest.main()
