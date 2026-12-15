import asyncio
import re
from collections.abc import AsyncIterator

from app.providers.llm.base import LLM, Prompt
from app.providers.text import tokenize

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
MAX_SENTENCES_PER_PASSAGE = 2
MAX_SENTENCE_CHARS = 240


def _truncate(sentence: str) -> str:
    if len(sentence) <= MAX_SENTENCE_CHARS:
        return sentence
    return sentence[:MAX_SENTENCE_CHARS].rstrip() + "…"


def relevant_sentences(text: str, question: str) -> list[str]:
    """Up to N passage sentences sharing words with the question, in original order.
    Falls back to the first sentence when nothing overlaps."""
    sentences = [s for s in _SENTENCE_RE.split(" ".join(text.split())) if s]
    if not sentences:
        return []
    q = set(tokenize(question))
    scores = [len(set(tokenize(s)) & q) for s in sentences]
    ranked = sorted(range(len(sentences)), key=lambda i: -scores[i])
    keep = sorted(i for i in ranked[:MAX_SENTENCES_PER_PASSAGE] if scores[i] > 0) or [0]
    return [_truncate(sentences[i]) for i in keep]


class FakeLLM(LLM):
    """Placeholder until a real provider is chosen. Builds a canned, cited answer
    from the retrieved passages and streams it word by word."""

    def __init__(self, delay_seconds: float = 0.0) -> None:
        self._delay = delay_seconds

    async def stream(self, prompt: Prompt) -> AsyncIterator[str]:
        lines = ["Based on the uploaded documents:"]
        lines += [
            f"- {' '.join(relevant_sentences(p.text, prompt.question))} [{p.number}]"
            for p in prompt.passages
        ]
        answer = "\n".join(lines)

        for token in re.findall(r"\S+\s*", answer):
            if self._delay:
                await asyncio.sleep(self._delay)
            yield token
