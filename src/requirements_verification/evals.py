from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .analysis.report import build_report
from .parsers import requirements_from_payload, sources_from_payload


def run_eval_suite(path: str | Path) -> dict[str, Any]:
    suite_path = Path(path)
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    results = []
    for case in suite.get("cases", []):
        report = build_report(
            requirements_from_payload(case.get("requirements", []), source=f"eval:{case['id']}"),
            sources_from_payload(case.get("sources", [])),
            policy_pack=case.get("policy_pack", suite.get("policy_pack", "canada_bank")),
            fail_under=int(case.get("fail_under", suite.get("fail_under", 0))),
        )
        checks = _evaluate_expectations(report, case.get("expect", {}))
        results.append(
            {
                "id": case["id"],
                "name": case.get("name", case["id"]),
                "passed": all(check["passed"] for check in checks),
                "checks": checks,
                "summary": report["summary"],
            }
        )
    return {
        "suite": suite.get("id", suite_path.stem),
        "passed": all(result["passed"] for result in results),
        "results": results,
    }


def render_eval_summary(result: dict[str, Any]) -> str:
    lines = [f"Eval suite: {result['suite']}", f"Passed: {result['passed']}"]
    for case in result["results"]:
        lines.append(f"- {case['id']} {case['name']}: {case['passed']}")
        for check in case["checks"]:
            if not check["passed"]:
                lines.append(f"  FAIL {check['name']}: {check['message']}")
    return "\n".join(lines)


def _evaluate_expectations(report: dict[str, Any], expect: dict[str, Any]) -> list[dict[str, Any]]:
    checks = []
    summary = report["summary"]
    findings = _all_findings(report)
    finding_codes = {finding.get("code") for finding in findings}

    if "passed" in expect:
        checks.append(_check("passed", summary["passed"] is expect["passed"], f"expected passed={expect['passed']} got {summary['passed']}"))
    if "min_quality_score" in expect:
        checks.append(
            _check(
                "min_quality_score",
                summary["quality_score"] >= expect["min_quality_score"],
                f"expected quality >= {expect['min_quality_score']} got {summary['quality_score']}",
            )
        )
    if "min_coverage_score" in expect:
        checks.append(
            _check(
                "min_coverage_score",
                summary["coverage_score"] >= expect["min_coverage_score"],
                f"expected coverage >= {expect['min_coverage_score']} got {summary['coverage_score']}",
            )
        )
    for severity, maximum in expect.get("max_findings_by_severity", {}).items():
        actual = summary["findings_by_severity"].get(severity, 0)
        checks.append(_check(f"max_{severity}_findings", actual <= maximum, f"expected {severity} <= {maximum} got {actual}"))
    for code in expect.get("required_finding_codes", []):
        checks.append(_check(f"requires_{code}", code in finding_codes, f"missing finding code {code}"))
    for code in expect.get("forbidden_finding_codes", []):
        checks.append(_check(f"forbids_{code}", code not in finding_codes, f"unexpected finding code {code}"))
    if expect.get("requires_performance_assessment"):
        checks.append(
            _check(
                "requires_performance_assessment",
                "performance_assessment" in report,
                "report did not include performance_assessment",
            )
        )
    return checks


def _all_findings(report: dict[str, Any]) -> list[dict[str, Any]]:
    findings = []
    for requirement in report.get("requirements", []):
        findings.extend(requirement.get("findings", []))
    findings.extend(report.get("policy_findings", []))
    return findings


def _check(name: str, passed: bool, message: str) -> dict[str, Any]:
    return {"name": name, "passed": passed, "message": "" if passed else message}

