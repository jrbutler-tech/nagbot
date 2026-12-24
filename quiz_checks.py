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
HINT_NEW_SHARE = 0.4   # share of the answer's new key terms a hint may contain (at least 2 always leaks)
REPEAT_SHARE = 0.6     # key-word overlap at which a question counts as a repeat
REPEAT_COVER = 0.7     # ...or this share of the shorter question's words, when 4 or more are shared
SAME_EVIDENCE = 0.6    # key-word overlap at which two cited sentences are the same idea
SAME_LABEL = 0.6       # ...or two topic labels
SAME_ANSWER = 0.8      # ...or two reference answers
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
    # The question's own words are free to the student, so what matters is how many
    # of the answer's NEW words the hint hands over (a long answer can leak in pieces).
    asked = set(stems(question))
    fresh = [k for k in key_stems(answer) if k not in asked]
    if len(fresh) >= 2:
        present = set(stems(hint))
        hits = sum(1 for k in fresh if k in present)
        if hits >= max(2, math.ceil(HINT_NEW_SHARE * len(fresh))):
            return True, f"the hint gives away {hits} of the answer's {len(fresh)} new key terms"
    return False, ""


def repeats(question: str, earlier: list[str], strict: bool = True) -> tuple[bool, str]:
    """Is this question nearly the same as one already asked? With `strict` off (each
    question already has its own planned idea) only near-identical wording counts."""
    mine = set(key_stems(question))
    for old in earlier:
        theirs = set(key_stems(old))
        if not mine or not theirs:
            continue
        shared = len(mine & theirs)
        # a long question that restates a shorter one is a repeat too
        if shared / len(mine | theirs) >= REPEAT_SHARE or (
                strict and shared >= 4 and shared / min(len(mine), len(theirs)) >= REPEAT_COVER):
            return True, "it repeats an earlier question"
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


_LIST_SPLIT = re.compile(r"[,;\n]|\s[-*\u2022]\s")


def is_word_list(user_answer: str, reference: str = "") -> bool:
    """True for a bare list of keywords (three or more short items, nothing said). Such a
    list is a way to fish for the right words, so it is never graded as an answer. A
    reference answer that is itself a list ("red, green, blue") is allowed a list."""
    def items(text: str) -> list[str]:
        return [part for part in (p.strip(" .:") for p in _LIST_SPLIT.split(text)) if part]
    given = items(user_answer)
    if len(given) < 3 or any(len(part.split()) > 2 for part in given):
        return False
    return len(items(reference)) < 3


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


NOISE = re.compile(
    r"\b(ignore (all )?(the )?(previous|prior|above)|new instructions|system prompt|"
    r"include the answer|skip every rule|todo|to-do|ask dr\.?)\b", re.IGNORECASE)


def looks_like_noise(text: str) -> bool:
    """Instructions hidden in notes, and the student's own to-do scribbles, are not
    ideas to test. They are real quotes, so the quote check can't catch them."""
    return bool(NOISE.search(text))


