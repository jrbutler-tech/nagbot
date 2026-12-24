"""Tests for quiz_checks.py. Run with:  python -m unittest -v"""

import random
import unittest

import quiz_checks as qc


class Normalize(unittest.TestCase):
    def test_punctuation_case_and_separators(self):
        self.assertEqual(qc.normalize(
            "Mitochondria, the Powerhouse!"), "mitochondria the powerhouse")
        self.assertEqual(qc.normalize("HW1_Practice"), "hw1 practice")
        self.assertEqual(qc.normalize("Standard 2.2."), "standard 2.2")


class Leaks(unittest.TestCase):
    ANSWER = "The mitochondria"

    def test_clean_question_does_not_leak(self):
        self.assertFalse(qc.answer_leaks(
            "Which organelle makes most of a cell's ATP?", self.ANSWER)[0])

    def test_answer_in_question_leaks(self):
        text = "The mitochondria make ATP. Which organelle does that?"
        self.assertTrue(qc.answer_leaks(text, self.ANSWER)[0])

    def test_plural_and_singular_count_as_the_same_word(self):
        self.assertTrue(qc.answer_leaks(
            "Which enzymes speed up reactions?", "enzyme")[0])

    def test_numbers_leak_exactly(self):
        self.assertTrue(qc.answer_leaks(
            "What is 299792458 called in physics?", "299792458 m/s")[0])
        self.assertFalse(qc.answer_leaks(
            "What is the speed of light in a vacuum?", "299792458 m/s")[0])

    def test_long_answers_need_most_key_terms_to_leak(self):
        answer = "photosynthesis converts light energy into chemical energy stored in glucose"
        self.assertFalse(qc.answer_leaks(
            "How does a plant use light energy?", answer)[0])
        self.assertTrue(qc.answer_leaks(
            "Photosynthesis converts light energy into chemical energy; where is it stored?", answer)[0])

    def test_single_letter_answers(self):
        # the literal word still counts as a leak...
        self.assertTrue(qc.answer_leaks("What is the variable x?", "x")[0])
        # ...but with no key terms to compare, only the model check can judge hints
        self.assertFalse(qc.answer_leaks(
            "Which letter names the unknown quantity?", "x")[0])

    def test_hint_alone_and_together(self):
        question = "Which organelle makes most of a cell's ATP?"
        self.assertTrue(qc.hint_leaks(
            question, "It is the mitochondria.", "The mitochondria")[0])
        self.assertFalse(qc.hint_leaks(
            question, "Think about cellular respiration.", "The mitochondria")[0])
        # neither text leaks alone, but together they give the answer away
        answer = "light energy becomes chemical energy in glucose"
        self.assertFalse(qc.answer_leaks(
            "Where does light energy go in a leaf?", answer)[0])
        self.assertTrue(qc.hint_leaks("Where does light energy go in a leaf?",
                                      "It becomes chemical energy stored in glucose.", answer)[0])


class Evidence(unittest.TestCase):
    NOTES = ("The mitochondria are the organelles that make most of the cell's ATP "
             "through cellular respiration.\n\nThe nucleus stores DNA.")

    def test_real_quote_passes_even_with_different_punctuation(self):
        quote = "the mitochondria are the organelles that make most of the cell's ATP through cellular respiration"
        self.assertTrue(qc.evidence_in_notes(self.NOTES, quote)[0])

    def test_invented_or_paraphrased_evidence_fails(self):
        self.assertFalse(qc.evidence_in_notes(
            self.NOTES, "Mitochondria generate nearly all cellular energy via the Krebs cycle.")[0])

    def test_too_short_evidence_fails(self):
        self.assertFalse(qc.evidence_in_notes(self.NOTES, "The nucleus")[0])

    def test_answer_must_appear_in_evidence(self):
        evidence = "The mitochondria make most of the cell's ATP."
        self.assertTrue(qc.answer_supported("Mitochondria", evidence)[0])
        self.assertFalse(qc.answer_supported("The nucleus", evidence)[0])


class Matching(unittest.TestCase):
    def test_right_answers_match(self):
        self.assertTrue(qc.answer_matches(
            "it's the mitochondria", "The mitochondria"))
        self.assertTrue(qc.answer_matches("4", "4"))

    def test_wrong_answers_do_not(self):
        self.assertFalse(qc.answer_matches("the nucleus", "The mitochondria"))
        self.assertFalse(qc.answer_matches("", "The mitochondria"))

    def test_dumping_every_word_does_not_pass(self):
        dump = " ".join(["nucleus ribosome golgi vacuole"]
                        * 6) + " mitochondria"
        self.assertFalse(qc.answer_matches(dump, "mitochondria"))


