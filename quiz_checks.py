"""Rule-based checks for quiz questions. No model and no network: just code.

These are the checks that never get tired or fooled. The model writes a draft
question, and this file decides whether the draft is allowed to reach a person.

  answer_leaks / hint_leaks   does the text give the answer away?
  evidence_in_notes           is the quoted evidence really in the notes?
  answer_supported            does the evidence actually contain the answer?
  answer_matches              quick check that a typed answer says the same thing
  clean_concepts              keep only concept names that don't leak the answer
"""

import math
import random
import re
import unicodedata

STOPWORDS = frozenset("""
a about after all also an and any are as at be because been being between both
but by can could did do does for from had has have he her his how i if in into
is it its may might more most must no not of on or our over same she should so
some such than that the their them then there these they this those to too up
very was we were what when where which while who whom why will with would you
your
""".split())

LEAK_ALL_UP_TO = 3     # an answer with up to this many key terms leaks only if ALL appear
LEAK_SHARE = 0.75      # a longer answer leaks when this share of its key terms appear
SUPPORT_SHARE = 0.6    # share of the answer's key terms that evidence must contain
SNAP_SHARE = 0.7       # share of a reworded quote's words a notes sentence must have
MAX_CONCEPTS = 4
MIN_EVIDENCE_CHARS = 25


# ---------------- text helpers ----------------
def normalize(text: str) -> str:
    """Lowercase, drop punctuation (keeping decimal points), collapse spaces."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[^\w\s.]", " ", text).replace("_", " ")
    tokens = [token.strip(".") for token in text.split()]
    return " ".join(token for token in tokens if token)


def _stem(word: str) -> str:
    """A crude stem, so 'enzymes' and 'enzyme' count as the same word."""
    if any(ch.isdigit() for ch in word):
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "shes", "ches", "xes", "zes")) and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _is_content(word: str) -> bool:
    return word not in STOPWORDS and (len(word) >= 2 or word.isdigit())


def stems(text: str) -> list[str]:
    """Every content word in the text, stemmed, in order."""
    return [_stem(w) for w in normalize(text).split() if _is_content(w)]


def key_stems(text: str) -> list[str]:
    """The distinct content words of a text, in order."""
    seen = []
    for stem in stems(text):
        if stem not in seen:
            seen.append(stem)
    return seen


def _needed(count: int) -> int:
    """How many key terms must appear for it to count as a match."""
    return count if count <= LEAK_ALL_UP_TO else math.ceil(LEAK_SHARE * count)


# ---------------- leak checks ----------------
def answer_leaks(text: str, answer: str) -> tuple[bool, str]:
    """Does `text` give the answer away? Returns (leaks, reason)."""
    phrase = normalize(answer)
    if not phrase:
        return False, ""
    if f" {phrase} " in f" {normalize(text)} ":
        return True, "contains the answer"
    keys = key_stems(answer)
    if not keys:
        return False, ""
    present = set(stems(text))
    hits = sum(1 for key in keys if key in present)
    if hits >= _needed(len(keys)):
        return True, f"contains {hits} of the answer's {len(keys)} key terms"
    return False, ""


def hint_leaks(question: str, hint: str, answer: str) -> tuple[bool, str]:
    """Does the hint, alone or together with the question, give the answer away?"""
    leaks, why = answer_leaks(hint, answer)
    if leaks:
        return True, f"hint {why}"
    if not answer_leaks(question, answer)[0]:
        together, _ = answer_leaks(f"{question} {hint}", answer)
        if together:
            return True, "the question and hint together give away the answer"
    return False, ""


# ---------------- evidence and answers ----------------
def evidence_in_notes(notes: str, evidence: str) -> tuple[bool, str]:
    """The evidence must be a real quote from the notes (ignoring punctuation)."""
    quote = normalize(evidence)
    if len(quote) < MIN_EVIDENCE_CHARS:
        return False, "the evidence is too short to prove anything"
    if quote not in normalize(notes):
        return False, "the evidence is not a quote from the notes"
    return True, ""


def snap_evidence(notes: str, evidence: str) -> str | None:
    """Repair a paraphrased quote: return the notes sentence that best matches it,
    or None if nothing matches well. Small models often reword what they copy, and
    the real sentence is a better proof than a rejected draft."""
    wanted = set(stems(evidence))
    if len(wanted) < 3:
        return None
    best, best_share = None, 0.0
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", notes):
        sentence = sentence.strip()
        if len(normalize(sentence)) < MIN_EVIDENCE_CHARS:
            continue
        have = set(stems(sentence))
        share = len(wanted & have) / len(wanted)
        if share > best_share:
            best, best_share = sentence, share
    return best if best_share >= SNAP_SHARE else None


def answer_supported(answer: str, evidence: str) -> tuple[bool, str]:
    """The reference answer's key terms should appear in the evidence."""
    keys = key_stems(answer)
    if not keys:
        return True, ""
    present = set(stems(evidence))
    hits = sum(1 for key in keys if key in present)
    if hits >= math.ceil(SUPPORT_SHARE * len(keys)):
        return True, ""
    return False, "the evidence does not contain the answer"


def answer_matches(user_answer: str, reference: str) -> bool:
    """Quick check that a typed answer contains the reference answer's key terms.

    Used only to confirm obviously right answers. A very long answer never
    matches here, so dumping every word you know can't pass.
    """
    user_words = normalize(user_answer).split()
    ref_words = normalize(reference).split()
    if not user_words or len(user_words) > 4 * len(ref_words) + 8:
        return False
    keys = key_stems(reference)
    if not keys:
        return user_words == ref_words
    have = set(stems(user_answer))
    hits = sum(1 for key in keys if key in have)
    return hits >= _needed(len(keys))


# ---------------- draft shape ----------------
def clean_concepts(concepts, answer: str) -> list[str]:
    """Keep short concept names that don't leak the answer. At most MAX_CONCEPTS."""
    cleaned = []
    for item in concepts if isinstance(concepts, list) else []:
        if not isinstance(item, str):
            continue
        name = " ".join(item.split())
        if not name or len(name) > 60:
            continue
        if answer_leaks(name, answer)[0]:
            continue
        if name.lower() not in (c.lower() for c in cleaned):
            cleaned.append(name)
    return cleaned[:MAX_CONCEPTS]


def valid_draft(draft) -> tuple[bool, str]:
    """Is a model draft well formed? Returns (ok, reason)."""
    if not isinstance(draft, dict):
        return False, "the draft is not an object"
    limits = {"question": (10, 300), "hint": (5, 200),
              "answer": (1, 120), "evidence": (MIN_EVIDENCE_CHARS, 500)}
    for field, (low, high) in limits.items():
        value = draft.get(field)
        if not isinstance(value, str) or not low <= len(value.strip()) <= high:
            return False, f"{field} is missing or the wrong length"
    if not isinstance(draft.get("concepts"), list):
        return False, "concepts is not a list"
    return True, ""


def pick_excerpt(notes: str, max_chars: int, rng: random.Random | None = None) -> str:
    """A piece of the notes that fits the model, cut at paragraph boundaries."""
    notes = notes.strip()
    if len(notes) <= max_chars:
        return notes
    rng = rng or random.Random()
    paragraphs = [p for p in re.split(r"\n\s*\n", notes) if p.strip()]
    start = rng.randrange(len(paragraphs))
    chosen, size = [], 0
    for paragraph in paragraphs[start:] + paragraphs[:start]:
        if size + len(paragraph) > max_chars and chosen:
            break
        chosen.append(paragraph[:max_chars])
        size += len(paragraph) + 2
    return "\n\n".join(chosen)