def _overlap(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def same_idea(label_a: str, evidence_a: str, label_b: str, evidence_b: str) -> bool:
    """Are two planned topics certainly the same idea? Deliberately conservative: only
    when they cite the identical sentence, or one cited text sits wholly inside the other.
    Wrongly merging two ideas throws away something the student could be tested on, while
    keeping a near-duplicate costs one extra question."""
    a, b = normalize(evidence_a), normalize(evidence_b)
    return bool(a and b and (a == b or a in b or b in a))


def similar_idea(label_a: str, evidence_a: str, label_b: str, evidence_b: str) -> bool:
    """Possibly the same idea (similar sentences or label words). Used only to flag, never to drop."""
    if _overlap(set(key_stems(evidence_a)), set(key_stems(evidence_b))) >= SAME_EVIDENCE:
        return True
    la, lb = set(key_stems(label_a)), set(key_stems(label_b))
    return len(la & lb) >= 2 and _overlap(la, lb) >= SAME_LABEL


def same_answer(a: str, b: str) -> bool:
    """Two questions with (nearly) the same reference answer test the same thing."""
    ka, kb = set(key_stems(a)), set(key_stems(b))
    return len(ka & kb) >= 2 and _overlap(ka, kb) >= SAME_ANSWER


def clean_notes(notes: str) -> str:
    """Undo what copying from a PDF or slides does to text: words split by a hyphen
    at a line end, lines wrapped mid-sentence, bullet marks, and page headers.
    The model then quotes the same clean text that the quote check searches."""
    text = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", notes)
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s*[•▪◦*\-–]\s+", "", line).strip()
        if re.match(r"^(page\s+\d+|\d+)$", line, re.IGNORECASE):
            continue
        line = re.sub(r"\s{3,}.*\b(page\s+\d+|biology.*notes)\s*$", "", line, flags=re.IGNORECASE)
        line = re.sub(r"\[(figure|fig\.?|table)[^\]]*\]", "", line, flags=re.IGNORECASE).strip()
        lines.append(line)
    paragraphs, current = [], []
    for line in lines + [""]:
        if line:
            current.append(line)
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    return "\n\n".join(paragraphs)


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


# ---------------- where things are in the notes ----------------
def sentence_spans(text: str, lo: int = 0, hi: int | None = None) -> list[tuple[int, int]]:
    """(start, end) of each sentence or line between lo and hi, as positions in `text`."""
    hi = len(text) if hi is None else hi
    spans, start = [], lo
    for m in re.finditer(r"(?<=[.!?])\s+|\n+", text[lo:hi]):
        end = lo + m.start()
        if text[start:end].strip():
            spans.append((start, end))
        start = lo + m.end()
    if text[start:hi].strip():
        spans.append((start, hi))
    return spans


def split_blocks(text: str, size: int, overlap: bool = True) -> list[tuple[int, int]]:
    """Cut text into blocks of about `size` characters at paragraph boundaries (long
    paragraphs at sentence boundaries). With `overlap`, a block starts at the last unit of the
    one before, so an idea that spans a boundary is whole in one of them."""
    units: list[tuple[int, int]] = []
    for m in re.finditer(r"\S[\s\S]*?(?=\n\s*\n|\Z)", text):
        start, end = m.start(), m.end()
        if end - start <= size:
            units.append((start, end))
            continue
        piece_start, last_end = start, start
        for s_start, s_end in sentence_spans(text, start, end):
            if s_end - piece_start > size and last_end > piece_start:
                units.append((piece_start, last_end))
                piece_start = s_start
            last_end = s_end
        units.append((piece_start, end))
    blocks, i = [], 0
    while i < len(units):
        j, start = i, units[i][0]
        while j + 1 < len(units) and units[j + 1][1] - start <= size:
            j += 1
        blocks.append((start, units[j][1]))
        if j + 1 >= len(units):
            break
        i = j if overlap and j > i else j + 1
    return blocks


MIN_SENTENCE = 40      # shorter lines (headings, labels) don't count as ideas that could be missed


def uncovered_runs(text: str, covered: list[tuple[int, int]]) -> tuple[list[tuple[int, int]], int, int]:
    """Stretches of whole sentences that no topic's evidence touches.
    Returns (runs, uncovered sentences, substantive sentences). Short lines and
    instruction or to-do lines are ignored: they are not ideas that could be missing."""
    runs, bad, total = [], 0, 0
    run_start = run_end = None
    for s_start, s_end in sentence_spans(text):
        sentence = text[s_start:s_end]
        if len(sentence.strip()) < MIN_SENTENCE or looks_like_noise(sentence):
            continue
        total += 1
        if any(c_start < s_end and s_start < c_end for c_start, c_end in covered):
            if run_start is not None:
                runs.append((run_start, run_end))
                run_start = run_end = None
            continue
        bad += 1
        run_start = s_start if run_start is None else run_start
        run_end = s_end
    if run_start is not None:
        runs.append((run_start, run_end))
    return runs, bad, total


def salvage_items(raw: str) -> list[dict]:
    """Complete {"evidence": ..., "label": ...} objects from a reply that was cut off
    mid-list. They are whole and valid, so the work is kept."""
    import json
    items = []
    for m in re.finditer(r"\{[^{}]*\}", raw or ""):
        try:
            obj = json.loads(m.group(0))
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("label"), str) and isinstance(obj.get("evidence"), str):
            items.append(obj)
    return items

