"""Tests for the quiz parts of the app and the dashboard server (roadmap item 2c): the web routes,
what a page may be sent, and Nagbot staying quiet while a quiz is being answered."""

import json
import os
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from nagbot import dashboard
from nagbot import core as nagbot
from quiz import engine
from quiz import manager as qm
from quiz import session as qs
from nagbot.app import NagbotApp
from nagbot.sessions import Ledger
from tests.test_quiz_manager import NOTES, plan_of
from tests.test_quiz_session import grader, stub_create


class Server(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        target = root / "notes.txt"
        target.write_text("x")
        for p in (mock.patch.object(engine, "plan_topics", return_value=plan_of(12)),
                  mock.patch.object(engine, "create_question", stub_create()),
                  mock.patch.object(nagbot, "notify")):
            p.start()
            self.addCleanup(p.stop)
        self.grading = grader(["correct"] * 20)
        manager = qm.QuizManager(qs.QuizStore(root / "quizzes.json"), llm=self.grading, background=False)
        self.app = NagbotApp(target, Ledger(root / "data.json"), manager)
        self.url = dashboard.start(self.app, port=0)
        task = self.app.ledger.add_task("Cell biology", datetime.now())
        self.app.ledger.complete_task(task.id, datetime.now())
        self.task_id = task.id

    def call(self, path, body=None, post=True):
        request = urllib.request.Request(
            self.url + path, data=json.dumps(body or {}).encode() if post else None,
            headers={"X-Nagbot": "1", "Content-Type": "application/json"} if post else {})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as err:
            return err.code, json.load(err)

    def start_quiz(self):
        status, data = self.call(f"/api/tasks/{self.task_id}/practice", {"notes": NOTES})
        self.assertEqual(status, 200, data)
        return data["quiz_id"]


class Routes(Server):
    def test_practice_starts_a_quiz_and_the_state_lists_it(self):
        quiz_id = self.start_quiz()
        status, state = self.call("/api/state", post=False)
        row = state["quizzes"][0]
        self.assertEqual((row["id"], row["title"], row["task_id"]), (quiz_id, "Cell biology", self.task_id))
        self.assertEqual(row["status"], "Not started")
        self.assertEqual(state["review"], [])

    def test_the_practice_button_is_offered_for_finished_tasks(self):
        _, state = self.call("/api/state", post=False)
        self.assertTrue(state["tasks"]["history"][0]["practice"])

    def test_practice_needs_notes_and_a_finished_task(self):
        status, data = self.call(f"/api/tasks/{self.task_id}/practice", {})
        self.assertEqual(status, 400)
        self.assertIn("Paste your notes", data["error"])
        status, data = self.call("/api/tasks/999/practice", {"notes": NOTES})
        self.assertEqual(data["message"], "Practice questions are only for finished tasks.")
        status, data = self.call(f"/api/tasks/{self.task_id}/practice", {"notes": 5})
        self.assertEqual(status, 400)

    def test_a_question_is_viewed_answered_and_summarised(self):
        quiz_id = self.start_quiz()
        status, view = self.call(f"/api/quizzes/{quiz_id}", post=False)
        self.assertEqual((view["number"], view["of"], view["attempts_left"]), (1, 5, 3))
        status, result = self.call(f"/api/quizzes/{quiz_id}/answer", {"text": "my answer"})
        self.assertEqual((status, result["verdict"], result["finished"]), (200, "correct", True))
        self.assertIn("unique", result["source"])            # a finished question shows its source
        self.assertEqual(result["quiz_state"], "ready")           # the quiz's own state
        self.assertIn("quizzes", result["state"])                  # "state" is the dashboard's, never the quiz's
        status, summary = self.call(f"/api/quizzes/{quiz_id}/summary", post=False)
        self.assertEqual(summary["counts"]["passed"], 1)
        status, summary = self.call(f"/api/quizzes/{quiz_id}/summary?part=1", post=False)
        self.assertEqual(summary["part"], 1)

    def test_bad_requests_get_a_plain_error(self):
        status, data = self.call("/api/quizzes/99", post=False)
        self.assertEqual(status, 400)
        self.assertIn("can't find that quiz", data["error"])
        quiz_id = self.start_quiz()
        self.assertEqual(self.call(f"/api/quizzes/{quiz_id}/answer", {"text": 5})[0], 400)
        self.assertEqual(self.call(f"/api/quizzes/{quiz_id}/follow-up", {"kinds": "x"})[0], 400)
        self.assertEqual(self.call(f"/api/quizzes/{quiz_id}/follow-up", {"kinds": ["banana"]})[0], 400)

    def test_posts_need_the_header_like_every_other_route(self):
        request = urllib.request.Request(self.url + "/api/quizzes/pause", data=b"{}")
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request)
        self.assertEqual(caught.exception.code, 403)

    def test_follow_up_starts_a_new_quiz_from_the_untested_topics(self):
        quiz_id = self.start_quiz()
        status, data = self.call(f"/api/quizzes/{quiz_id}/follow-up", {})
        self.assertEqual(status, 200)
        self.assertNotEqual(data["quiz_id"], quiz_id)
        self.assertEqual(len(data["state"]["quizzes"]), 2)


