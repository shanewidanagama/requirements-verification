from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Requirement:
    id: str
    title: str
    description: str
    acceptance_criteria: list[str] = field(default_factory=list)
    priority: str = "medium"
    source: str = "unknown"
    metadata: dict[str, Any] = field(default_factory=dict)
    links: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        criteria = " ".join(self.acceptance_criteria)
        return f"{self.id} {self.title} {self.description} {criteria}".strip()


@dataclass(slots=True)
class SourceDocument:
    path: str
    content: str
    sha256: str


@dataclass(slots=True)
class Finding:
    code: str
    message: str
    severity: str = "medium"
    requirement_id: str | None = None
    control_id: str | None = None
    evidence: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Evidence:
    path: str
    score: float
    reasons: list[str] = field(default_factory=list)
    matched_terms: list[str] = field(default_factory=list)