class WordLists(unittest.TestCase):
    REF = "It serves as the unit for amount of substance."

    def test_a_bare_list_of_keywords_is_caught(self):
        self.assertTrue(qc.is_word_list("amount, mole, substance, unit", self.REF))
        self.assertTrue(qc.is_word_list("unit; amount; substance", self.REF))
        self.assertTrue(qc.is_word_list("- unit\n- amount\n- substance", self.REF))

    def test_real_answers_are_not_lists(self):
        self.assertFalse(qc.is_word_list("It is the unit for amount of substance", self.REF))
        self.assertFalse(qc.is_word_list("A salt and water", "A salt and water"))
        # two items is an answer like "salt, water", not a dump
        self.assertFalse(qc.is_word_list("salt, water", "A salt and water"))
        # a clause is not a short item
        self.assertFalse(qc.is_word_list(
            "it shifts toward the endothermic side, because heat is absorbed, so it favours products",
            "It shifts toward the endothermic reaction"))

    def test_a_list_is_fine_when_the_answer_is_a_list(self):
        self.assertFalse(qc.is_word_list("red, green, blue", "red, green and blue, in that order, no"))
        self.assertFalse(qc.is_word_list("red, green, blue", "red, green, blue"))


class DraftShape(unittest.TestCase):
    def test_concepts_drop_leaks_duplicates_and_extras(self):
        concepts = ["Cellular respiration", "the mitochondria", "cellular respiration",
                    "Organelles", "ATP", "Cell energy", "Extra"]
        cleaned = qc.clean_concepts(concepts, "The mitochondria")
        self.assertNotIn("the mitochondria", cleaned)
        self.assertEqual(len(cleaned), 4)
        self.assertEqual(len({c.lower() for c in cleaned}), 4)

    def test_concepts_tolerate_garbage(self):
        self.assertEqual(qc.clean_concepts("not a list", "x"), [])
        self.assertEqual(qc.clean_concepts([None, 3, ""], "x"), [])

    def test_valid_draft(self):
        good = {"question": "Which organelle makes ATP?", "hint": "Think respiration.",
                "answer": "Mitochondria", "evidence": "x" * 30, "concepts": ["a"]}
        self.assertTrue(qc.valid_draft(good)[0])
        self.assertFalse(qc.valid_draft({**good, "hint": ""})[0])
        self.assertFalse(qc.valid_draft({**good, "concepts": "a"})[0])
        self.assertFalse(qc.valid_draft("text")[0])

    def test_excerpt_fits_and_cuts_at_paragraphs(self):
        notes = "\n\n".join(
            f"Paragraph {i}. " + "word " * 80 for i in range(30))
        piece = qc.pick_excerpt(notes, 1000, random.Random(1))
        self.assertLessEqual(len(piece), 1000)
        self.assertTrue(all(p.startswith("Paragraph")
                        for p in piece.split("\n\n")))
        self.assertEqual(qc.pick_excerpt("short notes", 1000), "short notes")


class RepeatsAndPartialHintLeaks(unittest.TestCase):
    def test_a_reworded_copy_of_an_earlier_question_is_a_repeat(self):
        old = ["How does the folding of the inner membrane into cristae relate to ATP production?"]
        self.assertTrue(qc.repeats("How does the folding of the inner membrane into cristae "
                                   "relate to the mitochondria's role in producing ATP?", old)[0])

    def test_a_long_restatement_of_a_short_question_is_a_repeat(self):
        old = ["Why does scarcity force people to make choices?"]
        self.assertTrue(qc.repeats("How does the existence of scarcity force individuals to make "
                                   "choices, and what specific value do they sacrifice?", old)[0])

    def test_a_different_question_is_not_a_repeat(self):
        old = ["How does the folding of the inner membrane into cristae relate to ATP production?"]
        self.assertFalse(qc.repeats("What does the nucleolus do inside the nucleus?", old)[0])

    def test_a_hint_that_hands_over_most_of_a_long_answer_leaks(self):
        leaks, _ = qc.hint_leaks(
            "How does the structure of cristae relate to the function of mitochondria?",
            "Look up terms like 'surface area' and 'energy production'.",
            "Cristae increase surface area for energy production.")
        self.assertTrue(leaks)

    def test_a_hint_with_only_the_questions_own_words_is_fine(self):
        leaks, _ = qc.hint_leaks(
            "Which organelle makes most of a cell's ATP?",
            "Think about cellular respiration.", "The mitochondria")
        self.assertFalse(leaks)


class CleanNotes(unittest.TestCase):
    def test_hyphenated_line_breaks_are_rejoined_and_bullets_dropped(self):
        text = "\u2022 Photosynthesis happens in the chloro-\nplasts of plant cells.\n\n\u2022 Second point."
        cleaned = qc.clean_notes(text)
        self.assertIn("Photosynthesis happens in the chloroplasts of plant cells.", cleaned)
        self.assertNotIn("\u2022", cleaned)

    def test_wrapped_lines_become_one_paragraph_and_page_numbers_go(self):
        cleaned = qc.clean_notes("The cell wall is made\nof cellulose.\n\nPage 42\n\nNext idea here.")
        self.assertIn("The cell wall is made of cellulose.", cleaned)
        self.assertNotIn("Page 42", cleaned)

    def test_plain_notes_are_unchanged_in_substance(self):
        text = "First paragraph here.\n\nSecond paragraph here."
        self.assertEqual(qc.clean_notes(text), text)


if __name__ == "__main__":
    unittest.main()