class Secrecy(Server):
    def test_nothing_sent_to_the_page_holds_a_hidden_answer_or_an_unfinished_source(self):
        quiz_id = self.start_quiz()
        self.call(f"/api/quizzes/{quiz_id}/answer", {"text": "x"})            # question 1 finished
        sent = [self.call("/api/state", post=False)[1], self.call(f"/api/quizzes/{quiz_id}", post=False)[1],
                self.call(f"/api/quizzes/{quiz_id}/summary", post=False)[1],
                self.call(f"/api/quizzes/{quiz_id}/answer", {"text": "y"})[1]]
        text = json.dumps(sent).lower()
        quiz = self.app.quizzes.store.get(quiz_id)
        for index, idea in enumerate(quiz.ideas):
            if idea.outcome:
                continue
            self.assertNotIn(f"unique{index}.", text, f"idea {index} source reached the page")
            self.assertNotIn(f"answer {index} unique{index}", text, f"idea {index} answer reached the page")


class Quiet(unittest.TestCase):
    """Nagbot stays quiet while a quiz is being answered, and goes back to normal when paused."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        target = Path(folder.name) / "notes.txt"
        target.write_text("x")
        os.utime(target, (0, 0))                 # a file nobody has touched, whatever the clock says
        self.notice = mock.patch.object(nagbot, "notify")
        self.notices = self.notice.start()
        self.addCleanup(self.notice.stop)
        self.bot = nagbot.Nagbot(target)
        self.start = datetime(2026, 12, 25, 10, 0)
        self.credited = []
        self.bot.on_progress = lambda minutes, task_id=None: self.credited.append((round(minutes), task_id))
        self.bot.start_session(120, self.start)
        self.notices.reset_mock()

    def at(self, minutes):
        return self.start + timedelta(minutes=minutes)

    def test_a_silent_file_normally_gets_a_check_in(self):
        self.bot.tick(self.at(16))                       # first check is 15 minutes in
        self.assertTrue(self.notices.called)

    def test_answering_a_quiz_keeps_nagbot_quiet_and_credits_the_time(self):
        for minute in range(0, 60, 4):
            self.bot.quiz_activity(self.at(minute), task_id=7)
            self.bot.tick(self.at(minute))
        self.assertFalse(self.notices.called)
        self.assertTrue(self.credited and all(task == 7 for _, task in self.credited))
        self.assertGreater(sum(m for m, _ in self.credited), 0)

    def test_it_stays_quiet_even_after_nagging_had_started(self):
        self.bot.tick(self.at(16)), self.bot.tick(self.at(32)), self.bot.tick(self.at(43)), self.bot.tick(self.at(52))
        self.assertEqual(self.bot.mode, nagbot.Mode.NAGGING)
        self.notices.reset_mock()
        self.bot.quiz_activity(self.at(60), task_id=7)
        self.bot.tick(self.at(61))
        self.assertEqual(self.bot.mode, nagbot.Mode.WORKING)
        self.assertFalse(self.notices.called)

    def test_pausing_brings_the_normal_checks_back_from_a_fresh_start(self):
        self.bot.quiz_activity(self.at(10), task_id=7)
        self.bot.tick(self.at(11))
        self.bot.quiz_paused(self.at(12))
        self.bot.tick(self.at(20))                       # well inside a fresh 20-minute ladder
        self.assertFalse(self.notices.called)
        self.bot.tick(self.at(33))                       # 20 minutes after the pause: checks resume
        self.assertTrue(self.notices.called)

    def test_walking_away_without_pausing_ends_the_quiet_after_a_few_minutes(self):
        self.bot.quiz_activity(self.at(10), task_id=7)
        self.bot.tick(self.at(11))
        self.bot.tick(self.at(17))                       # busy time over
        self.assertIsNone(self.bot.busy_until)
        self.bot.tick(self.at(40))
        self.assertTrue(self.notices.called)


if __name__ == "__main__":
    unittest.main()
