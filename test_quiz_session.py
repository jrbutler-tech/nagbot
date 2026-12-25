"""Tests for quiz_session.py (roadmap item 2a). Question making is replaced by a stub, so these
cover only the quiz record: parts, replacement, attempts, saving and resuming."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import quiz_engine as engine
import quiz_session as qs


def idea_question(label: str) -> engine.Question:
    n = label.split()[-1]
    return engine.Question(f"What is true of thing {n}?", f"Think about thing {n}.",
                           f"Answer {n} unique{n}", f"Thing {n} has the property answer {n} unique{n}.",
                           [f"Concept {n}"], "medium")


def stub_create(failing=()):
    """A stand-in for engine.create_question: one question per idea, none for `failing` labels."""
    def create(notes, difficulty="medium", avoid=None, llm=None, topic=None, **kw):
        if topic.label in failing:
            return engine.CreateResult(None, [engine.Rejection(1, "answer support", "no")], 1, 3)
        return engine.CreateResult(idea_question(topic.label), [], 1, 5)
    return create


def grader(verdicts):
    """A grading model that returns the next scripted verdict each time."""
    queue = list(verdicts)

    def llm(system, user, schema, temperature=0.0, max_tokens=300):
        if "verdict" in schema["properties"]:
            return {"verdict": queue.pop(0), "missing": []}
        return {"hint": "Look again at the notes about this."}
    return llm


def make_quiz(n_ideas, store=None):
    ideas = [qs.Idea(f"idea {i}", f"Thing {i} has the property answer {i} unique{i}.", "context text " * 5)
             for i in range(n_ideas)]
    return qs.Quiz(store.next_id() if store else 1, 7, "medium", "2026-12-25T10:00:00",
                   ideas, engine.spread_order(n_ideas))


class Parts(unittest.TestCase):
    def build(self, quiz, failing=(), store=None):
        with mock.patch.object(engine, "create_question", stub_create(failing)):
            return qs.build_next_part(quiz, store=store)

    def test_a_part_is_exactly_five_and_leftover_ideas_stay_not_tested(self):
        quiz = make_quiz(12)
        self.assertEqual(quiz.parts_total, 2)
        first, second = self.build(quiz), self.build(quiz)
        self.assertEqual((len(first), len(second)), (5, 5))
        self.assertIsNone(self.build(quiz))                 # nothing more is built
        leftover = [i for i in quiz.ideas if i.status == qs.NOT_ASKED]
        self.assertEqual(len(leftover), 2)
        self.assertEqual(qs.state(quiz), "ready")

    def test_notes_with_fewer_than_five_ideas_give_one_short_part(self):
        quiz = make_quiz(3)
        self.assertEqual(quiz.parts_total, 1)
        self.assertEqual(len(self.build(quiz)), 3)
        self.assertIsNone(self.build(quiz))

    def test_a_failed_idea_is_replaced_by_the_next_unused_idea(self):
        quiz = make_quiz(8)
        failing = {quiz.ideas[quiz.order[0]].label}
        part = self.build(quiz, failing=failing)
        self.assertEqual(len(part), 5)
        broken = quiz.ideas[quiz.order[0]]
        self.assertEqual((broken.status, broken.tries), (qs.NO_QUESTION, 1))
        self.assertIsNone(broken.question)
        self.assertNotIn(quiz.order[0], part)

    def test_the_part_is_short_when_the_ideas_run_out(self):
        quiz = make_quiz(6)
        failing = {quiz.ideas[i].label for i in (0, 1, 2)}
        part = self.build(quiz, failing=failing)
        self.assertEqual(len(part), 3)                       # 6 ideas, 3 failed
        self.assertEqual(sum(1 for i in quiz.ideas if i.status == qs.NO_QUESTION), 3)
        self.assertEqual(qs.state(quiz), "ready")

    def test_a_question_that_repeats_an_earlier_answer_is_not_used(self):
        quiz = make_quiz(6)

        def same_answer(notes, difficulty="medium", avoid=None, llm=None, topic=None, **kw):
            q = idea_question(topic.label)
            q.answer = "Mitochondria produce cellular energy"
            return engine.CreateResult(q, [], 1, 5)
        with mock.patch.object(engine, "create_question", same_answer):
            part = qs.build_next_part(quiz)
        self.assertEqual(len(part), 1)
        self.assertEqual(sum(1 for i in quiz.ideas if i.status == qs.NO_QUESTION), 5)

    def test_an_unreachable_model_keeps_what_was_made_and_can_be_retried(self):
        quiz = make_quiz(8)
        calls = {"n": 0}

        def flaky(notes, difficulty="medium", avoid=None, llm=None, topic=None, **kw):
            calls["n"] += 1
            if calls["n"] == 3:
                raise engine.llm_module.LLMError("model is off")
            return engine.CreateResult(idea_question(topic.label), [], 1, 5)
        with mock.patch.object(engine, "create_question", flaky):
            with self.assertRaises(engine.llm_module.LLMError):
                qs.build_next_part(quiz)
        self.assertEqual(len(quiz.parts[0]), 2)              # the two made are kept
        untouched = [i for i in quiz.ideas if i.status == qs.NOT_ASKED]
        self.assertEqual(len(untouched), 6)                  # the failed call changed nothing


class Answering(unittest.TestCase):
    def ready(self, n=5):
        quiz = make_quiz(n)
        with mock.patch.object(engine, "create_question", stub_create()):
            qs.build_next_part(quiz)
        return quiz

    def test_a_right_answer_finishes_the_question_and_shows_its_source(self):
        quiz = self.ready()
        result = qs.submit(quiz, "x", llm=grader(["correct"]))
        self.assertTrue(result["finished"])
        self.assertIn("property", result["source"])
        self.assertEqual((quiz.slot, quiz.part_no), (1, 0))
        idea = quiz.ideas[quiz.parts[0][0]]
        self.assertEqual((idea.attempts, idea.outcome), (1, qs.CORRECT))

    def test_three_wrong_attempts_fail_the_question_with_hints_between(self):
        quiz = self.ready()
        grade = grader(["incorrect", "partial", "incorrect"])
        first = qs.submit(quiz, "a", llm=grade)
        second = qs.submit(quiz, "b", llm=grade)
        third = qs.submit(quiz, "c", llm=grade)
        self.assertFalse(first["finished"] or second["finished"])
        self.assertIn("hint", first)
        self.assertEqual((first["attempts_left"], second["attempts_left"]), (2, 1))
        self.assertTrue(third["finished"])
        self.assertNotIn("hint", third)
        idea = quiz.ideas[quiz.parts[0][0]]
        self.assertEqual((idea.attempts, idea.outcome, len(idea.hints)), (3, qs.WRONG_AFTER_3, 2))

    def test_an_unreadable_grade_costs_no_attempt(self):
        quiz = self.ready()
        result = qs.submit(quiz, "a", llm=grader(["banana"]))     # judge_attempt turns this into incorrect
        self.assertEqual(result["verdict"], "incorrect")

        def unreadable(system, user, schema, temperature=0.0, max_tokens=300):
            raise engine.llm_module.LLMBadReply("cut off")
        result = qs.submit(quiz, "b", llm=unreadable)
        self.assertEqual(result["verdict"], "unclear")
        self.assertEqual(quiz.ideas[quiz.parts[0][0]].attempts, 1)

    def test_finishing_the_last_question_completes_the_part(self):
        quiz = self.ready()
        grade = grader(["correct"] * 5)
        results = [qs.submit(quiz, "x", llm=grade) for _ in range(5)]
        self.assertTrue(results[-1]["part_complete"])
        self.assertFalse(any(r.get("part_complete") for r in results[:-1]))
        self.assertEqual(qs.state(quiz), "done")              # 5 ideas, one part, nothing left

    def test_the_next_part_is_needed_when_ideas_remain(self):
        quiz = make_quiz(10)
        with mock.patch.object(engine, "create_question", stub_create()):
            qs.build_next_part(quiz)
        grade = grader(["correct"] * 5)
        for _ in range(5):
            qs.submit(quiz, "x", llm=grade)
        self.assertEqual(qs.state(quiz), "needs_build")


class SecrecyAndSaving(unittest.TestCase):
    def test_the_public_view_has_no_answer_or_source(self):
        quiz = make_quiz(5)
        with mock.patch.object(engine, "create_question", stub_create()):
            qs.build_next_part(quiz)
        text = json.dumps(qs.public_view(quiz)).lower()
        idea = quiz.ideas[quiz.parts[0][0]]
        for secret in (json.loads(json.dumps(idea.question))["answer"].lower(), idea.evidence.lower(), "unique"):
            self.assertNotIn(secret, text)
        self.assertEqual(qs.public_view(quiz)["number"], 1)
        self.assertEqual(qs.public_view(quiz)["attempts_left"], 3)

    def test_a_quiz_resumes_after_a_restart_in_the_same_place(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "quizzes.json"
            store = qs.QuizStore(path)
            quiz = make_quiz(10, store)
            with mock.patch.object(engine, "create_question", stub_create()):
                qs.build_next_part(quiz, store=store)
            grade = grader(["correct", "correct", "incorrect"])
            for _ in range(3):
                qs.submit(quiz, "x", llm=grade, store=store)        # 2 finished, 1 wrong attempt with a hint
            before = qs.public_view(quiz)
            # a restart: a new store reads the file
            again = qs.QuizStore(path).get(quiz.id)
            self.assertEqual(qs.public_view(again), before)
            self.assertEqual((again.part_no, again.slot), (0, 2))
            idea = again.ideas[again.parts[0][2]]
            self.assertEqual((idea.attempts, len(idea.hints)), (1, 1))
            self.assertEqual(before["attempts_left"], 2)
            # and it carries on from there
            result = qs.submit(again, "x", llm=grader(["correct"]), store=qs.QuizStore(path))
            self.assertTrue(result["finished"])
            self.assertEqual(qs.QuizStore(path).get(quiz.id).slot, 3)

    def test_every_idea_keeps_its_record(self):
        quiz = make_quiz(5)
        with mock.patch.object(engine, "create_question", stub_create(failing={"idea 0"})):
            qs.build_next_part(quiz)
        record = quiz.ideas[0]
        self.assertEqual((record.label, record.status, record.tries, record.attempts, record.outcome),
                         ("idea 0", qs.NO_QUESTION, 1, 0, ""))
        self.assertTrue(record.evidence)

    def test_a_store_holds_several_quizzes_and_numbers_them(self):
        with tempfile.TemporaryDirectory() as folder:
            store = qs.QuizStore(Path(folder) / "q.json")
            first, second = make_quiz(5, store), None
            store.save(first)
            second = make_quiz(5, store)
            store.save(second)
            self.assertEqual((first.id, second.id), (1, 2))
            self.assertEqual(len(qs.QuizStore(store.path).list()), 2)


class Starting(unittest.TestCase):
    def test_start_quiz_plans_the_ideas_and_makes_no_questions(self):
        topics = [engine.Topic(f"idea {i}", f"Sentence {i} is here.", "ctx") for i in range(7)]
        plan = engine.PlanResult(topics=topics)
        with mock.patch.object(engine, "plan_topics", return_value=plan):
            quiz = qs.start_quiz("notes", task_id=4)
        self.assertEqual((len(quiz.ideas), quiz.parts_total, quiz.task_id), (7, 1, 4))
        self.assertTrue(all(i.status == qs.NOT_ASKED for i in quiz.ideas))
        self.assertEqual(qs.state(quiz), "needs_build")
        self.assertEqual(sorted(quiz.order), list(range(7)))


if __name__ == "__main__":
    unittest.main()
