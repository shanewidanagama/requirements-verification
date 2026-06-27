from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .models import Requirement, SourceDocument

SUPPORTED_SOURCE_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".cs",
    ".go",
    ".rs",
    ".rb",
    ".php",
    ".sql",
    ".yml",
    ".yaml",
    ".json",
    ".tf",
    ".bicep",
    ".md",
    ".txt",
}


def load_requirements(paths: list[str]) -> list[Requirement]:
    requirements: list[Requirement] = []
    for raw_path in paths:
        path = Path(raw_path)
        if path.suffix.lower() == ".json":
            requirements.extend(_load_json_requirements(path))
        elif path.suffix.lower() == ".csv":
            requirements.extend(_load_csv_requirements(path))
        elif path.suffix.lower() in {".md", ".markdown"}:
            requirements.extend(_load_markdown_requirements(path))
        else:
            raise ValueError(f"Unsupported requirements format: {path}")
    return requirements


def requirements_from_payload(payload: Any, source: str = "request") -> list[Requirement]:
    if isinstance(payload, dict):
        if "issues" in payload:
            return [_coerce_jira_issue(item, source) for item in payload.get("issues", [])]
        items = payload.get("requirements", payload.get("items", []))
    elif isinstance(payload, list):
        items = payload
    else:
        raise ValueError("Requirements payload must be a list or object with a requirements field")
    return [_coerce_requirement(item, source) for item in items]


def load_sources(paths: list[str]) -> list[SourceDocument]:
    documents: list[SourceDocument] = []
    for raw_path in paths:
        path = Path(raw_path)
        if path.is_dir():
            for child in path.rglob("*"):
                if _should_read_source(child):
                    documents.append(_read_source(child))
        elif path.is_file():
            documents.append(_read_source(path))
        else:
            raise FileNotFoundError(f"Source path does not exist: {path}")
    return documents


def sources_from_payload(payload: Any) -> list[SourceDocument]:
    if not payload:
        return []
    documents: list[SourceDocument] = []
    for item in payload:
        path = str(item.get("path", "inline"))
        content = str(item.get("content", ""))
        documents.append(SourceDocument(path=path, content=content, sha256=_sha256_text(content)))
    return documents


def _load_json_requirements(path: Path) -> list[Requirement]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return requirements_from_payload(data, source=str(path))


def _load_csv_requirements(path: Path) -> list[Requirement]:
    rows: list[Requirement] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows.append(_coerce_requirement(row, source=str(path)))
    return rows


def _load_markdown_requirements(path: Path) -> list[Requirement]:
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^#{2,3}\s+", text)
    requirements: list[Requirement] = []
    for section in sections:
        section = section.strip()
        if not section:
            continue
        first, _, body = section.partition("\n")
        match = re.match(r"(?P<id>[A-Za-z]+-\d+)[:\s-]*(?P<title>.*)", first.strip())
        if not match:
            continue
        criteria = [
            line.strip(" -*")
            for line in body.splitlines()
            if line.strip().lower().startswith(("- [ ]", "- [x]", "- must", "- shall", "- when"))
        ]
        requirements.append(
            Requirement(
                id=match.group("id").upper(),
                title=match.group("title").strip() or match.group("id").upper(),
                description=body.strip(),
                acceptance_criteria=criteria,
                source=str(path),
            )
        )
    return requirements


def _coerce_requirement(item: dict[str, Any], source: str) -> Requirement:
    if "fields" in item and ("key" in item or "id" in item):
        return _coerce_jira_issue(item, source)
    criteria = (
        item.get("acceptance_criteria")
        or item.get("acceptanceCriteria")
        or item.get("criteria")
        or item.get("ac")
        or []
    )
    if isinstance(criteria, str):
        criteria = [line.strip() for line in re.split(r"\n|;", criteria) if line.strip()]
    links = item.get("links") or item.get("trace_links") or []
    if isinstance(links, str):
        links = [links]
    return Requirement(
        id=str(item.get("id") or item.get("key") or item.get("requirement_id") or "").strip().upper(),
        title=str(item.get("title") or item.get("summary") or "").strip(),
        description=str(item.get("description") or item.get("body") or "").strip(),
        acceptance_criteria=[str(value).strip() for value in criteria if str(value).strip()],
        priority=str(item.get("priority") or "medium").lower(),
        source=source,
        metadata=dict(item.get("metadata") or {}),
        links=[str(value) for value in links],
    )


def _coerce_jira_issue(item: dict[str, Any], source: str) -> Requirement:
    fields = dict(item.get("fields") or {})
    criteria = (
        fields.get("acceptance_criteria")
        or fields.get("acceptanceCriteria")
        or fields.get("customfield_acceptance_criteria")
        or fields.get("criteria")
        or item.get("acceptance_criteria")
        or []
    )
    if isinstance(criteria, str):
        criteria = [line.strip() for line in re.split(r"\n|;", criteria) if line.strip()]
    labels = fields.get("labels") or []
    components = [component.get("name", "") for component in fields.get("components", []) if isinstance(component, dict)]
    metadata = {
        "jira_status": (fields.get("status") or {}).get("name") if isinstance(fields.get("status"), dict) else fields.get("status"),
        "jira_issue_type": (fields.get("issuetype") or {}).get("name") if isinstance(fields.get("issuetype"), dict) else fields.get("issuetype"),
        "labels": labels,
        "components": components,
    }
    return Requirement(
        id=str(item.get("key") or item.get("id") or "").strip().upper(),
        title=str(fields.get("summary") or item.get("summary") or "").strip(),
        description=str(fields.get("description") or item.get("description") or "").strip(),
        acceptance_criteria=[str(value).strip() for value in criteria if str(value).strip()],
        priority=str((fields.get("priority") or {}).get("name", "medium") if isinstance(fields.get("priority"), dict) else fields.get("priority") or "medium").lower(),
        source=source,
        metadata=metadata,
        links=[str(item.get("self"))] if item.get("self") else [],
    )


def _should_read_source(path: Path) -> bool:
    ignored_parts = {".git", ".venv", "node_modules", "__pycache__", "dist", "build"}
    if any(part in ignored_parts for part in path.parts):
        return False
    return path.is_file() and path.suffix.lower() in SUPPORTED_SOURCE_EXTENSIONS


def _read_source(path: Path) -> SourceDocument:
    content = path.read_text(encoding="utf-8", errors="ignore")
    return SourceDocument(path=str(path), content=content, sha256=_sha256_text(content))


def _sha256_text(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
