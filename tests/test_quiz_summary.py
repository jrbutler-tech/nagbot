"""Tests for quiz/summary.py (roadmap item 2b), on hand-made quiz records."""

import json
import unittest

from quiz import session as qs
from quiz import summary as summ
from tests.test_quiz_session import idea_question, make_quiz


def answered(quiz, outcomes: dict, no_question=()):
    """Build one part of 5 and set each idea's outcome: {index: (outcome, attempts)}."""
    part = []
    for index, idea in enumerate(quiz.ideas):
        if index in no_question:
            idea.status, idea.tries = qs.NO_QUESTION, 1
            continue
        if len(part) >= qs.PART_SIZE:
            break
        q = idea_question(idea.label)
        idea.status, idea.question, idea.part = qs.ASKED, q.__dict__.copy(), 0
        part.append(index)
        if index in outcomes:
            idea.outcome, idea.attempts = outcomes[index]
    quiz.parts.append(part)
    return part


OUTCOMES = {0: (qs.CORRECT, 1), 1: (qs.CORRECT, 2), 2: (qs.CORRECT, 3),
            3: (qs.WRONG_AFTER_3, 3), 4: (qs.CORRECT, 1)}


class Groups(unittest.TestCase):
    def test_the_four_groups_after_a_part(self):
        quiz = make_quiz(8)
        answered(quiz, OUTCOMES)
        result = summ.summarize(quiz, part=0)
        self.assertEqual([e["label"] for e in result["passed"]], ["idea 0", "idea 1", "idea 4"])
        self.assertEqual([e["label"] for e in result["shaky"]], ["idea 2"])
        self.assertEqual([e["label"] for e in result["failed"]], ["idea 3"])
        self.assertEqual(sorted(e["label"] for e in result["not_tested"]), ["idea 5", "idea 6", "idea 7"])
        self.assertTrue(result["part_finished"])
        self.assertEqual(result["counts"], {"passed": 3, "shaky": 1, "failed": 1, "not_tested": 3})

    def test_attempts_and_the_shaky_notice_are_shown(self):
        quiz = make_quiz(5)
        answered(quiz, OUTCOMES)
        result = summ.summarize(quiz, part=0)
        self.assertEqual(result["passed"][1]["attempts"], 2)
        self.assertEqual(result["shaky"][0]["notice"], "May need a little more review")
        self.assertEqual(result["failed"][0]["attempts"], 3)

    def test_a_question_the_system_could_not_make_is_never_failed(self):
        quiz = make_quiz(7)
        answered(quiz, OUTCOMES, no_question=(1,))
        result = summ.summarize(quiz, part=0)
        self.assertNotIn("idea 1", [e["label"] for e in result["failed"]])
        broken = next(e for e in result["not_tested"] if e["label"] == "idea 1")
        self.assertIn("No good question", broken["reason"])
        self.assertEqual(len(result["failed"]), 1)

    def test_an_unfinished_part_lists_unanswered_questions_as_not_tested(self):
        quiz = make_quiz(5)
        answered(quiz, {0: (qs.CORRECT, 1)})
        result = summ.summarize(quiz, part=0)
        self.assertFalse(result["part_finished"])
        self.assertEqual(len(result["not_tested"]), 4)
        self.assertTrue(all(e["reason"] == "Not answered yet" for e in result["not_tested"]))

    def test_the_whole_quiz_summary_covers_every_built_part(self):
        quiz = make_quiz(10)
        answered(quiz, OUTCOMES)
        self.assertEqual(summ.summarize(quiz)["counts"]["passed"], 3)
        self.assertIsNone(summ.summarize(quiz)["part"])


class ReviewList(unittest.TestCase):
    def test_failed_then_shaky_then_not_tested(self):
        quiz = make_quiz(8)
        answered(quiz, OUTCOMES)
        review = summ.review_list(quiz)
        self.assertEqual([e["kind"] for e in review],
                         ["failed", "shaky", "not_tested", "not_tested", "not_tested"])
        self.assertEqual(review[0]["label"], "idea 3")

    def test_passed_topics_are_not_on_the_list(self):
        quiz = make_quiz(5)
        answered(quiz, {i: (qs.CORRECT, 1) for i in range(5)})
        self.assertEqual(summ.review_list(quiz), [])

    def test_each_review_topic_shows_its_source_once_finished(self):
        quiz = make_quiz(5)
        answered(quiz, OUTCOMES)
        failed, shaky = summ.review_list(quiz)[:2]
        self.assertEqual(failed["source"], quiz.ideas[3].evidence)
        self.assertEqual(shaky["source"], quiz.ideas[2].evidence)


class Secrecy(unittest.TestCase):
    def test_no_source_or_answer_for_a_question_still_to_come(self):
        quiz = make_quiz(8)
        answered(quiz, {0: (qs.CORRECT, 1), 1: (qs.WRONG_AFTER_3, 3)})
        text = json.dumps(summ.summarize(quiz, part=0))
        for index in (2, 3, 4, 5, 6, 7):                 # unanswered, or not asked yet
            self.assertNotIn(f"answer {index} unique{index}", text)
        for index in range(8):                           # no reference answer anywhere, ever
            self.assertNotIn(f"Answer {index} unique{index}", text)

    def test_sources_of_finished_questions_may_show(self):
        quiz = make_quiz(5)
        answered(quiz, {0: (qs.CORRECT, 1)})
        self.assertIn("unique0", json.dumps(summ.summarize(quiz, part=0)["passed"]))

    def test_not_tested_sources_appear_only_when_the_quiz_is_over(self):
        quiz = make_quiz(8)
        answered(quiz, OUTCOMES)
        during = summ.summarize(quiz, part=0)["not_tested"]
        after = summ.summarize(quiz, part=0, final=True)["not_tested"]
        self.assertTrue(all("source" not in e for e in during))
        self.assertTrue(all("source" in e for e in after))
        self.assertTrue(all("source" not in e for e in summ.review_list(quiz)[2:]))
        self.assertTrue(all("source" in e for e in summ.review_list(quiz, final=True)[2:]))


class AfterPlaying(unittest.TestCase):
    def test_summary_of_a_part_played_through_submit(self):
        from unittest import mock
        from quiz import engine
        from tests.test_quiz_session import grader, stub_create
        quiz = make_quiz(5)
        with mock.patch.object(engine, "create_question", stub_create()):
            qs.build_next_part(quiz)
        # question 1 right; question 2: wrong, then right; question 3: wrong three times;
        # questions 4 and 5 right
        script = ["correct", "incorrect", "correct", "incorrect", "incorrect", "incorrect", "correct", "correct"]
        grade = grader(script)
        for text in ("a", "b", "c", "d", "e", "f", "g", "h"):
            qs.submit(quiz, text, llm=grade)
        result = summ.summarize(quiz, part=0)
        self.assertTrue(result["part_finished"])
        self.assertEqual(result["counts"], {"passed": 4, "shaky": 0, "failed": 1, "not_tested": 0})


if __name__ == "__main__":
    unittest.main()
