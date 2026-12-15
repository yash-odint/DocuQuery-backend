from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass


@dataclass(frozen=True)
class ContextPassage:
    number: int  # the [n] the model must cite
    source: str  # human-readable origin, e.g. "report.pdf, page 3"
    text: str


@dataclass(frozen=True)
class Prompt:
    """Provider-neutral prompt. Real clients send `system` + `render_user()`;
    the fake client reads the structured `passages` directly."""

    system: str
    question: str
    passages: tuple[ContextPassage, ...]

    def render_user(self) -> str:
        context = "\n\n".join(f"[{p.number}] ({p.source})\n{p.text}" for p in self.passages)
        return f"Context:\n{context}\n\nQuestion: {self.question}"


class LLM(ABC):
    """Port: streams an answer for a prompt as text fragments."""

    @abstractmethod
    def stream(self, prompt: Prompt) -> AsyncIterator[str]: ...
