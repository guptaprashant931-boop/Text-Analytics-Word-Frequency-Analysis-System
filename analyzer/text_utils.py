"""
text_utils.py
-------------
Pure-Python helper functions for STEP 1 and STEP 2 of the pipeline:

    Step 1: Text cleaning & transformation
    Step 2: Word frequency extraction

Keeping this logic in its own file (separate from views.py) is good
practice -- it means the cleaning/counting logic can be unit-tested or
reused (e.g. from a management command / Celery task) without needing a
live HTTP request.
"""

import re
from collections import Counter

# A small built-in stopword list (very common words that carry little
# analytical meaning, e.g. "the", "is", "and"). In a bigger project you
# might pull this from the `nltk` library, but a hard-coded set keeps
# this project dependency-free and easy to explain in an interview.
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "is", "are", "was",
    "were", "be", "been", "being", "to", "of", "in", "on", "at", "for",
    "with", "by", "from", "as", "this", "that", "these", "those", "it",
    "its", "into", "over", "under", "again", "further", "once", "here",
    "there", "when", "where", "why", "how", "all", "any", "both", "each",
    "few", "more", "most", "other", "some", "such", "no", "nor", "not",
    "only", "own", "same", "so", "than", "too", "very", "can", "will",
    "just", "should", "now", "i", "you", "he", "she", "we", "they", "them",
    "his", "her", "their", "our", "your", "my", "me", "him", "us",
}

# Matches a "word": one or more letters/digits, allowing internal
# apostrophes (so "don't" stays one token instead of splitting into
# "don" and "t").
WORD_PATTERN = re.compile(r"[a-zA-Z][a-zA-Z']*")


def clean_text(raw_text: str) -> str:
    """
    STEP 1: Text cleaning & transformation.

    Takes raw, messy text and returns a normalized version:
      1. Lowercase everything (so "Python" and "python" count as the
         same word).
      2. Strip out anything that isn't a letter (numbers, punctuation,
         symbols, extra whitespace).
      3. Collapse multiple spaces into one.

    Returns a single cleaned string (still human-readable), suitable for
    storing in Document.cleaned_text.
    """
    lowered = raw_text.lower()
    tokens = WORD_PATTERN.findall(lowered)
    return " ".join(tokens)


def tokenize(cleaned_text: str, remove_stopwords: bool = True) -> list[str]:
    """
    Splits cleaned text into a list of word tokens, optionally filtering
    out stopwords. This is the input to frequency counting.
    """
    words = cleaned_text.split()
    if remove_stopwords:
        words = [w for w in words if w not in STOPWORDS and len(w) > 1]
    return words


def compute_word_frequencies(raw_text: str, remove_stopwords: bool = True):
    """
    STEP 2: Word frequency extraction.

    Full pipeline for ONE document:
        raw text -> clean_text() -> tokenize() -> Counter() -> ranked list

    Returns a tuple:
        (cleaned_text, ranked_frequencies, total_word_count, unique_word_count)

    `ranked_frequencies` is a list of dicts like:
        [{"word": "python", "count": 12, "rank": 1}, ...]
    sorted by count (descending), then alphabetically for ties so the
    ranking is deterministic.
    """
    cleaned = clean_text(raw_text)
    words = tokenize(cleaned, remove_stopwords=remove_stopwords)

    counts = Counter(words)

    # sorted() with a tuple key: primary sort by -count (so highest count
    # comes first), secondary sort alphabetically to break ties.
    sorted_items = sorted(counts.items(), key=lambda item: (-item[1], item[0]))

    ranked = [
        {"word": word, "count": count, "rank": index + 1}
        for index, (word, count) in enumerate(sorted_items)
    ]

    return cleaned, ranked, len(words), len(counts)
