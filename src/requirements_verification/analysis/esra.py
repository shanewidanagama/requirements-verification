from __future__ import annotations

import re

from requirements_verification.models import Finding, Requirement
from requirements_verification.privacy import detect_sensitive_data

AMBIGUOUS_TERMS = {
    "appropriate",
    "as needed",
    "as soon as possible",
    "easy",
    "etc",
    "fast",
    "flexible",
    "immediately",
    "normal",
    "optimize",
    "proper",
    "reasonable",
    "robust",
    "seamless",
    "should",
    "simple",
    "timely",
    "user-friendly",
}

MEASURABLE_HINTS = re.compile(
    r"\b(within|before|after|at least|at most|no more than|less than|greater than|"
    r"\d+\s*(ms|seconds?|minutes?|hours?|days?|percent|%)|log|logged|record|stored?|"
    r"timestamp|reject|encrypt|mask|notify|authenticate|authorize|retain|retained|delete|"
    r"acknowledge|escalate|resolve)\b",
    re.IGNORECASE,
)

BANKING_TERMS = re.compile(
    r"\b(bank|payment|deposit|loan|mortgage|interac|etransfer|e-transfer|credit card|"
    r"debit|account|customer|complaint|aml|kyc|fraud|privacy|personal information)\b",
    re.IGNORECASE,
)

SECURITY_PRIVACY_TERMS = re.compile(
    r"\b(auth|mfa|encrypt|privacy|consent|audit|log|mask|token|retention|access control|"
    r"incident|vulnerability|threat|fraud)\b",
    re.IGNORECASE,
)


def analyze_requirements(requirements: list[Requirement]) -> dict[str, dict[str, object]]:
    return {requirement.id: analyze_requirement(requirement) for requirement in requirements}


def analyze_requirement(requirement: Requirement) -> dict[str, object]:
    findings: list[Finding] = []
    text = requirement.text

    if not requirement.id:
        findings.append(Finding("REQ_ID_MISSING", "Requirement is missing a stable ID.", "high"))
    if len(requirement.title) < 8:
        findings.append(Finding("TITLE_WEAK", "Requirement title is missing or too short.", "medium", requirement.id))
    if len(requirement.description.split()) < 8:
        findings.append(Finding("DESCRIPTION_THIN", "Requirement description is too thin for implementation review.", "medium", requirement.id))
    if not requirement.acceptance_criteria:
        findings.append(Finding("AC_MISSING", "Requirement has no acceptance criteria.", "high", requirement.id))

    ambiguous = _find_ambiguous_terms(text)
    if ambiguous:
        findings.append(
            Finding(
                "AMBIGUOUS_LANGUAGE",
                f"Requirement contains ambiguous terms: {', '.join(ambiguous)}.",
                "medium",
                requirement.id,
                evidence=ambiguous,
            )
        )

    if " and/or " in text.lower():
        findings.append(Finding("AND_OR", "Requirement uses 'and/or', which weakens testability.", "medium", requirement.id))

    if requirement.acceptance_criteria and not any(MEASURABLE_HINTS.search(item) for item in requirement.acceptance_criteria):
        findings.append(Finding("AC_NOT_MEASURABLE", "Acceptance criteria lack measurable or observable outcomes.", "medium", requirement.id))

    sensitive = detect_sensitive_data(text)
    if sensitive:
        findings.append(
            Finding(
                "SENSITIVE_DATA_IN_REQUIREMENT",
                f"Requirement text appears to contain sensitive data: {', '.join(sensitive)}.",
                "high",
                requirement.id,
                evidence=sensitive,
            )
        )

    if BANKING_TERMS.search(text) and not SECURITY_PRIVACY_TERMS.search(text):
        findings.append(
            Finding(
                "BANKING_CONTROL_CONTEXT_MISSING",
                "Banking requirement does not mention expected security, privacy, audit, or fraud-control behavior.",
                "medium",
                requirement.id,
            )
        )

    score = max(0, 100 - sum(_penalty(finding.severity) for finding in findings))
    return {
        "score": score,
        "findings": [_finding_to_dict(finding) for finding in findings],
    }


def _find_ambiguous_terms(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for term in sorted(AMBIGUOUS_TERMS):
        if re.search(rf"\b{re.escape(term)}\b", lowered):
            found.append(term)
    return found


def _penalty(severity: str) -> int:
    return {"low": 5, "medium": 12, "high": 25, "critical": 40}.get(severity, 10)


def _finding_to_dict(finding: Finding) -> dict[str, object]:
    return {
        "code": finding.code,
        "message": finding.message,
        "severity": finding.severity,
        "requirement_id": finding.requirement_id,
        "control_id": finding.control_id,
        "evidence": finding.evidence,
    }
