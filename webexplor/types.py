from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Page:
    """A concrete HTML page observed from the web application."""

    url: str
    html: str


@dataclass(frozen=True)
class Action:
    """A valid operation on an operable DOM element."""

    id: str
    kind: str
    target: str
    value: str | None = None
    text: str = ""
    attrs: tuple[tuple[str, str], ...] = field(default_factory=tuple, compare=False)

    def __str__(self) -> str:
        return self.id


@dataclass(frozen=True)
class State:
    """An abstract web state produced by URL and HTML tag-sequence matching."""

    id: str
    url: str
    tag_sequence: tuple[str, ...]
    html: str = field(compare=False, hash=False, repr=False)


@dataclass(frozen=True)
class Transition:
    source: str
    action: str
    target: str


@dataclass(frozen=True)
class StepResult:
    page: Page
    failed: bool = False
    failure_message: str | None = None


@dataclass(frozen=True)
class FailedTest:
    trace: tuple[str, ...]
    message: str
