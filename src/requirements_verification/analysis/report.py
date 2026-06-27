from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from requirements_verification import __version__
from requirements_verification.analysis.ac2 import analyze_coverage
from requirements_verification.analysis.esra import analyze_requirements
from requirements_verification.analysis.pa import assess_performance
from requirements_verification.analysis.policy import evaluate_policy
from requirements_verification.models import Requirement, SourceDocument


def build_report(
    requirements: list[Requirement],
    sources: list[SourceDocument],
    policy_pack: str = "canada_bank",
    fail_under: int = 0,
    previous_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    quality = analyze_requirements(requirements)
    coverage = analyze_coverage(requirements, sources)
    policy = evaluate_policy(requirements, policy_pack)
    items = []

    for requirement in requirements:
        requirement_policy_findings = policy["requirement_findings"].get(requirement.id, [])
        all_findings = (
            quality[requirement.id]["findings"]
            + coverage[requirement.id]["findings"]
            + requirement_policy_findings
        )
        items.append(
            {
                "id": requirement.id,
                "title": requirement.title,
                "priority": requirement.priority,
                "source": requirement.source,
                "quality": quality[requirement.id],
                "coverage": coverage[requirement.id],
                "policy_findings": requirement_policy_findings,
                "findings": all_findings,
            }
        )

    summary = _summary(items, policy["policy_findings"], fail_under)
    report = {
        "metadata": {
            "run_id": str(uuid.uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "analyzer_version": __version__,
            "policy_pack": policy_pack,
            "requirements_hash": _hash_requirements(requirements),
            "sources": [{"path": source.path, "sha256": source.sha256} for source in sources],
        },
        "summary": summary,
        "requirements": items,
        "policy_findings": policy["policy_findings"],
    }
    report["performance_assessment"] = assess_performance(report, previous_report)
    return report


def report_to_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, sort_keys=True)


def report_to_summary(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        f"Requirements: {summary['requirement_count']}",
        f"Quality score: {summary['quality_score']}",
        f"Coverage score: {summary['coverage_score']}",
        f"Findings: critical={summary['findings_by_severity']['critical']} high={summary['findings_by_severity']['high']} medium={summary['findings_by_severity']['medium']} low={summary['findings_by_severity']['low']}",
        f"Passed: {summary['passed']}",
    ]
    for requirement in report["requirements"]:
        finding_count = len(requirement["findings"])
        lines.append(
            f"- {requirement['id']} {requirement['title']}: quality={requirement['quality']['score']} coverage={requirement['coverage']['score']} findings={finding_count}"
        )
    if report["policy_findings"]:
        lines.append("Policy findings:")
        for finding in report["policy_findings"]:
            lines.append(f"- {finding['severity']} {finding['control_id']}: {finding['message']}")
    performance = report.get("performance_assessment", {})
    adoption = performance.get("adoption", {})
    defects = performance.get("defects", {})
    if adoption:
        lines.append(
            f"PA: coverage_adoption={adoption.get('coverage_adoption_rate', 0):.2%} clean_requirements={adoption.get('clean_requirement_rate', 0):.2%} open_findings={defects.get('open_findings', 0)}"
        )
    trend = performance.get("trend")
    if trend:
        lines.append(
            f"Trend: introduced={trend['introduced_findings']} resolved={trend['resolved_findings']} gate_score={trend['previous_gate_score']}->{trend['current_gate_score']}"
        )
    return "\n".join(lines)


def _summary(items: list[dict[str, Any]], policy_findings: list[dict[str, object]], fail_under: int) -> dict[str, Any]:
    requirement_count = len(items)
    quality_score = _average([item["quality"]["score"] for item in items])
    coverage_score = _average([item["coverage"]["score"] for item in items])
    findings = []
    for item in items:
        findings.extend(item["findings"])
    findings.extend(policy_findings)
    severity_counts = {severity: 0 for severity in ["critical", "high", "medium", "low"]}
    for finding in findings:
        severity = str(finding.get("severity", "medium"))
        severity_counts[severity] = severity_counts.get(severity, 0) + 1
    gate_score = min(quality_score, coverage_score)
    passed = (
        gate_score >= fail_under
        and severity_counts.get("critical", 0) == 0
        and severity_counts.get("high", 0) == 0
    )
    return {
        "requirement_count": requirement_count,
        "quality_score": quality_score,
        "coverage_score": coverage_score,
        "gate_score": gate_score,
        "fail_under": fail_under,
        "passed": passed,
        "findings_by_severity": severity_counts,
    }


def _average(values: list[int | float]) -> int:
    if not values:
        return 0
    return int(round(sum(values) / len(values)))


def _hash_requirements(requirements: list[Requirement]) -> str:
    canonical = json.dumps(
        [
            {
                "id": requirement.id,
                "title": requirement.title,
                "description": requirement.description,
                "acceptance_criteria": requirement.acceptance_criteria,
                "priority": requirement.priority,
                "metadata": requirement.metadata,
                "links": requirement.links,
            }
            for requirement in requirements
        ],
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
