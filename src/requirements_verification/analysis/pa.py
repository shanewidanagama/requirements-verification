from __future__ import annotations

from typing import Any


def assess_performance(report: dict[str, Any], previous_report: dict[str, Any] | None = None) -> dict[str, Any]:
    requirements = report.get("requirements", [])
    total = len(requirements)
    covered = sum(1 for item in requirements if item.get("coverage", {}).get("covered"))
    clean = sum(1 for item in requirements if not item.get("findings"))
    high_risk = [
        item["id"]
        for item in requirements
        if any(finding.get("severity") in {"critical", "high"} for finding in item.get("findings", []))
    ]
    current_fingerprints = _finding_fingerprints(report)

    assessment: dict[str, Any] = {
        "adoption": {
            "requirements_analyzed": total,
            "requirements_with_coverage": covered,
            "coverage_adoption_rate": _rate(covered, total),
            "requirements_without_findings": clean,
            "clean_requirement_rate": _rate(clean, total),
        },
        "defects": {
            "open_findings": len(current_fingerprints),
            "high_risk_requirements": high_risk,
            "findings_by_severity": report.get("summary", {}).get("findings_by_severity", {}),
        },
        "trend": None,
    }

    if previous_report:
        previous_fingerprints = _finding_fingerprints(previous_report)
        introduced = sorted(current_fingerprints - previous_fingerprints)
        resolved = sorted(previous_fingerprints - current_fingerprints)
        assessment["trend"] = {
            "introduced_findings": len(introduced),
            "resolved_findings": len(resolved),
            "introduced": introduced[:50],
            "resolved": resolved[:50],
            "previous_gate_score": previous_report.get("summary", {}).get("gate_score", 0),
            "current_gate_score": report.get("summary", {}).get("gate_score", 0),
        }

    return assessment


def _finding_fingerprints(report: dict[str, Any]) -> set[str]:
    fingerprints = set()
    for item in report.get("requirements", []):
        requirement_id = item.get("id", "unknown")
        for finding in item.get("findings", []):
            fingerprints.add(
                "|".join(
                    [
                        str(requirement_id),
                        str(finding.get("code", "")),
                        str(finding.get("severity", "")),
                        str(finding.get("control_id", "")),
                    ]
                )
            )
    for finding in report.get("policy_findings", []):
        fingerprints.add(
            "|".join(
                [
                    "policy",
                    str(finding.get("code", "")),
                    str(finding.get("severity", "")),
                    str(finding.get("control_id", "")),
                ]
            )
        )
    return fingerprints


def _rate(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 4)

