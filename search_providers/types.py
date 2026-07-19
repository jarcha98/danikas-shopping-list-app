from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ProviderTier = Literal["free", "paid"]


@dataclass(frozen=True)
class SearchHit:
    """One web result from any search backend."""

    url: str
    title: str
    snippet: str = ""


@dataclass
class ProviderAttempt:
    """Outcome of a single provider call."""

    provider: str
    hits: list[SearchHit] = field(default_factory=list)
    blocked: bool = False
    error: str = ""


@dataclass
class CascadeOutcome:
    """Full cascade result for one user query."""

    hits: list[SearchHit]
    status: str = "ok"  # ok | empty | rate_limited
    provider: str = ""
    retry_after_seconds: int = 0
