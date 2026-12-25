"""Tests for quiz/manager.py (roadmap item 2c, the part that is not web or screen).
Planning and question making are stubbed; these cover starting, building ahead, answering,
listing, the review list, follow-up quizzes and what is allowed to leave the manager."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quiz import llm as llm_module
from quiz import engine
from quiz import manager as qm
from quiz import session as qs
from tests.test_quiz_session import grader, idea_question, stub_create

NOTES = "A sentence about a thing that is long enough to count as real notes. " * 6


def plan_of(n):
    return engine.PlanResult(topics=[engine.Topic(f"idea {i}", f"Thing {i} has the property answer {i} unique{i}.",
                                                  "context text " * 5) for i in range(n)])


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = qs.QuizStore(Path(self.folder.name) / "quizzes.json")

    def manager(self, ideas=12, failing=(), llm=None, background=False):
        self.patches = [mock.patch.object(engine, "plan_topics", return_value=plan_of(ideas)),
                        mock.patch.object(engine, "create_question", stub_create(failing))]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        return qm.QuizManager(self.store, llm=llm, background=background)


class Starting(Base):
    def test_a_quiz_starts_ready_with_the_first_part_built(self):
        m = self.manager()
        quiz = self.store.get(m.start(3, "Cell biology", NOTES))
        self.assertEqual((quiz.phase, len(quiz.parts), quiz.title, quiz.task_id), ("ready", 1, "Cell biology", 3))

    def test_too_little_or_too_much_text_is_refused(self):
        m = self.manager()
        with self.assertRaises(qm.QuizError):
            m.start(1, "x", "too short")
        with self.assertRaises(qm.QuizError):
            m.start(1, "x", "word " * 20_000)

    def test_notes_with_no_ideas_fail_with_a_reason(self):
        m = self.manager(ideas=0)
        quiz = self.store.get(m.start(1, "x", NOTES))
        self.assertEqual(quiz.phase, "failed")
        self.assertIn("separate ideas", quiz.note)

    def test_every_idea_failing_is_a_failed_quiz_not_a_crash(self):
        m = self.manager(ideas=3, failing={"idea 0", "idea 1", "idea 2"})
        quiz = self.store.get(m.start(1, "x", NOTES))
        self.assertEqual(quiz.phase, "failed")
        self.assertIn("good question", quiz.note)

    def test_an_unreachable_model_says_so_in_plain_words(self):
        m = self.manager()
        with mock.patch.object(engine, "plan_topics", side_effect=llm_module.LLMError("connection refused")):
            quiz = self.store.get(m.start(1, "x", NOTES))
        self.assertEqual(quiz.phase, "failed")
        self.assertIn("Ollama", quiz.note)

    def test_the_work_can_run_in_the_background(self):
        m = self.manager(background=True)
        quiz_id = m.start(1, "x", NOTES)
        m.wait()
        self.assertEqual(self.store.get(quiz_id).phase, "ready")


class BuildingAhead(Base):
    def test_one_part_is_kept_built_ahead_and_no_more(self):
        m = self.manager(ideas=20)
        quiz_id = m.start(1, "x", NOTES)
        self.assertEqual(len(self.store.get(quiz_id).parts), 1)
        m.view(quiz_id)
        self.assertEqual(len(self.store.get(quiz_id).parts), 2)       # built ahead
        m.view(quiz_id)
        self.assertEqual(len(self.store.get(quiz_id).parts), 2)       # not further

    def test_finishing_a_part_builds_the_one_after(self):
        m = self.manager(ideas=20, llm=grader(["correct"] * 5))
        quiz_id = m.start(1, "x", NOTES)
        m.view(quiz_id)
        for _ in range(5):
            m.answer(quiz_id, "x")
        self.assertEqual(len(self.store.get(quiz_id).parts), 3)

    def test_a_short_quiz_never_builds_a_second_part(self):
        m = self.manager(ideas=4)
        quiz_id = m.start(1, "x", NOTES)
        m.view(quiz_id)
        self.assertEqual(len(self.store.get(quiz_id).parts), 1)


class Answering(Base):
    def test_answers_are_graded_and_the_quiz_moves_on(self):
        m = self.manager(llm=grader(["correct", "incorrect"]))
        quiz_id = m.start(1, "x", NOTES)
        first = m.answer(quiz_id, "x")
        self.assertTrue(first["finished"])
        second = m.answer(quiz_id, "y")
        self.assertFalse(second["finished"])
        self.assertEqual(m.view(quiz_id)["number"], 2)

    def test_an_unknown_quiz_or_a_quiz_not_ready_is_a_plain_error(self):
        m = self.manager(ideas=0)
        with self.assertRaises(qm.QuizError):
            m.view(99)
        quiz_id = m.start(1, "x", NOTES)             # failed
        with self.assertRaises(qm.QuizError):
            m.answer(quiz_id, "x")

    def test_a_very_long_answer_is_refused(self):
        m = self.manager()
        quiz_id = m.start(1, "x", NOTES)
        with self.assertRaises(qm.QuizError):
            m.answer(quiz_id, "x" * 3000)


class Lists(Base):
    def test_the_quizzes_list_shows_status_task_and_expiry(self):
        m = self.manager(ideas=12, llm=grader(["correct"] * 10))
        a = m.start(5, "Cell biology", NOTES)
        row = m.listing()[0]
        self.assertEqual((row["title"], row["task_id"], row["status"]), ("Cell biology", 5, "Not started"))
        self.assertIn("T", row["expires"])
        m.answer(a, "x")
        self.assertEqual(m.listing()[0]["status"], "Part 1 of 2")
        for _ in range(9):
            m.answer(a, "x")
        self.assertEqual(m.listing()[0]["status"], "Done")

    def test_a_quiz_still_being_made_says_preparing(self):
        m = self.manager()
        quiz = qs.Quiz(self.store.next_id(), 1, "medium", "2026-12-25T10:00:00", [], [], title="T", phase="planning")
        self.store.save(quiz)
        self.assertEqual(m.listing()[0]["status"], "Preparing questions")

    def test_the_review_list_orders_failed_then_shaky_then_not_tested(self):
        m = self.manager(ideas=8, llm=grader(["incorrect", "incorrect", "incorrect",       # q1 failed
                                              "incorrect", "incorrect", "correct",         # q2 shaky
                                              "correct", "correct", "correct"]))
        quiz_id = m.start(1, "Biology", NOTES)
        for _ in range(9):
            m.answer(quiz_id, "x")
        kinds = [t["kind"] for t in m.review()]
        self.assertEqual(kinds[:2], ["failed", "shaky"])
        self.assertTrue(all(k == "not_tested" for k in kinds[2:]))
        self.assertEqual(m.review()[0]["quiz_title"], "Biology")

    def test_nothing_the_manager_returns_holds_a_hidden_answer_or_an_unfinished_source(self):
        m = self.manager(ideas=12, llm=grader(["correct"]))
        quiz_id = m.start(1, "Biology", NOTES)
        m.view(quiz_id)
        m.answer(quiz_id, "x")                         # question 1 finished, 2 to 10 are not
        everything = json.dumps([m.listing(), m.view(quiz_id), m.review(), m.summary(quiz_id)]).lower()
        quiz = self.store.get(quiz_id)
        for index, idea in enumerate(quiz.ideas):
            if idea.outcome:
                continue                       # a finished question may show its source
            self.assertNotIn(f"unique{index}.", everything, f"idea {index} leaked its source")
            self.assertNotIn(f"answer {index} unique{index}", everything, f"idea {index} leaked its answer")
        self.assertIn("unique", json.dumps(m.summary(quiz_id)))   # the finished one's source is allowed

    def test_not_tested_sources_stay_hidden_even_when_the_quiz_is_done(self):
        m = self.manager(ideas=8, llm=grader(["correct"] * 5))
        quiz_id = m.start(1, "Biology", NOTES)
        for _ in range(5):
            m.answer(quiz_id, "x")
        self.assertEqual(qs.state(self.store.get(quiz_id)), "done")      # 3 ideas still not tested
        text = json.dumps([m.summary(quiz_id), m.review()])
        for index in range(8):
            if not self.store.get(quiz_id).ideas[index].outcome:
                self.assertNotIn(f"unique{index}.", text)


class FollowUp(Base):
    def test_not_tested_topics_seed_the_next_quiz(self):
        m = self.manager(ideas=12)
        quiz_id = m.start(1, "Biology", NOTES)
        new_id = m.follow_up(quiz_id)
        new = self.store.get(new_id)
        self.assertEqual(new.title, "Next topics: Biology")
        self.assertEqual(len(new.ideas), 12)               # nothing answered yet: all 12 are still to ask
        self.assertEqual(new.phase, "ready")
        self.assertEqual(len(new.parts[0]), 5)

    def test_failed_and_shaky_topics_can_be_reattempted_with_fresh_questions(self):
        m = self.manager(ideas=5, llm=grader(["incorrect"] * 3 + ["correct"] * 4))
        quiz_id = m.start(1, "Biology", NOTES)
        for _ in range(7):
            m.answer(quiz_id, "x")
        new = self.store.get(m.follow_up(quiz_id, ("failed", "shaky")))
        self.assertEqual(len(new.ideas), 1)
        self.assertEqual(new.title, "Review: Biology")
        self.assertEqual(new.ideas[0].attempts, 0)          # a clean record

    def test_an_idea_that_keeps_failing_is_let_go_after_the_retry_limit(self):
        m = self.manager(ideas=6, failing={"idea 5"})
        quiz_id = m.start(1, "x", NOTES)
        broken = lambda q: next(i for i in q.ideas if i.label == "idea 5")
        self.assertEqual(broken(self.store.get(quiz_id)).tries, 1)
        second = self.store.get(m.follow_up(quiz_id))
        self.assertTrue(any(i.label == "idea 5" for i in second.ideas))        # tried again once more
        third_id = m.follow_up(second.id)                                      # idea 5 failed again: 2 tries
        self.assertFalse(any(i.label == "idea 5" for i in self.store.get(third_id).ideas))

    def test_nothing_left_is_a_plain_error(self):
        m = self.manager(ideas=5, llm=grader(["correct"] * 5))
        quiz_id = m.start(1, "x", NOTES)
        for _ in range(5):
            m.answer(quiz_id, "x")
        with self.assertRaises(qm.QuizError):
            m.follow_up(quiz_id)
        with self.assertRaises(qm.QuizError):
            m.follow_up(quiz_id, ("banana",))


if __name__ == "__main__":
    unittest.main()
