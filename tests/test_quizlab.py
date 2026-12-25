"""Tests for the report logic and the guided grading in tools/quiz_lab.py. Run with:  python -m unittest -v"""

import builtins
import contextlib
import io
import unittest
from argparse import Namespace
from collections import Counter
from unittest import mock

from quiz import llm
from tools import quiz_lab
from tools.quiz_lab import Tally, report_lines
from tests.test_quiz_engine import NOTES, FakeLLM, make


def perfect(n=10) -> Tally:
    t = Tally(requested=n, accepted=n, seconds=[
              20.0] * n, graded=n, correct=n, clear=n)
    t.difficulty = Counter({"r": n})
    return t


def outcome(lines):
    return {label: ok for label, _, ok in lines}


class Report(unittest.TestCase):
    def test_a_perfect_run_meets_every_target(self):
        t = perfect()
        t.grader["right"]["correct"] = 5
        t.grader["wrong"]["incorrect"] = 5
        t.grader["half"]["partial"] = 5
        t.hints_tested = 5
        self.assertTrue(all(outcome(report_lines(t)).values()))

    def test_a_single_leak_fails(self):
        t = perfect()
        t.leaks = 1
        self.assertFalse(outcome(report_lines(t))[
                         "Question or hint gave the answer away"])

    def test_a_wrong_answer_marked_correct_fails(self):
        t = perfect()
        t.grader["wrong"]["correct"] = 1
        t.grader["wrong"]["incorrect"] = 4
        self.assertFalse(outcome(report_lines(t))[
                         "Grader: wrong answers marked correct"])

    def test_correctness_below_ninety_percent_fails(self):
        t = perfect(10)
        t.correct = 8
        self.assertFalse(outcome(report_lines(t))["Hidden answer is correct"])

    def test_too_few_questions_fails_completion(self):
        t = perfect(10)
        t.accepted = 6
        self.assertFalse(outcome(report_lines(t))[
                         "Questions that passed every check"])

    def test_slow_runs_fail_the_time_target(self):
        t = perfect()
        t.seconds = [200.0] * 10
        self.assertFalse(outcome(report_lines(t))["Median time per question"])

    def test_nothing_measured_means_no_lines(self):
        self.assertEqual(report_lines(Tally()), [])


class GradingSession(unittest.TestCase):
    """Runs the real batch loop with a fake model and scripted keyboard input."""

    def run_session(self, typed, test_grader=1):
        class Always(FakeLLM):
            asked = 0

            def __call__(self, system, user, schema, temperature=0.0, max_tokens=300):
                if "topics" in schema["properties"]:
                    return {"topics": [
                        {"label": "Mitochondria make ATP", "evidence": make()["evidence"]},
                        {"label": "Ribosomes build proteins",
                         "evidence": "Ribosomes build proteins from amino acids."}]}
                if "evidence" in schema["properties"]:
                    self.asked += 1
                    if self.asked == 1:
                        self.last = make()
                    else:
                        # a different idea, with its own sentence and answer
                        self.last = make(question="Which structures build proteins from amino acids?",
                                         answer="Ribosomes", hint="Think about protein building.",
                                         evidence="Ribosomes build proteins from amino acids.")
                    return self.last
                if set(schema["properties"]) == {"answer"}:
                    return {"answer": self.last["answer"]}
                if "verdict" in schema["properties"]:
                    # a stand-in grader: right when the typed answer names the reference
                    typed_answer = user.split("<student_answer>")[1].lower()
                    reference = user.split("Reference answer:")[1].split("\n")[0]
                    right = reference.lower().split()[-1] in typed_answer
                    return {"verdict": "correct" if right else "incorrect", "missing": []}
                return super().__call__(system, user, schema, temperature, max_tokens)

        keys = iter(typed)

        def keyboard(prompt=""):
            try:
                return next(keys)
            except StopIteration:
                raise EOFError          # what a real terminal does when input ends

        notes = NOTES
        args = Namespace(batch=2, grade=True, test_grader=test_grader,
                         difficulty="medium", reveal=False)
        out = io.StringIO()
        with mock.patch.object(llm, "chat_json", Always()), \
                mock.patch.object(builtins, "input", keyboard), \
                contextlib.redirect_stdout(out):
            quiz_lab.run_batch(notes, args)
        return out.getvalue()

    def test_a_clean_session_passes(self):
        typed = (
            # question 1: leak? correct? clear? difficulty
            ["n", "y", "y", "r",
             # grader test: right, wrong, hint leaked?, half
             "the mitochondria", "the nucleus", "n", "something about respiration"]
            # question 2
            + ["n", "y", "y", "r"]
        )
        text = self.run_session(typed)
        self.assertIn("=== report against the targets ===", text)
        self.assertIn("Question or hint gave the answer away: 0 of 2", text)
        self.assertIn("Grader: right answers marked correct: 1 of 1", text)
        self.assertIn("Every target was met.", text)

    def test_a_leak_judgement_shows_up_as_a_failure(self):
        text = self.run_session(
            ["y", "y", "y", "r", "n", "y", "y", "r"], test_grader=0)
        self.assertIn(
            "FAIL  Question or hint gave the answer away: 1 of 2", text)

    def test_the_answer_is_hidden_until_the_leak_question_is_asked(self):
        asked_before_reveal = []
        original = quiz_lab.ask_yn

        def watching(prompt):
            if "give the answer away" in prompt:
                asked_before_reveal.append(True)
            return original(prompt)
        typed = ["n", "y", "y", "r", "n", "y", "y", "r"]
        with mock.patch.object(quiz_lab, "ask_yn", watching):
            text = self.run_session(typed, test_grader=0)
        first_question = text.split(
            "--- question 1 ---")[1].split("--- question 2 ---")[0]
        self.assertLess(first_question.index("Hint:"),
                        first_question.index("Answer:"))
        self.assertTrue(asked_before_reveal)

    def test_stopping_early_still_prints_a_report(self):
        # input runs out mid-grading
        text = self.run_session(["n", "y", "y", "r"], test_grader=0)
        self.assertIn("Stopped early", text)
        self.assertIn("=== report against the targets ===", text)


if __name__ == "__main__":
    unittest.main()
