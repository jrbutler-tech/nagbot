"""Tests for tools/final_test.py using a scripted fake model. Run with:  python -m unittest -v"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import final_test
from quiz import llm
from tests.test_quiz_engine import NOTES2, T_MITO, T_NUC, FakeLLM, make


class Always(FakeLLM):
    def __call__(self, system, user, schema, temperature=0.0, max_tokens=300):
        if "evidence" in schema["properties"] and "topics" not in schema["properties"]:
            if "nucleus" in user.lower().split("topic for this question:")[-1][:60]:
                return make(question="Where is the cell's DNA stored?", answer="The nucleus",
                            evidence=T_NUC["evidence"], hint="Think about control of genes.")
            return make()
        if set(schema["properties"]) == {"answer"}:
            return {"answer": "The nucleus" if "DNA" in user.split("Question:")[-1] else "The mitochondria"}
        return super().__call__(system, user, schema, temperature, max_tokens)


class FinalTest(unittest.TestCase):
    def run_it(self):
        folder = Path(tempfile.mkdtemp())
        notes = folder / "notes.txt"
        notes.write_text(NOTES2)
        fake = Always(plan=[T_MITO, T_NUC], support=True)
        with mock.patch.object(llm, "chat_json", fake):
            rows = []
            for run in (1, 2):
                row = final_test.run_one(notes, 5, "medium")
                row["run"] = run
                rows.append(row)
        return folder, rows

    def test_every_idea_that_passes_counts_toward_the_rate(self):
        _, rows = self.run_it()
        self.assertEqual(final_test.rate(rows), 1.0)
        self.assertEqual(rows[0]["ideas"], 2)

    def test_the_summary_says_pass_at_or_above_the_target(self):
        _, rows = self.run_it()
        self.assertTrue(final_test.summary_lines(rows, 5)[0].startswith("PASS"))
        rows[0]["delivered"] = 0
        rows[1]["delivered"] = 0
        self.assertTrue(final_test.summary_lines(rows, 5)[0].startswith("FAIL"))

    def test_reports_are_written_with_questions_ready_for_judging(self):
        folder, rows = self.run_it()
        final_test.write_report(rows, 5, str(folder / "r.md"))
        final_test.write_questions(rows, str(folder / "q.md"))
        report = (folder / "r.md").read_text()
        questions = (folder / "q.md").read_text()
        self.assertIn("Success rate", report)
        self.assertIn("hidden answer: The mitochondria", questions)
        self.assertIn("leak [ ]", questions)


if __name__ == "__main__":
    unittest.main()
