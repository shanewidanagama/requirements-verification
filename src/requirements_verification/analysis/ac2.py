from __future__ import annotations

import re

from requirements_verification.models import Evidence, Finding, Requirement, SourceDocument

STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "be",
    "before",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "must",
    "of",
    "on",
    "or",
    "shall",
    "should",
    "the",
    "to",
    "when",
    "with",
}


def analyze_coverage(requirements: list[Requirement], sources: list[SourceDocument]) -> dict[str, dict[str, object]]:
    return {requirement.id: analyze_requirement_coverage(requirement, sources) for requirement in requirements}


def analyze_requirement_coverage(requirement: Requirement, sources: list[SourceDocument]) -> dict[str, object]:
    evidences = sorted(
        (_score_source(requirement, source) for source in sources),
        key=lambda item: item.score,
        reverse=True,
    )
    useful_evidence = [evidence for evidence in evidences if evidence.score >= 0.18][:5]
    covered = any(evidence.score >= 0.35 for evidence in useful_evidence)
    criteria_results = [_criterion_coverage(item, sources) for item in requirement.acceptance_criteria]

    findings: list[Finding] = []
    if not sources:
        findings.append(Finding("NO_SOURCE_INPUT", "No source files were supplied for coverage analysis.", "high", requirement.id))
    elif not covered:
        findings.append(Finding("REQ_NOT_COVERED", "No convincing implementation evidence was found.", "high", requirement.id))

    uncovered_criteria = [item["criterion"] for item in criteria_results if not item["covered"]]
    if uncovered_criteria:
        findings.append(
            Finding(
                "AC_NOT_COVERED",
                f"{len(uncovered_criteria)} acceptance criterion item(s) lack implementation evidence.",
                "medium",
                requirement.id,
                evidence=uncovered_criteria[:5],
            )
        )

    score = 0
    if useful_evidence:
        score = int(min(100, useful_evidence[0].score * 100))
    if criteria_results:
        score = int((score + (100 * _covered_count(criteria_results) / len(criteria_results))) / 2)

    return {
        "covered": covered,
        "score": score,
        "evidence": [_evidence_to_dict(evidence) for evidence in useful_evidence],
        "acceptance_criteria": criteria_results,
        "findings": [_finding_to_dict(finding) for finding in findings],
    }


def _score_source(requirement: Requirement, source: SourceDocument) -> Evidence:
    source_text = source.content.lower()
    requirement_id = requirement.id.lower()
    terms = _tokens(requirement.text)
    matched = sorted(term for term in terms if term in source_text)
    score = 0.0
    reasons: list[str] = []

    if requirement_id and re.search(rf"\b{re.escape(requirement_id)}\b", source_text):
        score += 0.55
        reasons.append("requirement ID reference")

    for link in requirement.links:
        if link and link.lower() in source_text:
            score += 0.2
            reasons.append(f"trace link {link}")

    if terms:
        lexical_score = len(matched) / len(terms)
        score += min(0.45, lexical_score * 0.65)
        if matched:
            reasons.append("matched requirement terms")

    return Evidence(path=source.path, score=round(min(score, 1.0), 3), reasons=reasons, matched_terms=matched[:20])


def _criterion_coverage(criterion: str, sources: list[SourceDocument]) -> dict[str, object]:
    terms = _tokens(criterion)
    if not terms:
        return {"criterion": criterion, "covered": False, "best_source": None, "matched_terms": []}
    best_source = None
    best_terms: list[str] = []
    best_score = 0.0
    for source in sources:
        source_text = source.content.lower()
        matched = sorted(term for term in terms if term in source_text)
        score = len(matched) / len(terms)
        if score > best_score:
            best_source = source.path
            best_terms = matched
            best_score = score
    return {
        "criterion": criterion,
        "covered": best_score >= 0.35,
        "best_source": best_source,
        "matched_terms": best_terms[:20],
    }


def _tokens(text: str) -> set[str]:
    raw = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", text.lower())
    return {token for token in raw if token not in STOP_WORDS}


def _covered_count(criteria: list[dict[str, object]]) -> int:
    return sum(1 for item in criteria if item["covered"])


def _evidence_to_dict(evidence: Evidence) -> dict[str, object]:
    return {
        "path": evidence.path,
        "score": evidence.score,
        "reasons": evidence.reasons,
        "matched_terms": evidence.matched_terms,
    }


def _finding_to_dict(finding: Finding) -> dict[str, object]:
    return {
        "code": finding.code,
        "message": finding.message,
        "severity": finding.severity,
        "requirement_id": finding.requirement_id,
        "control_id": finding.control_id,
        "evidence": finding.evidence,
    }

