"""Tiny lexical helpers shared by the dependency-free placeholder providers."""

import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Very common words carry no topical signal and would make every text look alike.
# fmt: off
STOPWORDS = frozenset({
    "a", "about", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
    "did", "do", "does", "for", "from", "has", "have", "he", "her", "his", "how", "i",
    "if", "in", "into", "is", "it", "its", "me", "my", "no", "not", "of", "on", "or",
    "our", "she", "should", "so", "than", "that", "the", "their", "them", "then",
    "there", "these", "they", "this", "to", "was", "we", "were", "what", "when",
    "where", "which", "who", "why", "will", "with", "would", "you", "your",
})
# fmt: on


# Longest first. A crude suffix-stripper (not a real stemmer) so that
# "refund"/"refunds" or "accept"/"accepted" match; good enough for placeholders.
_SUFFIXES = ("ing", "ed", "ly", "es", "s")
_MIN_STEM = 3


def stem(token: str) -> str:
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= _MIN_STEM:
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    """Lower-cased, crudely stemmed alphanumeric tokens with stopwords removed."""
    return [stem(t) for t in _TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]
